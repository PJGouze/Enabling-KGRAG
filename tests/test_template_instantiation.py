"""Parameter identity, completeness, exact answers and proof grouping."""
from dataclasses import replace
from importlib.resources import files
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rdflib import BNode, Graph, Literal, URIRef, Variable
from rdflib.namespace import XSD

from enabling_kgrag import Guard, Pattern, load_kg
from enabling_kgrag.configuration import ValidationBudget
from enabling_kgrag.templates import Constraint, Template
from enabling_kgrag.templates.instance_model import instance_id, load_instance, save_instance
from enabling_kgrag.templates.instantiation import (
    InstantiationConfig, discover_parameters, instantiate_parameter, instantiate_template,
)

X, Y, Z, W = map(Variable, "xyzw")
A, B, C, D, P, Q, R = map(URIRef, ("urn:a", "urn:b", "urn:c", "urn:d", "urn:p", "urn:q", "urn:r"))
ROOT = Path(__file__).resolve().parents[1]


def graph(*triples):
    result = Graph()
    for triple in triples:
        result.add(triple)
    return load_kg(result)


class InstantiationTests(unittest.TestCase):
    def test_global_and_zero(self):
        t = Template(Pattern(((X, P, Y),)), (Y,), (), (X,))
        result = instantiate_template(graph((A, P, B), (A, P, C)), t)
        self.assertEqual(result["formal"]["value"], 1)
        self.assertEqual(result["portable"]["value"], 1)
        self.assertEqual(result["instances"][0]["answer_cardinality"], 2)
        empty = instantiate_template(graph(), t)
        self.assertEqual(empty["formal"]["value"], 0)
        self.assertEqual(empty["portable"]["value"], 0)
        constrained = Template(Pattern(((X, P, Y), (X, Q, Z))), (Y,), (), (X, Z))
        kg = graph((A, P, B), (A, Q, C))
        unknown = instantiate_template(kg, constrained, InstantiationConfig(discovery=ValidationBudget(states=1)))
        self.assertEqual(unknown["formal"]["status"], "unknown")

    def test_parameter_projection_excludes_cross_products(self):
        t = Template(Pattern(((X, P, Y), (X, Q, Z), (X, R, W))), (W,), (Y, Z), (X,))
        kg = graph((A, P, A), (A, Q, B), (A, R, C), (C, P, C), (C, Q, D), (C, R, D))
        result = instantiate_template(kg, t)
        self.assertEqual(result["formal"]["value"], 2)
        self.assertEqual(set(discover_parameters(kg, t)["tuples"]), {(A, B), (C, D)})
        self.assertEqual(instantiate_parameter(kg, t, {Y: A, Z: D})["validation_status"], "no_solution")

    def test_multiple_bindings_same_evidence(self):
        t = Template(Pattern(((X, P, Y), (X, P, Z))), (X,), (), (Y, Z))
        kg = graph((A, P, B), (A, P, C))
        doc = instantiate_parameter(kg, t, {})
        self.assertEqual(doc["answer_cardinality"], 1)
        self.assertEqual(doc["evidence_binding_count"], 4)
        self.assertEqual(doc["distinct_evidence_count"], 3)
        self.assertEqual(doc["proof_union_triple_count"], 2)
        self.assertEqual(doc["validation_status"], "verified")
        self.assertEqual(doc["evidence_by_answer"][0]["binding_count"], 4)

    def test_symmetry_and_renaming(self):
        t = Template(Pattern(((X, P, Y), (X, P, Z))), (X,), (Y, Z))
        renamed = Template(Pattern(((W, P, Z), (W, P, X))), (W,), (Z, X))
        kg = graph((A, P, B), (A, P, C))
        fp = kg.metadata["graph_sha256"]
        self.assertEqual(instance_id(t, {Y: B, Z: C}, fp), instance_id(t, {Y: C, Z: B}, fp))
        self.assertEqual(instance_id(t, {Y: B, Z: C}, fp), instance_id(renamed, {X: B, Z: C}, fp))
        asym = Template(Pattern(((X, P, Y), (X, Q, Z))), (X,), (Y, Z))
        self.assertNotEqual(instance_id(asym, {Y: B, Z: C}, fp), instance_id(asym, {Y: C, Z: B}, fp))
        r = instantiate_template(kg, t)
        self.assertEqual((r["formal"]["value"], r["symmetry_reduced_formal"]["value"]), (4, 3))

    def test_lexical_form_and_language(self):
        t = Template(Pattern(((X, P, Y),)), (X,), (Y,))
        terms = (Literal("01", datatype=XSD.integer, normalize=False), Literal(1),
                 Literal("nom", lang="fr"), Literal("nom", lang="en"))
        kg = graph(*((A, P, term) for term in terms))
        r = instantiate_template(kg, t)
        self.assertEqual(r["formal"]["value"], 4)
        self.assertEqual(r["portable"]["value"], 4)
        self.assertEqual(len({d["instance_id"] for d in r["instances"]}), 4)
        self.assertTrue(all(d["validation_status"] == "verified" for d in r["instances"]))

    def test_blank_nodes_in_all_roles(self):
        blank = BNode("local")
        kg = graph((A, P, blank), (A, P, B), (blank, Q, C))
        t = Template(Pattern(((X, P, Y),)), (Y,), (X,))
        doc = instantiate_parameter(kg, t, {X: A})
        self.assertTrue(doc["portability_status"]["has_portable_answer"])
        self.assertTrue(doc["portability_status"]["has_nonportable_answer"])
        self.assertEqual(doc["answer_cardinality"], 2)
        self.assertEqual(instantiate_template(kg, t)["portable"]["value"], 0)
        bound = Template(t.pattern, (X,), (Y,))
        result = instantiate_template(kg, bound)
        local = next(d for d in result["instances"] if d["parameters"]["y"]["kind"] == "bnode")
        self.assertIsNone(local["answer_query"])
        self.assertEqual(local["portability_status"]["parameters"]["y"], "graph_local_bnode")
        self.assertEqual(local["validation_status"], "verified_internal")
        mid = Template(Pattern(((X, P, Y), (Y, Q, Z))), (Z,), (X,), (Y,))
        self.assertEqual(instantiate_template(kg, mid)["portable"]["value"], 1)
        term = next(t for t in kg.graph.objects(A, P) if isinstance(t, BNode))
        self.assertNotEqual(instance_id(bound, {Y: term}, kg.metadata["graph_sha256"]),
                            instance_id(bound, {Y: term}, graph().metadata["graph_sha256"]))

    def test_guard_internal_and_unsupported_serialization(self):
        t = Template(Pattern(((X, P, Y),)), (Y,), (X,),
                     effective_constraints=(Constraint(Guard(Y, "literal"), "synthetic"),))
        r = instantiate_template(graph((A, P, B), (A, P, Literal("value"))), t)
        self.assertEqual(r["formal"]["value"], 1)
        self.assertEqual(r["portable"]["value"], 0)
        self.assertEqual(r["instances"][0]["compilation_status"], "internal_only_guards")
        self.assertEqual(r["instances"][0]["answer_cardinality"], 1)
        t = replace(t, effective_constraints=())
        result = instantiate_template(graph((A, P, Literal(chr(92) + "u0041"))), t)
        self.assertEqual(result["portable"]["value"], 0)

    def test_distinct_calculation_and_retention_budgets(self):
        t = Template(Pattern(((X, P, Y),)), (Y,), (X,))
        kg = graph((A, P, C), (A, P, D), (B, P, C), (B, P, D))
        broad = instantiate_template(kg, t, InstantiationConfig(max_tuples=1))
        self.assertEqual(broad["formal"]["status"], "lower_bound")
        self.assertEqual(broad["discovery"]["stop_reason"], "parameter_tuples")
        self.assertEqual(broad["portable"]["status"], "lower_bound")
        partial = instantiate_template(kg, t, InstantiationConfig(
            discovery=ValidationBudget(bindings=1), evidence=ValidationBudget(bindings=1)))
        self.assertIsNone(partial["portable"]["value"])
        self.assertEqual(partial["instances"][0]["completeness_status"]["sparql_replay"], "unknown")
        cap = instantiate_template(kg, t, InstantiationConfig(max_evidence_bindings=1))
        self.assertEqual(cap["instances"][0]["completeness_status"]["evidence_search"], "exact")
        self.assertEqual(cap["instances"][0]["completeness_status"]["evidence_export"], "lower_bound")
        self.assertEqual(cap["instances"][0]["evidence_binding_count"], 2)
        tiny = instantiate_template(kg, t, InstantiationConfig(max_artifact_bytes=1))
        self.assertEqual(tiny["excluded_by_byte_limit"], 2)
        self.assertEqual(tiny["portable"]["value"], 2)

    def test_schema_and_seeded_cli(self):
        from jsonschema import Draft202012Validator

        data = ROOT / "essai-12-competency-questions/12-B-role-assignment/controles"
        kg = ROOT / "essai-02-queryfy-local/upstream/org.ttl"
        templates = data / "org-exhaustive_bounded-references.json.gz"
        raw = json.loads(files("enabling_kgrag.templates").joinpath("instance.schema.json").read_text())
        validator = Draft202012Validator(raw)
        Draft202012Validator.check_schema(raw)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            cfg = path / "config.json"
            cfg.write_text(json.dumps({"max_templates": 2, "max_instances": 3,
                                       "max_instances_per_template": 2, "strategy": "sample_distinct", "seed": 9}))
            outputs = []
            for seed in ("17", "233"):
                output = path / ("instances-" + seed + ".jsonl")
                subprocess.run([sys.executable, "-m", "enabling_kgrag.templates.instantiate_cli",
                                "--kg", str(kg), "--templates", str(templates), "--config", str(cfg),
                                "--output", str(output)], check=True, env=dict(os.environ, PYTHONHASHSEED=seed),
                               capture_output=True)
                outputs.append(output.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            docs = [json.loads(line) for line in outputs[0].splitlines()]
            self.assertTrue(0 < len(docs) <= 3)
            for doc in docs:
                validator.validate(doc)
                save_instance(doc, path / "one.json")
                self.assertEqual(load_instance(path / "one.json"), doc)


if __name__ == "__main__":
    unittest.main()
