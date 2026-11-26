"""Contrôles déterministes de la projection existentielle des formes."""
import json
import unittest

from rdflib import Graph, Literal, Namespace, Variable
from rdflib.namespace import RDF, SH, XSD

from adapter import Edge, ROOT_VAR, matches, pattern, shapes
from valider import ORG, ROOT, check, validate

EX = Namespace("urn:example:")


class Adapter(unittest.TestCase):
    def test_sorties_natives(self):
        folder = ROOT / "formes/org-0.25"
        by_type = {target: edges for _, target, edges, _ in shapes(Graph().parse(folder / "formes.ttl"))}
        membership = [e for e, _ in by_type[ORG.Membership]]
        self.assertEqual({e.path for e in membership}, {RDF.type, ORG.member, ORG.role, ORG.organization})
        self.assertTrue(any(e.constant == ORG.Membership for e in membership))
        self.assertIn(ORG.member.n3(), (folder / "formes.shex").read_text())
        self.assertIn(str(ORG.Membership), json.loads((folder / "profil.txt").read_text()))

    def test_direction_inverse_native(self):
        folder = ROOT / "formes/org-0.25-inverse"
        rows = list(shapes(Graph().parse(folder / "formes.ttl")))
        edge, = [e for _, target, edges, _ in rows if target == ORG.Role
                 for e, _ in edges if e.path == ORG.role and e.inverse]
        triples, _ = pattern(ORG.Role, [edge])
        self.assertIn((Variable("v1"), ORG.role, ROOT_VAR), triples)

    def test_partage_types_et_valeur(self):
        edges = [Edge(EX.p, False, datatype=XSD.integer), Edge(EX.q, False, constant=EX.value)]
        triples, guards = pattern(EX.Class, edges)
        self.assertEqual({t[0] for t in triples}, {ROOT_VAR})
        self.assertEqual(guards[Variable("v1")].datatype, XSD.integer)
        self.assertIn((ROOT_VAR, EX.q, EX.value), triples)

    def test_jointure_et_datatype(self):
        graph = Graph()
        for t in [(EX.a, RDF.type, EX.Class), (EX.b, RDF.type, EX.Class),
                  (EX.a, EX.p, Literal(7)), (EX.b, EX.p, Literal("7")),
                  (EX.b, EX.q, EX.value)]:
            graph.add(t)
        edges = [Edge(EX.p, False, datatype=XSD.integer), Edge(EX.q, False)]
        _, result = validate(graph, EX.Class, edges)
        self.assertEqual(result["liaisons"], 0)
        graph.add((EX.a, EX.q, EX.value))
        _, result = validate(graph, EX.Class, edges)
        self.assertEqual(result["liaisons"], 1)
        self.assertEqual(result["sous_graphes_distincts"], 1)
        self.assertTrue(result["appartenance_triplets"])

    def test_rejet_chemin_complexe_et_negation(self):
        graph = Graph().parse(data="""
            @prefix : <urn:example:> .
            @prefix sh: <http://www.w3.org/ns/shacl#> .
            :S a sh:NodeShape ; sh:targetClass :C ;
              sh:property [ sh:path ( :p :q ) ],
                          [ sh:path :p ; sh:maxCount 0 ],
                          [ sh:path :p ; sh:or ( [ sh:class :C ] [ sh:class :D ] ) ] .
        """, format="turtle")
        _, _, edges, rejected = next(shapes(graph))
        self.assertFalse(edges)
        self.assertEqual(len(rejected), 3)

    def test_renommage_preserve_direction_constantes_et_jointure(self):
        a, b, c = map(Variable, ("a", "b", "c"))
        x, y, z, other = map(Variable, ("x", "y", "z", "other"))
        chain = [(a, EX.p, b), (b, EX.q, c), (a, RDF.type, EX.Class)]
        self.assertTrue(matches(chain, [(x, EX.p, y), (y, EX.q, z), (x, RDF.type, EX.Class)]))
        self.assertFalse(matches(chain, [(x, EX.p, y), (other, EX.q, z), (x, RDF.type, EX.Class)]))
        self.assertFalse(matches(chain, [(y, EX.p, x), (y, EX.q, z), (x, RDF.type, EX.Class)]))
        self.assertFalse(matches(chain, [(x, EX.p, y), (y, EX.q, z), (x, RDF.type, EX.Other)]))

    def test_org_support_reel(self):
        path, fmt, _ = check("org")
        native = ROOT / "formes/org-0.25/formes.ttl"
        edges, = [[e for e, _ in props] for _, target, props, _ in
                  shapes(Graph().parse(native)) if target == ORG.Membership]
        _, result = validate(Graph().parse(path, format=fmt), ORG.Membership, edges)
        self.assertEqual(result["liaisons"], 6)
        self.assertEqual(result["support_centres"], 6)


if __name__ == "__main__":
    unittest.main()
