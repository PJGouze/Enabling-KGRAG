"""Contrôles de réversibilité, composition et validation RDF."""
import unittest

from rdflib import BNode, Graph, Literal, RDF, Variable

from canonicaliser import canonical, identifier
from comparer import read, ENGINE, REF, ROOT, load_inputs, reconstruire
from composer import discover
from fixtures import CASES, EX, POSITIVE, graph_for, motif, term_graph
from grami_io import decode, encode
from valider import Matcher, instantiate, query

from extraire import Index


class Multicentres(unittest.TestCase):
    def test_encodages_reversibles(self):
        graph = term_graph()
        for mode in ("direct", "incidence"):
            for with_types in (True, False):
                data, meta = encode(graph, mode, with_types)
                self.assertEqual(set(graph), set(decode(data, meta)))
                expected = meta["triplets_relationnels"] * (2 if mode == "incidence" else 1)
                self.assertEqual(meta["aretes_lg"], expected)
                self.assertEqual(meta["boucles"], 1)
                self.assertEqual(meta["paires_paralleles"], 1)

    def test_conservation_direction_et_arcs_paralleles(self):
        graph = graph_for("paralleles")
        data, meta = encode(graph, "incidence")
        result = decode(data, meta)
        self.assertEqual(set(result.predicates(EX.n0, EX.n1)), {EX.p, EX.q})
        self.assertFalse(list(result.triples((EX.n1, None, EX.n0))))

    def test_composition_sans_reference(self):
        for name in ("directe", "chaine2", "chaine3", "etoile", "deux-centres", "paralleles"):
            with self.subTest(name=name):
                graph = graph_for(name)
                patterns, _ = discover(Index(graph))
                shape = canonical(motif(CASES[name]))[0]
                witness, _, _ = patterns[shape]
                self.assertTrue(set(witness) <= set(graph))

    def test_cycle_triangle_et_fermeture(self):
        for name in ("cycle", "triangle", "voies-communes"):
            patterns, _ = discover(Index(graph_for(name)))
            self.assertIn(canonical(motif(CASES[name]))[0], patterns)
        patterns, _ = discover(Index(graph_for("voies-separees")))
        self.assertNotIn(canonical(motif(POSITIVE["voies-separees"]))[0], patterns)

    def test_jointure_partagee(self):
        target = canonical(motif(CASES["voies-communes"]))[0]
        for name, expected in (("voies-communes", 1), ("voies-separees", 0)):
            graph = graph_for(name)
            _, stats = Matcher(graph).count(target)
            self.assertEqual(stats["liaisons_distinctes"], expected)
            self.assertEqual(len(list(graph.query(query(target)))), expected)

    def test_injectivite_et_alias(self):
        graph = graph_for("alias")
        p = canonical(motif(POSITIVE["alias"]))[0]
        _, result = Matcher(graph).count(p)
        self.assertEqual(result["liaisons_distinctes"], 1)
        self.assertEqual(result["mni_injectif_recalcule"], 0)
        self.assertEqual(len(reconstruire(graph, query(p))["solutions"]), 1)

    def test_symetries_et_role_de_reponse(self):
        x, y, z = map(Variable, "xyz")
        motif_1 = [(x, EX.p, y), (x, EX.p, z)]
        motif_2 = [(z, EX.p, y), (z, EX.p, x)]
        self.assertEqual(identifier(motif_1), identifier(reversed(motif_2)))
        self.assertEqual(identifier(motif_1, y), identifier(motif_1, z))
        self.assertNotEqual(identifier(motif_1, x), identifier(motif_1, y))
        self.assertNotEqual(identifier(motif_1), identifier(motif_1, x))
        self.assertNotEqual(identifier(motif_1, guards=[(x, "IRI")]), identifier(motif_1))

    def test_validation_preuve_historique(self):
        graph = graph_for("deux-centres")
        pattern = canonical(motif(CASES["deux-centres"]))[0]
        witness, result = Matcher(graph).count(pattern)
        self.assertEqual(result["preuves_distinctes"], 1)
        proof, = reconstruire(graph, query(pattern))["solutions"]
        self.assertEqual(set(proof[1]), set(instantiate(pattern, witness)))
        self.assertEqual(set(proof[1]), set(graph))

    def test_budgets(self):
        graph = graph_for("cycle")
        patterns, measures = discover(Index(graph), max_edges=2, max_vars=3, per_family=1)
        self.assertTrue(all(len(t) <= 2 for t in patterns))
        self.assertTrue(measures["coupes"]["ecartes_cap_famille"] > 0)
        _, result = Matcher(graph).count(motif(CASES["cycle"]), states=1)
        self.assertIsNone(result["liaisons_distinctes"])
        self.assertEqual(result["statut"], "budget temps ou états dépassé")

    def test_controles_negatifs_historiques(self):
        for name, graph in load_inputs():
            if name not in {"org-negatif", "nobel"}:
                continue
            path = ENGINE / "requetes/reference.rq" if name == "org-negatif" else REF / "requetes/negatif-curie.rq"
            source = path.read_text()
            self.assertEqual(list(graph.query(source)), [])
            self.assertEqual(reconstruire(graph, source)["solutions"], [])

    def test_sorties_grami_synthetiques(self):
        report = read(ROOT / "grami/executions.json")
        for mode in ("direct", "incidence"):
            self.assertTrue(report[f"triangle-{mode}-s1"]["motif_attendu_present"])
        self.assertFalse(report["paralleles-direct-s1"]["motif_attendu_present"])
        self.assertTrue(report["paralleles-incidence-s1"]["motif_attendu_present"])
        self.assertFalse(report["boucle-direct-s1"]["motif_attendu_present"])
        self.assertTrue(report["boucle-incidence-s1"]["motif_attendu_present"])


if __name__ == "__main__":
    unittest.main()
