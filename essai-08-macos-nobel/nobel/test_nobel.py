"""Contrôles de la capture Nobel et d’un petit graphe à nœud partagé."""
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace
from rdflib.compare import isomorphic
from rdflib.namespace import RDF, RDFS, XSD

from acquisition import graph_from_bindings, term, write_nt
from echantillonner import canonicalize, sample
from inventorier import ROOT, inspect, load

EX = Namespace("http://data.nobelprize.org/resource/test/")
CAPTURE = ROOT / "sources/instances-select.json"


def fixture(node):
    graph = Graph()
    for triple in (
        (EX.p, EX.hasPart, node), (node, EX.laureate, EX.l),
        (node, RDF.type, EX.Award), (EX.l, RDFS.label, Literal("Nom", lang="fr")),
        (EX.p, EX.year, Literal("01903", datatype=XSD.integer, normalize=False)),
    ):
        graph.add(triple)
    return graph


class Nobel(unittest.TestCase):
    def test_inventaire_exact(self):
        result = inspect(fixture(BNode("a")))
        self.assertEqual((result["triplets"], result["sujets"], result["objets"]), (5, 3, 5))
        self.assertEqual((result["uri"], result["noeuds_anonymes"], result["litteraux"]), (8, 1, 2))
        self.assertEqual(result["structure"]["degre_sortant"]["histogramme"], {0: 2, 1: 1, 2: 1})
        self.assertEqual(result["structure"]["degre_entrant"]["max"], 1)
        self.assertEqual(result["structure"]["principales_composantes"], [4])
        self.assertEqual(result["classes"], {EX.Award.n3(): 1})
        self.assertEqual(result["langues_litteraux"], {"fr": 1, "sans langue": 1})

    def test_rejeu_sous_graphe_et_renommage(self):
        source = fixture(BNode("avant"))
        first, metadata = sample(source, budget=5)
        second, repeated = sample(fixture(BNode("apres")), budget=5)
        self.assertEqual(metadata, repeated)
        self.assertEqual(inspect(first), inspect(second))
        self.assertEqual(set(first), set(second))
        self.assertTrue(set(first) <= set(canonicalize(source)))
        self.assertEqual(len(first), 5)
        n, = first.objects(EX.p, EX.hasPart)
        self.assertTrue((n, EX.laureate, EX.l) in first)
        self.assertTrue((n, RDF.type, EX.Award) in first)
        smaller, _ = sample(source, budget=3)
        self.assertLessEqual(len(smaller), 3)

    def test_conversion_et_relecture(self):
        mapping = {}
        raw = {"type": "bnode", "value": "ephemere"}
        self.assertEqual(term(raw, mapping), term(raw, mapping))
        self.assertNotEqual(term(raw, mapping), term({"type": "bnode", "value": "autre"}, mapping))
        graph = fixture(BNode("a"))
        graph.add((EX.l, EX.description, Literal("a\u2028b\nc")))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.nt"
            write_nt(graph, path)
            reread, info = load(path, "nt")
        self.assertTrue(isomorphic(graph, reread))
        self.assertEqual(info["triplets"], 6)
        self.assertEqual(str(next(reread.objects(EX.p, EX.year))), "01903")

    @unittest.skipUnless(CAPTURE.exists(), "Capture locale nécessaire au contrôle d’intégration")
    def test_capture_et_extrait_reproductible(self):
        graph, _ = load(ROOT / "sources/nobel.nt", "nt")
        self.assertEqual(len(graph), 43881)
        self.assertEqual(set(canonicalize(graph)), set(canonicalize(graph_from_bindings(CAPTURE, 43881))))
        schema, _ = load(ROOT / "ontologies/nobel.rdf", "xml")
        self.assertGreater(len(schema), 0)
        sample_graph, info = sample(graph)
        self.assertTrue(info["sous_graphe_canonique_verifie"])
        self.assertGreaterEqual(len(sample_graph), 1000)
        with tempfile.TemporaryDirectory() as directory:
            replay = Path(directory) / "small.nt"
            write_nt(sample_graph, replay)
            expected = (ROOT / "extraits/nobel-small.nt").read_bytes()
            self.assertEqual(sha256(replay.read_bytes()).digest(), sha256(expected).digest())


if __name__ == "__main__":
    unittest.main()
