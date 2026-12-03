"""Diagnostic interventions validate the evaluator independently of model quality."""
from dataclasses import fields
import json
from pathlib import Path
import sys
import unittest

from rdflib import BNode, Graph, Literal, Namespace, RDF, RDFS, Variable, XSD

from enabling_kgrag import load_kg
from enabling_kgrag.dataset.contexts import decode_rows
from enabling_kgrag.evaluation.kgqa import EvaluationInput, linking, model_input, prediction, score
from enabling_kgrag.evaluation.kgqa_baselines import LocalSparqlBaseline, NeighborhoodBaseline, PublicLinker
from enabling_kgrag.patterns.model import Pattern
from enabling_kgrag.templates import Template
from enabling_kgrag.templates.reference import instantiate_reference
from enabling_kgrag.verbalisation.semantic import ParseIssue

E = Namespace("urn:14f:")


def build_fixture():
    ax, ay, anchor, joined = map(Variable, ("ax", "ay", "anchor", "joined"))
    graph = Graph()

    def witness(subject, location, a, b, cls=None):
        rows = {(subject, E.location, location), (subject, E.first, a), (subject, E.second, b)}
        if cls is not None:
            rows.add((subject, RDF.type, cls))
        for row in rows:
            graph.add(row)
        return rows

    pair = E.alice, Literal("01", datatype=XSD.integer, normalize=False)
    first = witness(E.w1, E.city, *pair, E.Assignment)
    alternate = witness(E.w2, E.city, *pair, E.Assignment)
    wrong = witness(E.w3, E.other, E.bob, E.unknown, E.Assignment)
    untyped = witness(E.w4, E.city, E.bob, E.unknown, E.Decoy)
    reversed_edge = (E.city, E.location, E.w1)
    graph.add(reversed_edge)
    motif = Pattern(((joined, E.location, anchor), (joined, E.first, ax), (joined, E.second, ay)),
                    ((joined, RDF.type, E.Assignment),))
    template = Template(motif, (ax, ay), (anchor,), (joined,), type_provenance=("fixture",))
    kg = load_kg(graph)

    def reference(value):
        obj = instantiate_reference(kg, template, {anchor: value})
        return {"Eq": obj["parameters"], "Ea": obj["answers"], "Ga": obj["answer_graph"]["triples"],
                "metadata": {"template": template.to_document()}}

    pos, neg = reference(E.city), reference(E.nowhere)
    answer = decode_rows(pos["Ea"])
    wrong_answer = decode_rows(reference(E.other)["Ea"])
    exact = first | alternate
    missing_branch = {r for r in exact if r[1] != E.second}
    split_join = {r for r in first if r[1] != E.second} | {r for r in alternate if r[1] == E.second}
    reversed_relation = {r for r in first if r[1] != E.location} | {reversed_edge}
    fabricated = {(E.w1, E.second, E.madeUp)}
    cases = {
        "exact": (pos, prediction("answered", answer, exact)),
        "missing_branch": (pos, prediction("answered", answer, missing_branch)),
        "broken_join": (pos, prediction("answered", answer, split_join)),
        "wrong_input": (pos, prediction("answered", wrong_answer, wrong)),
        "reversed_relation": (pos, prediction("answered", answer, reversed_relation)),
        "omitted_class": (pos, prediction("answered", answer | wrong_answer, exact | untyped)),
        "sufficient_alternate": (pos, prediction("answered", answer, alternate)),
        "extra_distractors": (pos, prediction("answered", answer, exact | wrong)),
        "fabricated": (pos, prediction("answered", {(E.alice, E.madeUp)}, fabricated | missing_branch)),
        "no_evidence": (pos, prediction("answered", answer)),
        "wrong_answer_full_proof": (pos, prediction("answered", wrong_answer, exact)),
        "false_negative_answer": (neg, prediction("answered", answer, exact)),
        "verified_empty": (neg, prediction("answered")),
        "abstained": (neg, prediction("abstained")),
        "interrupted": (neg, prediction("timeout")),
    }
    return graph, cases


def controls():
    graph, cases = build_fixture()
    return {name: score(ref, pred, graph) for name, (ref, pred) in cases.items()}


class DiagnosticTests(unittest.TestCase):
    def test_controlled_outcomes(self):
        r = controls()
        for case in ("missing_branch", "broken_join", "reversed_relation", "no_evidence"):
            self.assertEqual(r[case]["quadrant"], "exact_insufficient")
            self.assertEqual(r[case]["joint_evidence_recall"], 0)
        for case in ("exact", "extra_distractors", "sufficient_alternate"):
            self.assertEqual(r[case]["quadrant"], "exact_sufficient")
        self.assertLess(r["extra_distractors"]["triples"]["precision"], 1)
        self.assertEqual(r["wrong_input"]["quadrant"], "incorrect_insufficient")
        self.assertEqual(r["omitted_class"]["quadrant"], "incorrect_sufficient")
        self.assertEqual(r["wrong_answer_full_proof"]["quadrant"], "incorrect_sufficient")
        self.assertFalse(r["sufficient_alternate"]["exhaustive"])
        self.assertTrue(r["exact"]["exhaustive"])
        self.assertEqual(r["fabricated"]["invalid_triples"], 1)
        self.assertEqual(r["fabricated"]["grounded_answer_precision"], 0)

    def test_negative_abstention_and_timeout(self):
        r = controls()
        self.assertTrue(r["verified_empty"]["exact_match"])
        self.assertIsNone(r["verified_empty"]["joint_evidence_recall"])
        self.assertTrue(r["false_negative_answer"]["negative_false_answer"])
        self.assertFalse(r["abstained"]["exact_match"])
        self.assertFalse(r["interrupted"]["exact_match"])
        self.assertIsNone(r["interrupted"]["answerability_correct"])

    def test_role_accuracy_and_blind_input(self):
        g = Graph()
        row = {"q": "A question?", "Eq": {"p": {"kind": "iri", "value": str(E.city)}}}
        item = model_input(row, g)
        self.assertEqual({f.name for f in fields(item)}, {"question", "parameters", "graph"})
        self.assertEqual(linking({"z": row["Eq"]["p"]}, row["Eq"])["terms"]["f1"], 1)
        self.assertFalse(linking({"z": row["Eq"]["p"]}, row["Eq"])["exact"])
        item.parameters.clear()
        self.assertIn("p", row["Eq"])

    def test_order_and_lexical_identity(self):
        graph, cases = build_fixture()
        ref, good = cases["exact"]
        swapped = {**good, "answers": [list(reversed(t)) for t in good["answers"]]}
        self.assertFalse(score(ref, swapped, graph)["exact_match"])
        changed = json.loads(json.dumps(good))
        for term in changed["answers"][0]:
            if term["kind"] == "literal":
                term["value"] = "1"
        self.assertFalse(score(ref, changed, graph)["exact_match"])
        self.assertFalse(score(ref, prediction("answered", {(BNode("unscoped"), E.alice)}), graph)["exact_match"])

    def test_entity_ambiguity_and_search_graph_scope(self):
        question = ('Which values for item B satisfy these conditions: item A is the value "Lab"; '
                    'item A has "has result" value item B?')
        graph = Graph().add((E.lab, E.hasResult, E.answer)).add((E.lab, RDFS.label, Literal("Lab")))
        eq = {"item a": {"kind": "iri", "value": str(E.lab)}}
        system = NeighborhoodBaseline()
        self.assertEqual(system.predict(EvaluationInput(question, eq, graph))["status"], "answered")
        ambiguous = Graph()
        for row in graph:
            ambiguous.add(row)
        ambiguous.add((E.otherLab, RDFS.label, Literal("Lab")))
        with self.assertRaisesRegex(ParseIssue, "ambiguous_entity"):
            PublicLinker(ambiguous).link(question)
        self.assertEqual(system.predict(EvaluationInput(question, eq, Graph()))["status"], "abstained")

    def test_local_adapter_executes_only_predicted_local_bgp(self):
        graph = Graph().add((E.s, E.p, E.o))
        model = LocalSparqlBaseline("local-fixture")
        model.model.revision = "fixture"
        model.model._request = lambda *_: {"response": "SELECT ?x WHERE { <urn:14f:s> <urn:14f:p> ?x . }"}
        result = model.predict(EvaluationInput("What is the object?", {}, graph))
        self.assertEqual(decode_rows(result["answers"]), {(E.o,)})
        self.assertEqual(decode_rows(result["evidence"]), set(graph))
        model.model._request = lambda *_: {
            "response": "SELECT ?x WHERE { SERVICE <http://example.org> { ?x <urn:14f:p> <urn:14f:o> } }"}
        self.assertEqual(model.predict(EvaluationInput("What is the object?", {}, graph))["status"], "error")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--output":
        Path(sys.argv.pop(2)).write_text(json.dumps(controls(), ensure_ascii=False, indent=2) + "\n")
        sys.argv.pop(1)
    unittest.main()
