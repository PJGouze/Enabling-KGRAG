"""Contract tests, cross-entry-point parity, and independent RDFLib replay."""

import json
from importlib.resources import files
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from jsonschema import Draft202012Validator
from rdflib import Variable
from rdflib.plugins.sparql.evaluate import evalBGP
from rdflib.plugins.sparql.sparql import QueryContext
from streamlit.testing.v1 import AppTest

from enabling_kgrag import Catalogue, load_kg
from enabling_kgrag.evaluation.complexity import contract
from enabling_kgrag.patterns.model import decode_term
from enabling_kgrag.sampling.capacity_composer import capacity_row, compose, configuration
from enabling_kgrag.templates.catalogue import TemplateCatalogue

from rejouer import HERE, ROOT, KG, read

CAT = ROOT / "essai-09-pattern-extraction/integration/catalogues/org.json.gz"
GRAPH = ROOT / "essai-02-queryfy-local/upstream/org.ttl"


class ComposerControls(unittest.TestCase):
    def test_evidence_of_exhaustion(self):
        self.assertEqual(capacity_row(5, 0, 0, [])["status"], "unknown")
        self.assertEqual(capacity_row(5, 0, 1, [])["reason"], "not_traversed")
        exhausted = capacity_row(5, 2, 1, [{"admission_complete": True}])
        self.assertEqual(exhausted["confirmed_deficit_in_template_scope"], 3)
        self.assertEqual(exhausted["additional_capacity"], 0)
        incomplete = capacity_row(5, 2, 1, [{"admission_complete": False}])
        self.assertEqual(incomplete["status"], "lower_bound")
        self.assertIsNone(incomplete["confirmed_deficit_in_template_scope"])

    def test_ui_cli_api_and_config(self):
        app = AppTest.from_string(f"""
from enabling_kgrag import Catalogue, load_kg
from enabling_kgrag.explorer.capacity import render
catalogue = Catalogue.load({str(CAT)!r})
kg = load_kg({str(GRAPH)!r})
selected = {{p["identifiers"]["structural_pattern_id"] for p in catalogue.document["patterns"]}}
import streamlit as st
st.session_state.update(kg=kg, selection=selected)
render(catalogue, st.session_state, "verify_")
""").run(timeout=30)
        assert not app.exception, app.exception
        self.assertEqual([h.value for h in app.subheader], [
            "Generation objectives", "Capacity assessment", "Benchmark evaluation",
        ])
        app.number_input(key="verify_cap_target").set_value(7)
        app.number_input(key="verify_cap_budget_templates").set_value(2)
        app.button(key="verify_cap_run").click().run(timeout=45)
        assert not app.exception, app.exception
        ui = app.session_state["composer_capacity_result"]
        self.assertEqual(len(ui["traversals"]), 2)
        config = configuration(json.loads(json.dumps(ui["configuration"])))
        self.assertEqual(config, ui["configuration"])
        catalogue = Catalogue.load(CAT)
        kg = load_kg(GRAPH)
        templates = TemplateCatalogue(app.session_state["composer_capacity_scope"])
        self.assertEqual(ui, compose(kg, catalogue, templates, config))
        zero = compose(kg, catalogue, templates, {**config, "budget": {**config["budget"], "templates": 0}})
        self.assertFalse(zero["traversals"])
        self.assertFalse(zero["pool"])
        self.assertTrue(all(row["status"] == "unknown" for row in zero["capacity"].values()))
        with TemporaryDirectory() as destination:
            dest = Path(destination)
            templates.export(dest / "templates.json")
            (dest / "config.json").write_text(json.dumps(config))
            subprocess.run([sys.executable, "-m", "enabling_kgrag.cli", "compose",
                            "--kg", str(GRAPH), "--catalogue", str(CAT), "--templates", str(dest / "templates.json"),
                            "--config", str(dest / "config.json"), "--output", str(dest / "out.json")], check=True)
            self.assertEqual(read(dest / "out.json"), json.loads(json.dumps(ui)))

    def test_configuration_errors(self):
        cfg = read(HERE / "configurations/A-12-deficit.json")
        self.assertEqual(configuration(configuration(cfg)), configuration(cfg))
        with self.assertRaises(ValueError):
            configuration({**cfg, "family_weights": {"direct": "1/0"}})
        with self.assertRaises(ValueError):
            configuration({**cfg, "budget": {**cfg["budget"], "tuples": 0}})


def independently_check():
    kg = load_kg(KG)
    schema = json.loads(files("enabling_kgrag.evaluation").joinpath("schema.json").read_text())
    validator = Draft202012Validator(schema)
    for path in sorted((HERE / "evaluations").glob("*.json.gz")):
        validator.validate(read(path))
    pool = {}
    for path in sorted((HERE / "populations").glob("*-*-*.json.gz")):
        if path.name == "nobel-template-scope.json.gz":
            continue
        run = read(path)
        for row in run["pool"]:
            pool.setdefault(row["instance_id"], row)
    for row in pool.values():
        triples, tables, (answer,) = contract(row["answer_query"])
        fixed = {Variable(key): decode_term(value) for key, value in row["parameters"].items()}
        assert all(len(table) == 1 and table[0] == fixed for table in tables)
        ordered = sorted(triples, key=lambda triple: -sum(not isinstance(t, Variable) or t in fixed for t in triple))
        observed = set()
        for binding in evalBGP(QueryContext(kg.graph, initBindings=fixed), ordered):
            proof = frozenset(tuple(binding[t] if isinstance(t, Variable) else t for t in triple) for triple in triples)
            observed.add((binding[answer], proof))
        archived = {(decode_term(group["answer"]), frozenset(tuple(map(decode_term, t)) for t in proof))
                    for group in row["evidence_by_answer"] for proof in group["proofs"]}
        assert observed == archived, row["instance_id"]
        assert {term for term, _ in observed} == {decode_term(term) for term in row["answers"]}
    print(f"{len(pool)} instances uniques, réponses et témoins vérifiés indépendamment par RDFLib.")


if __name__ == "__main__":
    if "--rdf" in sys.argv:
        independently_check()
    else:
        unittest.main()
