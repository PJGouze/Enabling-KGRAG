"""Hand-checkable evaluation controls, independent of the generator."""

from copy import deepcopy
from importlib.resources import files
import json
import unittest

from jsonschema import Draft202012Validator
from rdflib import BNode, Graph, URIRef

from enabling_kgrag import load_kg
from enabling_kgrag.evaluation import evaluate
from enabling_kgrag.evaluation.evidence import _check
from enabling_kgrag.evaluation.complexity import contract, inspect
from enabling_kgrag.patterns.model import rdf_term


def uri(name):
    return URIRef("urn:" + name)


class EvaluationControls(unittest.TestCase):
    def setUp(self):
        self.kg = load_kg(Graph().add((uri("a"), uri("p"), uri("b"))))
        self.finger = self.kg.metadata["graph_sha256"]
        self.a = {
            "instance_id": "a", "graph_fingerprint": self.finger, "template_id": "x",
            "answer_variable": "answer", "answer_query": "SELECT ?answer WHERE { <urn:a> <urn:p> ?answer }",
            "answers": [rdf_term(uri("b"))], "completeness_status": {"answers": "exact"},
            "gp_rooted_class": "direct", "topology_id": "line",
            "parameters": {}, "eligible": True,
        }
        self.b = {**self.a, "instance_id": "b", "template_id": "y", "eligible": False}
        self.oracle = {"version": "fixture-v1", "type": "exhaustive_oracle",
                       "field": "template_id", "keys": ["x", "y"]}

    def test_coverage_diversity_and_order(self):
        options = {"oracle": self.oracle}
        report = evaluate(self.kg, [self.a, self.b, self.a], annotations=options)
        self.assertEqual(report, evaluate(self.kg, [self.b, self.a, self.a], annotations=options))
        self.assertEqual(report["dataset"]["duplicate_records"], 1)
        self.assertEqual(report["metrics"]["M01"]["value"]["triple_pattern_histogram"], {1: 2})
        self.assertEqual(report["metrics"]["M02"]["value"]["relations"]["value"], 1)
        self.assertEqual(report["metrics"]["M03"]["value"]["proportions"], {"direct": 1})
        self.assertEqual(report["metrics"]["M04"]["value"]["cardinality_distribution"]["value"], {1: 1})
        self.assertEqual(report["metrics"]["M08"]["value"]["template"]["value"]["D1"], 2)
        self.assertEqual(report["metrics"]["M14"]["value"]["coverage"], 1)
        partial = evaluate(self.kg, [self.a], annotations=options)
        self.assertEqual(partial["metrics"]["M14"]["value"]["coverage"], 0.5)
        empty = evaluate(self.kg, [], annotations={"oracle": {**self.oracle, "keys": []}})
        self.assertEqual(empty["metrics"]["M14"]["status"], "not_applicable")
        schema = json.loads(files("enabling_kgrag.evaluation").joinpath("schema.json").read_text())
        Draft202012Validator(schema).validate(json.loads(json.dumps(report)))

    def test_quota_examples_and_empty_output(self):
        def report(a, b):
            rows = [{**self.a, "instance_id": f"{key}-{i}", "bin": key}
                    for key, n in (("a", a), ("b", b)) for i in range(n)]
            metrics = evaluate(self.kg, rows, annotations={"eligibility_field": "eligible", "distribution": {
                "field": "bin", "target": {"a": "1/2", "b": "1/2"}, "allocated": {"a": 50, "b": 50},
                "reference": {"id": "fixture", "kind": "uniform", "shares": {"a": "1/2", "b": "1/2"}},
                "capacity_by_stratum": {"b": {"status": "exact", "value": 40}},
            }})["metrics"]
            stage = metrics["M15"]["value"]["produced"]
            self.assertEqual(stage["tv"], metrics["M16"])
            return stage
        small = report(10, 10)
        self.assertEqual(small["tv"]["value"], 0)
        self.assertEqual(small["fulfilment"]["value"], 0.2)
        medium = report(60, 40)
        self.assertEqual(medium["tv"]["value"], 0.1)
        self.assertEqual(medium["fulfilment"]["value"], 0.9)
        self.assertEqual(medium["confirmed_infeasible"]["b"], 10)
        self.assertEqual(report(0, 0)["tv"]["status"], "not_applicable")
        self.assertEqual(report(0, 0)["fulfilment"]["value"], 0)

    def test_bounds_truncation_and_conflicts(self):
        bounded = deepcopy(self.a)
        bounded["completeness_status"] = {"answers": "lower_bound", "evidence_search": "exact",
                                          "evidence_export": "lower_bound"}
        bounded["evidence_by_answer"] = [{"answer": rdf_term(uri("b")), "bindings": [], "proofs": [],
                                         "binding_count": 2, "distinct_proof_count": 1}]
        capacity = {"template_id": "x", "graph_fingerprint": self.finger,
                    "formal": {"status": "lower_bound", "observed_lower_bound": 3}}
        metrics = evaluate(self.kg, [bounded], capacities=[capacity])["metrics"]
        self.assertEqual(metrics["M04"]["value"]["cardinality_lower_bounds"], {"a": 1})
        self.assertEqual(metrics["M17"]["value"][0]["formal"]["value"], 3)
        self.assertEqual(metrics["M18"]["value"]["per_answer"]["a"][0]["bindings"]["value"], 2)
        self.assertEqual(metrics["M18"]["value"]["joint_pass_rate_on_exported_witnesses"]["status"], "not_applicable")
        merged = evaluate(self.kg, [bounded, self.a])
        self.assertEqual(merged["dataset"]["completeness_disagreements"]["a"]["answers"], ["exact", "lower_bound"])

    def test_join_alternate_and_renaming(self):
        query = "SELECT ?a WHERE { ?x <urn:p> ?a . ?x <urn:q> <urn:c> . }"
        triples, tables, [root] = contract(query)
        x = next(term for term in triples[0] if str(term) == "x")
        p, q, a, c = map(uri, ("p", "q", "a", "c"))
        for label in ("original", "renamed"):
            left, right = BNode(label), BNode("other")
            first, second, split = (left, p, a), (left, q, c), (right, q, c)
            graph = {first, second, split}
            bind = {x: left, root: a}
            self.assertEqual(_check(graph, triples, tables, root, {}, a, {first, second}, bind), "pass")
            self.assertEqual(_check(graph, triples, tables, root, {}, a, {first}, bind), "missing_branch")
            self.assertEqual(_check(graph, triples, tables, root, {}, a, {first, split}, bind), "incorrect_join")
            self.assertEqual(_check(graph, triples, tables, root, {}, a, {first, second}, {x: right, root: a}),
                             "pass_alternate")
            self.assertEqual(_check(graph, triples, tables, root, {}, a, graph, bind), "pass_with_surplus")

    def test_rooted_adaptation(self):
        query = "SELECT ?a WHERE { ?a <urn:p> ?b . ?b <urn:q> ?c }"
        renamed = "SELECT ?x WHERE { ?y <urn:s> ?z . ?x <urn:r> ?y }"
        root_shifted = "SELECT ?b WHERE { ?a <urn:p> ?b . ?b <urn:q> ?c }"
        shape = lambda source: inspect({"answer_query": source})["local_rooted_shape"]
        self.assertEqual(shape(query), shape(renamed))
        self.assertNotEqual(shape(query), shape(root_shifted))

    def test_no_requested_slots_and_missing_annotation(self):
        row = {**self.a, "bin": "a"}
        annotations = {"distribution": {"field": "bin", "target": {"a": 1}, "allocated": {"a": 0}}}
        metrics = evaluate(self.kg, [row], annotations=annotations)["metrics"]
        self.assertEqual(metrics["M15"]["value"]["produced"]["fulfilment"]["status"], "not_applicable")
        self.assertEqual(metrics["M14"]["status"], "unknown")
        self.assertIsNone(metrics["M14"]["value"])

    def test_process_units(self):
        stages = [
            {"kind": "expansion", "stage": "templates", "parent_count": 2, "child_count": 7},
            {"stage": "retention", "unit": "instance", "entered": 4,
             "dispositions": {"pass": 2, "rejected": 1, "unresolved": 1}},
            {"stage": "retention", "unit": "instance", "entered": 0,
             "dispositions": {"pass": 0, "rejected": 0, "unresolved": 0}},
        ]
        profiles = evaluate(self.kg, [], annotations={"stages": stages})["metrics"]["M20"]["value"]
        self.assertEqual(profiles[0]["survival"]["status"], "not_applicable")
        self.assertEqual(profiles[1]["survival"]["value"], 0.5)
        self.assertEqual(profiles[2]["survival"]["status"], "not_applicable")


if __name__ == "__main__":
    unittest.main()
