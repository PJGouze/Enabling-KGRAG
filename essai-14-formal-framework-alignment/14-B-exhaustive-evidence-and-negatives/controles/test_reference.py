"""14-B synthetic tests for coverage, budgets, substitutions and exchange."""
from dataclasses import replace
from importlib.resources import files
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from rdflib import BNode, Graph, Namespace, RDF, Variable
from rdflib.compare import isomorphic

from enabling_kgrag import ValidationBudget, load_kg
from enabling_kgrag.patterns.model import Pattern, decode_term, rdf_term
from enabling_kgrag.templates import Template
from enabling_kgrag.templates.negatives import NegativePolicy, generate_negatives
from enabling_kgrag.templates.reference import ReferenceBudget, instantiate_reference, verify_reference
from enabling_kgrag.verbalisation import Grounding

E = Namespace("urn:14b:")
m, p, r, d = map(Variable, ("membership", "person", "role", "department"))
PATTERN = Pattern(((m, E.person, p), (m, E.role, r), (m, E.department, d)), ((m, RDF.type, E.Assignment),))
GLOBAL = Template(PATTERN, (p, r), (), (m, d), type_provenance=("fixture",))
BOUND = Template(PATTERN, (p,), (r, d), (m,), type_provenance=("fixture",))
ACTIVE = {r: E.lead, d: E.research}
OTHER = {r: E.member, d: E.operations}

def terms(rows):
    return {tuple(map(decode_term, row)) for row in rows}

def graph_of(triples):
    graph = Graph()
    for triple in triples:
        graph.add(triple)
    return graph

def fixture(rename="a"):
    graph = Graph()
    for i, (person, role, department, typed) in enumerate((
        (E.alice, E.lead, E.research, True), (E.alice, E.lead, E.research, True),
        (E.bob, E.lead, E.research, True), (E.carol, E.member, E.operations, True),
        (E.eve, E.member, E.research, False),
    )):
        membership = BNode(rename + str(i))
        graph.add((membership, E.person, person))
        graph.add((membership, E.role, role))
        graph.add((membership, E.department, department))
        if typed:
            graph.add((membership, RDF.type, E.Assignment))
    return graph

class Evidence(unittest.TestCase):
    def setUp(self):
        self.kg = load_kg(fixture())

    def test_complete_ga_with_alternates_and_retention(self):
        row = instantiate_reference(self.kg, GLOBAL, {}, ReferenceBudget(max_retained_bindings=1))
        self.assertTrue(row["reference_complete"])
        self.assertEqual(row["counts"]["answer_tuples"], 3)
        self.assertEqual(row["counts"]["satisfying_bindings"], 4)
        self.assertEqual(row["counts"]["distinct_witnesses"], 4)
        self.assertEqual(row["counts"]["retained_distinct_witnesses"], 1)
        self.assertEqual(row["answer_graph"]["triple_count"], 16)
        self.assertEqual(row["completeness"]["witness_index"], "lower_bound")
        self.assertEqual(row["stop_reasons"]["witness_index"], "retention_bindings")
        self.assertTrue(all(value for key, value in row["verification"].items() if key != "status"))

    def test_distinct_shared_triples_and_snapshot_terms(self):
        x = Variable("project")
        graph = fixture()
        graph.add((E.research, E.project, E.p1))
        graph.add((E.research, E.project, E.p2))
        pattern = replace(PATTERN, triples=(*PATTERN.triples, (d, E.project, x)))
        template = Template(pattern, (p, x), (), (m, d, r), type_provenance=("fixture",))
        kg = load_kg(graph)
        row = instantiate_reference(kg, template, {})
        ga = terms(row["answer_graph"]["triples"])
        self.assertTrue(row["reference_complete"])
        self.assertEqual(row["counts"]["answer_tuples"], 4)
        self.assertEqual(row["counts"]["satisfying_bindings"], 6)
        self.assertEqual(len(ga), 14)
        self.assertLess(len(ga), 6 * 5)
        self.assertTrue(ga <= set(kg.graph))

    def test_sufficiency_does_not_imply_exhaustiveness(self):
        row = instantiate_reference(self.kg, GLOBAL, {})
        ga, answers = terms(row["answer_graph"]["triples"]), terms(row["answers"])
        alice_membership = next(s for s, pred, value in ga if pred == E.person and value == E.alice)
        smaller = {triple for triple in ga if triple[0] != alice_membership}
        check = verify_reference(self.kg.graph, GLOBAL, {}, answers, smaller)
        self.assertTrue(check["graph_answers_equal"])
        self.assertFalse(check["witness_union_equal"])
        bob_membership = next(s for s, pred, value in ga if pred == E.person and value == E.bob)
        omitted = ga - {(bob_membership, E.department, E.research)}
        self.assertFalse(verify_reference(self.kg.graph, GLOBAL, {}, answers, omitted)["graph_answers_equal"])
        unrelated = next(s for s, pred, value in ga if pred == E.person and value == E.carol)
        split = omitted | {(unrelated, E.department, E.research)}
        result = verify_reference(self.kg.graph, GLOBAL, {}, answers, split)
        self.assertFalse(result["graph_answers_equal"])
        self.assertFalse(result["source_contains_graph"])

    def test_blank_node_renaming_and_types(self):
        left = instantiate_reference(self.kg, GLOBAL, {})
        right = instantiate_reference(load_kg(fixture("renamed")), GLOBAL, {})
        self.assertEqual(left, right)
        ga = terms(left["answer_graph"]["triples"])
        self.assertTrue(any(isinstance(s, BNode) for s, _, _ in ga))
        self.assertTrue(all((s, RDF.type, E.Assignment) in ga for s, _, _ in ga))
        renamed = {s: BNode() for s, _, _ in ga}
        self.assertTrue(isomorphic(graph_of(ga), graph_of((renamed[s], p, o) for s, p, o in ga)))

    def test_independent_budgets_leave_diagnostics(self):
        for budget, field, reason in [
            (ReferenceBudget(search=ValidationBudget(bindings=1)), "search", "bindings"),
            (ReferenceBudget(max_answers=1), "answers", "answer_tuples"),
            (ReferenceBudget(max_graph_triples=3), "answer_graph", "graph_triples"),
            (ReferenceBudget(max_graph_bytes=10), "answer_graph", "graph_bytes"),
        ]:
            with self.subTest(field=field, reason=reason):
                row = instantiate_reference(self.kg, GLOBAL, {}, budget)
                self.assertEqual(row["stop_reasons"][field], reason)
                self.assertFalse(row["reference_complete"])
                self.assertFalse(row["answer_graph"]["exhaustive"])
                self.assertEqual(row["answerability"], "indeterminate")
                if field != "search":
                    self.assertEqual(row["completeness"]["search"], "exact")
        oracle = instantiate_reference(self.kg, GLOBAL, {}, ReferenceBudget(max_oracle_bindings=1))
        self.assertEqual(oracle["verification"], {"status": "incomplete", "reason": "oracle_bindings"})
        self.assertFalse(oracle["reference_complete"])

    def test_verified_empty_and_linguistic_boundary(self):
        row = instantiate_reference(self.kg, BOUND, {r: E.member, d: E.research})
        self.assertEqual(row["answerability"], "verified_negative")
        self.assertEqual(row["answers"], [])
        self.assertEqual(row["answer_graph"]["triples"], [])
        self.assertTrue(row["answer_graph"]["exhaustive"])
        self.assertNotIn("answerability", vars(Grounding.from_instance(row)))

    def test_finite_perturbations_and_capacity(self):
        report = generate_negatives(self.kg, BOUND, [ACTIVE, OTHER], NegativePolicy(max_substitutions=2))
        self.assertEqual(report["negative_capacity"], {"observed": 2, "status": "exact"})
        self.assertGreater(report["status_counts"]["positive_after_substitution"], 0)
        self.assertGreater(report["status_counts"]["duplicate"], 0)
        for candidate in report["candidates"]:
            self.assertTrue(candidate["perturbation"]["positive_parent_id"])
            self.assertTrue(candidate["perturbation"]["substitutions"])
        short = generate_negatives(self.kg, BOUND, [ACTIVE], NegativePolicy(max_candidates=1))
        self.assertIn("total_candidates", short["stop_reasons"])
        self.assertNotEqual(short["negative_capacity"]["status"], "exact")
        bad = generate_negatives(self.kg, BOUND, [ACTIVE], universe={r: [E.invented], d: []})
        self.assertEqual(bad["status_counts"]["incompatible"], 1)
        self.assertEqual(set(self.kg.graph), set(load_kg(fixture()).graph))

    def test_interrupted_candidate_cannot_be_negative(self):
        from enabling_kgrag.templates import reference
        verify = reference.verify_reference
        def verify_or_interrupt(graph, template, parameters, answers, triples, budget, **options):
            if not answers:
                raise TimeoutError("oracle_wall_time")
            return verify(graph, template, parameters, answers, triples, budget, **options)
        with patch.object(reference, "verify_reference", side_effect=verify_or_interrupt):
            report = generate_negatives(self.kg, BOUND, [ACTIVE], universe={r: [E.member], d: []})
        self.assertEqual(report["status_counts"]["indeterminate"], 1)
        self.assertEqual(report["status_counts"]["verified_negative"], 0)
        self.assertNotEqual(report["negative_capacity"]["status"], "exact")

    def test_cli_and_schemas(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            paths = [folder / p for p in ("fixture.nt", "template.json", "job.json", "result.json")]
            graph, template, job, output = paths
            fixture().serialize(graph, format="nt")
            template.write_text(json.dumps(BOUND.to_document()))
            module = files("enabling_kgrag.templates")
            reference_schema = json.loads(module.joinpath("reference.schema.json").read_text())
            registry = Registry().with_resource(reference_schema["$id"], Resource.from_contents(reference_schema))
            for command, inputs, schema in (
                ("reference", {"parameters": {str(v): rdf_term(t) for v, t in ACTIVE.items()}}, reference_schema),
                ("negatives", {"parents": [{str(v): rdf_term(t) for v, t in ACTIVE.items()}]},
                 json.loads(module.joinpath("negative-generation.schema.json").read_text())),
            ):
                job.write_text(json.dumps(inputs))
                subprocess.run([sys.executable, "-m", "enabling_kgrag.cli", command,
                                "--kg", str(graph), "--template", str(template),
                                "--job", str(job), "--output", str(output)], check=True)
                row = json.loads(output.read_text())
                Draft202012Validator(schema, registry=registry).validate(row)
                del row["budget"]
                kg = load_kg(graph)
                expected = instantiate_reference(kg, BOUND, ACTIVE) if command == "reference" else generate_negatives(kg, BOUND, [ACTIVE])
                self.assertEqual(row, expected)

if __name__ == "__main__":
    unittest.main()
