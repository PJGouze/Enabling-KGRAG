"""Vérifie la transformation, la provenance et la séparation des résultats."""
import json
import unittest

from diagnostiquer import OLD, ROOT, supprimer_points


class Diagnostic(unittest.TestCase):
    def test_ne_touche_que_le_prologue(self):
        source = (
            '# remarque\r\nPREFIX : <urn:example:a.b> . # commentaire .\r\n'
            'PREFIX ex: <urn:example:c.d>\r\n'
            'SELECT ?o WHERE { ex:s ex:p """\nPREFIX t: <urn:example:d> .\n""" . }\n'
        )
        fixed, changes = supprimer_points(source)
        self.assertEqual(fixed, source.replace("> . #", ">  #", 1))
        self.assertEqual(changes, [{"ligne": 2, "colonne": 28}])
        self.assertEqual(supprimer_points(fixed), (fixed, []))

    def test_diffs_et_sources_archives(self):
        results = json.loads((ROOT / "resultats.json").read_text())
        self.assertEqual(len(results["essai_06"]), 4)
        proposals = []
        for run in results["essai_06"].values():
            self.assertIsNone(run["requete_finale_native"])
            for attempt in run["tentatives"]:
                proposals.extend(attempt["propositions"])
        self.assertEqual(len(proposals), 8)
        for entry in proposals:
            raw = (ROOT / entry["brute"]).read_bytes()
            fixed = (ROOT / entry["corrigee"]).read_bytes()
            self.assertEqual(raw, (OLD / entry["archive_06"]).read_bytes())
            self.assertEqual(len(raw) - len(fixed), 4)
            self.assertEqual(supprimer_points(raw.decode())[0].encode(), fixed)
            verdict = json.loads((ROOT / entry["evaluation_diagnostique"]).read_text())
            self.assertFalse(verdict["preuve_complete"])
            if verdict["executable"]:
                self.assertEqual(verdict["nombre_liaisons"], 0)
                self.assertEqual(verdict["reconstruction_stricte"]["solutions"], [])

    def test_controles_reference(self):
        for case in ("B", "D"):
            verdict = json.loads((ROOT / f"preuves/controle-{case}.json").read_text())
            self.assertTrue(verdict["entite_exacte"])
            self.assertTrue(verdict["preuve_complete"])

    def test_preuve_native_est_un_surensemble(self):
        path = ROOT / "preuves/qwen2.5-3b-D-en-1-finale.json"
        if not path.exists():
            self.skipTest("La comparaison native n’a pas été rejouée")
        verdict = json.loads(path.read_text())
        self.assertTrue(verdict["semantiquement_correcte"])
        self.assertFalse(verdict["preuve_complete"])
        coverage = verdict["couverture_reference"]
        self.assertTrue(coverage["reference_couverte"])
        matched, = coverage["correspondances"]
        proof = verdict["reconstruction_stricte"]["solutions"][matched["solution"]]["preuve"]
        self.assertEqual(len(matched["triplets_deja_instancies"]), 4)
        self.assertTrue(all(triple in proof for triple in matched["triplets_deja_instancies"]))


if __name__ == "__main__":
    unittest.main()
