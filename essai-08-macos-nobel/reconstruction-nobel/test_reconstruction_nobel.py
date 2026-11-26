"""Contrôles des références Nobel et des métriques RDF génériques."""
import unittest

from rdflib import BNode, Graph, Literal, Namespace, Variable
from rdflib.namespace import XSD

from evaluer import metrics
from reconstruire import (
    CHEMISTRY_AWARD, CONFIG, NOBEL, ROOT, FragmentNonPrisEnCharge, annee,
    categorie, evaluate_case, load, query, read, reconstruire, references, sparql,
)

EX = Namespace("urn:test:")


class Nobel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = load("extrait")
        cls.archive = read(NOBEL / "controles/resultats.json")
        cls.report = read(ROOT / "resultats.json")

    def check_case(self, name, size):
        _, refs = references(name, self.archive, self.graph)
        archived = self.archive["exemples"].get(name, {}).get("extrait")
        result, verdict = evaluate_case(self.graph, name, archived, refs)
        self.assertEqual(verdict["triplets_par_preuve"], [size] * 3)
        self.assertEqual(verdict["preuves_distinctes"], 3)
        return result

    def test_directe(self):
        self.check_case("directe", 1)

    def test_chaine(self):
        result = self.check_case("chaine", 2)
        self.assertIn(Variable("attribution"), result["variables_partagees"])

    def test_etoile(self):
        self.check_case("etoile", 3)
        self.assertEqual(CONFIG["etoile"]["cible"], ["attribution"])

    def test_conjonction(self):
        result = self.check_case("conjonction", 8)
        self.assertEqual(set(result["variables_partagees"]), set(map(Variable, ("prix", "attribution", "laureat"))))

    def test_contraintes_et_litteral_type(self):
        self.assertEqual(sparql(self.graph, "contraintes-proposition"), [])
        result = self.check_case("contraintes", 4)
        for row, proof in result["solutions"]:
            self.assertEqual(row[annee], Literal("2014", datatype=XSD.integer))
            self.assertEqual(row[categorie], CHEMISTRY_AWARD)
            self.assertIn(row[annee], {t[2] for t in proof})

    def test_operateurs_hors_fragment(self):
        for name in ("preuves_alternatives", "reponses_multiples"):
            with self.subTest(name=name), self.assertRaises(FragmentNonPrisEnCharge):
                reconstruire(self.graph, query(name))

    def test_reponses_multiples_et_alternatives(self):
        result = self.report["graphes"]["extrait"]["alternatives_et_multiples"]
        self.assertEqual(len(result["entites_distinct"]), 3)
        self.assertEqual(result["preuves_auxiliaires_conservees"], 3)
        self.assertEqual(result["preuves_candidates"], 6)
        for ways in result["preuves_par_entite"].values():
            self.assertEqual({key: len(value["preuve"]) for key, value in ways.items()},
                             {"directe": 1, "attribution": 2})
            self.assertTrue(ways["directe"]["comparaisons_individuelles"]["directe"]["egalite_stricte"])
            self.assertFalse(ways["directe"]["comparaisons_individuelles"]["chaine"]["couverture_reference"])

    def test_rupture_et_jointure_artificielle(self):
        result = read(ROOT / "controles-negatifs/nobel.json")
        self.assertEqual(result["liaisons_kg"], [])
        self.assertTrue(result["rupture"]["appartenance_kg"])
        self.assertFalse(result["rupture"]["satisfaction_motif"])
        self.assertFalse(result["jointure_artificielle"]["appartenance_kg"])
        self.assertTrue(result["jointure_artificielle"]["satisfaction_motif"])
        self.assertEqual(result["jointure_artificielle"]["triplets_groundes_absents"], 1)

    def test_preuves_incompletes_et_enrichies(self):
        result = read(ROOT / "controles-negatifs/nobel.json")
        self.assertEqual(len(result["incompletes_sur_attribution_2014"]), 4)
        for proof in result["incompletes_sur_attribution_2014"]:
            self.assertEqual(proof["rappel"], 0.75)
            self.assertFalse(proof["satisfaction_motif"])
        qwen = self.report["qwen"]
        self.assertTrue(qwen["couverture_reference"])
        self.assertFalse(qwen["egalite_stricte"])
        self.assertEqual((qwen["communs"], qwen["supplementaires"], qwen["f1"]), (4, 8, 0.5))


class Anonymous(unittest.TestCase):
    def test_renommage_coherent_et_identites_distinctes(self):
        reference = {(EX.a, EX.rel, BNode("ref")), (BNode("ref"), EX.value, EX.b)}
        graph = Graph()
        for t in reference:
            graph.add(t)
        renamed = {(EX.a, EX.rel, BNode("other")), (BNode("other"), EX.value, EX.b)}
        score = metrics(graph, renamed, reference)
        self.assertTrue(score["appartenance_kg"] and score["egalite_stricte"] and score["satisfaction_motif"])
        split = {(EX.a, EX.rel, BNode("left")), (BNode("right"), EX.value, EX.b)}
        score = metrics(graph, split, reference)
        self.assertEqual(score["communs"], 1)
        self.assertFalse(score["appartenance_kg"] or score["satisfaction_motif"])
        self.assertEqual(score["f1"], 0.5)


if __name__ == "__main__":
    unittest.main()
