import json
import unittest
from copy import deepcopy
from pathlib import Path

from rdflib import Graph, Namespace, Variable

from evaluer import evaluer
from reconstruction import FragmentNonPrisEnCharge, reconstruire
from rejouer import PILOTE, main

EX = Namespace("urn:test:")


class Reconstruction(unittest.TestCase):
    def setUp(self):
        self.graph = Graph()
        for node, person in ((EX.a, EX.x), (EX.b, EX.x), (EX.c, EX.y)):
            self.graph.add((node, EX.person, person))
            self.graph.add((node, EX.value, EX.v))

    def test_projection_et_alternatives(self):
        record = reconstruire(self.graph, """
            SELECT ?person WHERE {
              VALUES ?value { <urn:test:v> }
              ?node <urn:test:person> ?person; <urn:test:value> ?value.
            } ORDER BY ?person
        """)
        per_person = {}
        for bindings, proof in record["solutions"]:
            per_person.setdefault(bindings[Variable("person")], []).append(proof)
            self.assertEqual(len(proof), 2)
        self.assertEqual({key: len(value) for key, value in per_person.items()}, {EX.x: 2, EX.y: 1})
        self.assertNotEqual(*per_person[EX.x])
        self.assertEqual(record["variables_partagees"], [Variable("node")])

    def test_operateurs_rejetes(self):
        pattern = "?s <urn:test:person> ?person"
        for query in (
            f"SELECT DISTINCT ?person WHERE {{ {pattern} }}",
            f"SELECT ?person WHERE {{ {pattern} }} LIMIT 1",
            f"SELECT ?person WHERE {{ {pattern} OPTIONAL {{ ?s ?p ?o }} }}",
            "SELECT ?person WHERE { ?s <urn:test:person>+ ?person }",
        ):
            with self.subTest(query=query), self.assertRaises(FragmentNonPrisEnCharge):
                reconstruire(self.graph, query)

    def test_plusieurs_tables_values(self):
        record = reconstruire(self.graph, """
            SELECT ?person WHERE {
              VALUES ?person { <urn:test:x> }
              VALUES (?value ?node) { (<urn:test:v> <urn:test:b>) }
              ?node <urn:test:person> ?person; <urn:test:value> ?value.
            }
        """)
        binding, proof = record["solutions"][0]
        self.assertEqual(len(record["solutions"]), 1)
        self.assertEqual(len(record["values"]), 2)
        self.assertEqual(binding[Variable("node")], EX.b)
        self.assertTrue(all(triple[0] == EX.b for triple in proof))

    def test_pilote_et_controle_negatif(self):
        record = main()
        self.assertEqual(len(record["reference"]["solutions"]), 1)
        self.assertEqual(record["negatif"]["triplets"], 75)
        self.assertEqual(record["negatif"]["requetes"]["reference"]["solutions"], [])
        self.assertEqual(record["negatif"]["branches_reelles"]["statut"], "rejeté")
        self.assertEqual(record["negatif"]["jointure_inventee"]["appartenance"], "rejetée")
        from answers import check_extraction
        reference = json.loads((PILOTE / "charles.dataset.json").read_text())["Answers"]
        extra = deepcopy(reference)
        for triple in [extra[0]["type"], *extra[0]["role"], *extra[0]["departement"]]:
            triple[0]["value"] = "une-autre-affectation"
        for candidate in ([], reference + extra):
            with self.assertRaises(ValueError):
                check_extraction(reference, candidate)
        check_extraction(reference, extra)

    def test_evaluation_syntaxe_execution_et_semantique(self):
        query = (Path(__file__).parent / "requetes/reference.rq").read_text()
        self.assertFalse(evaluer("SELECT {", "personne")["syntaxe"])
        record = evaluer(query, "personne")
        self.assertTrue(record["entite_exacte"])
        self.assertEqual(record["verdict_ensembles"], "équivalents")
        partial = evaluer(query.replace("?affectation a org:Membership ;", "?affectation"), "personne")
        self.assertTrue(partial["entite_exacte"])
        self.assertFalse(partial["controles_par_solution"][0]["type_present"])
        self.assertFalse(partial["adaptation_complete"])


if __name__ == "__main__":
    unittest.main()
