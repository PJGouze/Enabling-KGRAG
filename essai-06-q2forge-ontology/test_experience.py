"""Contrôles de non-régression des variantes et du vérificateur."""
import json
import unittest

from rdflib.namespace import RDF

from experimenter import ESSAI05, LABEL, ROOT, SHA256, graphs
from inventorier import inventory
from consolider import category, evaluate


class Experience(unittest.TestCase):
    def test_couverture_des_uri_et_enrichissement_unique(self):
        loaded = graphs()
        original, lexical = loaded["original"], loaded["lexical"]
        self.assertEqual(set(lexical) - set(original), {LABEL})
        self.assertEqual(set(original) - set(lexical), set())
        self.assertEqual(len(set(original.objects(None, RDF.type))), 6)
        for record in inventory().values():
            self.assertFalse(record["classes_utilisees_non_declarees"])
            self.assertFalse(record["proprietes_utilisees_non_declarees"])

    def test_reference_et_annotation(self):
        query = (ESSAI05 / "requetes/reference.rq").read_text()
        for case in "ABCD":
            with self.subTest(case=case):
                report = evaluate(case, query)
                self.assertTrue(report["entite_exacte"])
                self.assertEqual(report["verdict_ensembles"], "équivalents")
        extended = query.replace("?affectation a org:Membership",
                                 '?role <http://www.w3.org/2000/01/rdf-schema#label> "chief research officer" .\n'
                                 "?affectation a org:Membership")
        self.assertEqual(evaluate("A", extended)["controles_par_solution"], [])
        proof = evaluate("D", extended)["reconstruction_stricte"]["solutions"][0]
        self.assertIn("annotation_ajoutee", proof["origines"])

    def test_limitation_de_reconstruction_independante_de_la_cible(self):
        query = (ESSAI05 / "requetes/reference.rq").read_text().replace(
            "}\nORDER BY", "  FILTER(?personne = ?personne)\n}\nORDER BY"
        )
        record = evaluate("B", query)
        self.assertTrue(record["syntaxe"])
        self.assertTrue(record["executable"])
        self.assertTrue(record["entite_exacte"])
        self.assertTrue(record["diagnostic_motif"]["type_sur_jointure"])
        self.assertEqual(category(None, record), "limitation du moteur de reconstruction")

    def test_artefacts_experimentaux(self):
        results = json.loads((ROOT / "resultats.json").read_text())
        self.assertEqual(set(results), set("ABCD"))
        for case, record in results.items():
            self.assertEqual(set(record["executions"]), {"fr", "en"})
            self.assertEqual(len(record["controle"]["results"]["bindings"]), 1)
            if case in "AB":
                self.assertEqual(record["sha256"], SHA256)
            for runs in record["executions"].values():
                self.assertGreaterEqual(len(runs), 1)
                for run in runs:
                    for attempt in run["synthese"]["tentatives"]:
                        prompt = attempt["prompt"] or ""
                        self.assertNotIn("charles", prompt.casefold())
                        self.assertNotIn("SELECT ?personne ?affectation", prompt)


if __name__ == "__main__":
    unittest.main()
