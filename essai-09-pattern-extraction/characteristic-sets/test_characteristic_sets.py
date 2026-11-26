"""Tests de l’index, de la découverte et de la validation indépendante."""
import unittest

from rdflib import BNode, Graph, Literal, Namespace, RDF, Variable
from rdflib.namespace import XSD

from comparer import canonical_triples, negative_controls, sparql_count, structural
from enumerer import Arc, enumerate_stars, pattern_id, query, support
from extraire import ROOT, Index, feature, load_inputs

EX = Namespace("urn:cs:")


def fixture():
    return Graph().parse(ROOT / "controles/sans-types.ttl")


class CharacteristicSets(unittest.TestCase):
    def test_signatures_et_regroupement_exact(self):
        graph = fixture()
        node = BNode("temoin")
        graph.add((node, EX.p, EX.x))
        graph.add((node, EX.q, EX.y))
        graph.add((node, EX.p, EX.z))
        index = Index(graph)
        groups = index.groups("classique")
        common = (("out", EX.p), ("out", EX.q))
        self.assertEqual(set(groups[common, (), ()]), {node, EX.a})
        profile = next(row for row in index.report("classique")["signatures"] if row["support_exact"] == 2)
        self.assertEqual(profile["multiplicites"], [{1: 1, 2: 1}, {1: 2}])
        self.assertAlmostEqual(profile["frequence_relative"], 0.5)

    def test_independance_de_l_ordre(self):
        graph = fixture()
        reversed_graph = Graph()
        for triple in sorted(graph, reverse=True):
            reversed_graph.add(triple)
        for variant in ("classique", "orientee", "typee", "sans-types"):
            self.assertEqual(Index(graph).report(variant), Index(reversed_graph).report(variant))

    def test_support_par_inclusion_cooccurrence_et_sparql(self):
        graph = fixture()
        index = Index(graph)
        arcs = tuple(Arc("out", p) for p in (EX.p, EX.q, EX.r))
        self.assertEqual([support(index, (a,))["centres"] for a in arcs], [2, 2, 2])
        self.assertEqual(support(index, arcs[:2])["centres"], 1)
        self.assertEqual(support(index, arcs)["centres"], 0)
        self.assertEqual(sparql_count(graph, query(arcs[:2], count=True)), (1, 1))
        self.assertEqual(sparql_count(graph, query(arcs, count=True)), (0, 0))

    def test_inverse_et_preuves_distinctes(self):
        graph = Graph()
        graph.add((EX.a, EX.p, EX.b))
        graph.add((EX.b, EX.p, EX.a))
        index = Index(graph)
        arcs = (Arc("in", EX.p), Arc("out", EX.p))
        record = support(index, arcs)
        self.assertEqual((record["centres"], record["liaisons"], record["preuves_distinctes"]), (2, 2, 1))
        self.assertEqual(sparql_count(graph, query(arcs, count=True)), (2, 2))
        self.assertNotEqual(pattern_id(arcs[0:1]), pattern_id(arcs[1:]))

    def test_non_types_et_multitypes(self):
        graph = fixture()
        graph.add((EX.a, RDF.type, EX.A))
        graph.add((EX.a, RDF.type, EX.B))
        index = Index(graph)
        self.assertEqual(index.types[EX.a], {EX.A, EX.B})
        result = support(index, (Arc("out", EX.p),))
        self.assertEqual((result["centres_types"], result["centres_non_types"]), (1, 1))
        self.assertEqual(support(index, (Arc("out", EX.p),), (EX.A, EX.B))["centres"], 1)
        self.assertGreater(len(enumerate_stars(Index(fixture()).groups("sans-types"))[0]), 0)

    def test_datatype_et_langue(self):
        graph = Graph()
        graph.add((EX.a, EX.p, Literal("un", lang="fr")))
        graph.add((EX.a, EX.p, Literal(1)))
        graph.add((EX.b, EX.p, Literal("un")))
        index = Index(graph)
        self.assertEqual(feature(Literal("un", lang="fr"), index.types)[:3],
                         ("literal", str(RDF.langString), "fr"))
        for datatype, lang in ((RDF.langString, "fr"), (XSD.integer, ""), (XSD.string, "")):
            arcs = (Arc("out", EX.p, kind="literal", datatype=str(datatype), language=lang),)
            self.assertEqual(support(index, arcs)["liaisons"], 1)
            self.assertEqual(sparql_count(graph, query(arcs, count=True)), (1, 1))

    def test_canonicalisation_et_constantes(self):
        x, y, a, b = map(Variable, ("x", "y", "a", "b"))
        original = [(x, EX.p, y), (y, EX.q, EX.object)]
        renamed = [(b, EX.q, EX.object), (a, EX.p, b)]
        self.assertEqual(canonical_triples(original, [(y, "contrainte")]),
                         canonical_triples(renamed, [(b, "contrainte")]))
        self.assertNotEqual(canonical_triples(original), canonical_triples([(a, EX.p, b), (b, EX.q, EX.other)]))
        self.assertEqual(structural(original), [(("in", EX.p), ("out", EX.q))])

    def test_budgets_et_determinisme(self):
        index = Index(fixture())
        groups = index.groups("sans-types")
        first, trim = enumerate_stars(groups, per_signature=1, per_width=1)
        self.assertEqual((first, trim), enumerate_stars(dict(reversed(list(groups.items()))),
                                                       per_signature=1, per_width=1))
        self.assertGreater(trim[1]["signatures_tronquees"], 0)
        record = support(index, (Arc("out", EX.p),), budget=1)
        self.assertEqual(record["liaisons"], 2)
        self.assertIsNone(record["preuves_distinctes"])
        self.assertIsNotNone(record["exemple"])

    def test_controles_negatifs_rejoues(self):
        graphs = dict(load_inputs())
        out = negative_controls(graphs)
        self.assertEqual(out["org-negatif"]["support_signature_generique"], 7)
        self.assertEqual(out["org-negatif"]["liaisons_parametrees"], 0)
        self.assertEqual(out["nobel"]["support_signature_generique"], 1022)
        self.assertEqual(out["nobel"]["liaisons_parametrees"], 0)


if __name__ == "__main__":
    unittest.main()
