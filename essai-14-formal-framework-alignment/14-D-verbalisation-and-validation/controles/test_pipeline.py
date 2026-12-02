"""Frame, validator, retry, review and API/CLI/GUI controls for 14-D."""
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from rdflib import Graph, Literal, Namespace, RDF, RDFS, Variable
from streamlit.testing.v1 import AppTest

from enabling_kgrag import load_kg
from enabling_kgrag.patterns.model import Pattern
from enabling_kgrag.templates import Template
from enabling_kgrag.templates.catalogue import TemplateCatalogue
from enabling_kgrag.templates.reference import instantiate_reference
from enabling_kgrag.verbalisation import Lexicon
from enabling_kgrag.verbalisation.backends import ControlledBackend, OllamaBackend
from enabling_kgrag.verbalisation.controlled_language import parse_independent, render
from enabling_kgrag.verbalisation.pipeline import PipelineConfig, prepare, run_instance, summarize, validate
from enabling_kgrag.verbalisation.review import human_metrics, review
from enabling_kgrag.verbalisation.semantic import compare_contracts, read_frame
from enabling_kgrag.verbalisation.workflow import generate

E = Namespace("urn:14d:")
m, member, role, department = map(Variable, ("m", "member", "role", "department"))


def fixture():
    graph = Graph()
    graph.add((E.assignment, E.hasMember, E.alice))
    graph.add((E.assignment, E.hasRole, E.director))
    graph.add((E.assignment, E.hasDepartment, E.research))
    graph.add((E.assignment, RDF.type, E.Membership))
    graph.add((E.assignment, RDF.type, E.Record))
    graph.add((E.alice, RDFS.label, Literal("Alice Founder")))
    graph.add((E.research, RDFS.label, Literal("Research Hub")))
    graph.add((E.director, RDFS.label, Literal("Managing Director")))
    graph.add((E.departments, E.contains, E.archives))
    graph.add((E.archives, RDFS.label, Literal("Archive Centre")))
    graph.add((E.instanceOne, RDFS.label, Literal("Alex")))
    graph.add((E.instanceTwo, RDFS.label, Literal("Alex")))
    kg = load_kg(graph)
    motif = Pattern(((m, E.hasMember, member), (m, E.hasRole, role), (m, E.hasDepartment, department)),
                    ((m, RDF.type, E.Membership),))
    template = Template(motif, (member, role), (department,), (m,), type_provenance=("fixture",))
    record = instantiate_reference(kg, template, {department: E.research})
    return kg, template, record


def adversarial():
    kg, template, record = fixture()
    lexicon = Lexicon(kg.graph)
    frame, lexical, expected, context = prepare(template, record, lexicon)
    good = render(frame, lexical)
    a, b = frame["answer_variables"]
    relation = re.search(r'(item [A-Z]) has ("has member") value (item [A-Z])', good, re.I)
    assert relation, good
    subject, predicate, obj = relation.groups()
    modified = {
        "intact": good,
        "reordered": render(frame, lexical, variant=1),
        "branch_omission": re.sub(r"; " + re.escape(relation[0]), "", good) if "; " + relation[0] in good
                           else good.replace(relation[0]+"; ", ""),
        "broken_join": good.replace(relation[0], relation[0].replace(subject, "item Z", 1)),
        "reversed_relation": good.replace(relation[0], f"{obj} has {predicate} value {subject}"),
        "extra_constraint_same_answers": good[:-1] + f'; {subject} is of type "Record"?',
        "wrong_type": good.replace('"Membership"', '"Record"'),
        "incomplete_projection": good.replace(f"{a} and {b}", a),
        "ambiguous_entity": good.replace('"Research Hub"', '"Alex"'),
        "answer_leak": good[:-1] + '; item Z is the value "Alice Founder"?',
        "negative_cue": "There are no matches. " + good,
    }
    outcomes = []
    for name, question in modified.items():
        validation = validate(question, frame, lexical, expected, context, record, lexicon)
        outcomes.append({"case": name, "question": question, "valid": name in ("intact", "reordered"),
                         "validation": validation})
    # Extra Record is a fact of the sole matching assignment on this fixture, not a logical implication.
    candidate = parse_independent(modified["extra_constraint_same_answers"], context)
    from rdflib.plugins.sparql.evaluate import evalBGP
    from rdflib.plugins.sparql.sparql import QueryContext
    def answers(contract):
        return {tuple(row[v] for v in contract.columns) for row in
                evalBGP(QueryContext(kg.graph, initBindings=contract.parameters), list(contract.triples))}
    assert answers(expected) == answers(candidate)
    assert compare_contracts(expected, candidate) == "semantic_difference"
    return outcomes


class Tests(unittest.TestCase):
    def setUp(self):
        self.kg, self.template, self.reference = fixture()
        self.lexicon = Lexicon(self.kg.graph)

    def test_frame_independent_reconstruction_and_join_tampering(self):
        frame, lexical, expected, _ = prepare(self.template, self.reference, self.lexicon)
        self.assertEqual(len(frame["answer_variables"]), 2)
        self.assertEqual(compare_contracts(expected, read_frame(frame)), "canonical_identity")
        self.assertEqual({label["term"]["value"] for label in lexical} & {str(E.alice), str(E.director)}, set())
        next(o for o in frame["obligations"] if o["kind"] == "coreference")["occurrences"].pop()
        with self.assertRaisesRegex(ValueError, "Shared identity"):
            read_frame(frame)

    def test_adversarial_controls_and_accidental_snapshot_equality(self):
        report = {row["case"]: row for row in adversarial()}
        for name, row in report.items():
            self.assertEqual(row["validation"]["decision"] == "accept", row["valid"], name)
        self.assertIn("answer_disclosure", report["answer_leak"]["validation"]["reference_checks"])
        self.assertIn("shared_identity", report["broken_join"]["validation"]["textual_entailment"]["codes"])
        self.assertIn("relation_direction", report["reversed_relation"]["validation"]["textual_entailment"]["codes"])
        self.assertIn("ambiguous_entity", report["ambiguous_entity"]["validation"]["semantic_parse"]["codes"])

    def test_equivalence_by_inlining_a_parameter(self):
        frame, lex, expected, context = prepare(self.template, self.reference, self.lexicon)
        good = render(frame, lex)
        identifier = next(iter(frame["parameters"]))
        bad = re.sub(rf'{identifier} is the value "Research Hub"; ', "", good)
        if bad == good:
            bad = re.sub(rf'; {identifier} is the value "Research Hub"', "", good)
        parsed = parse_independent(bad.replace(identifier, '"Research Hub"'), context)
        self.assertEqual(compare_contracts(expected, parsed), "demonstrated_equivalence")

    def test_retry_immutability_and_no_reference_release(self):
        before = deepcopy(self.reference)
        payloads = []
        class Stub:
            name = "test-stub"
            def generate(stub, payload, *, seed, variant):
                payloads.append(deepcopy(payload))
                question = render(payload["frame"], payload["lexical_context"], variant=variant)
                if len(payloads) == 1:
                    question = question.rsplit(";", 1)[0] + "?"
                return {"text": question, "status": "generated"}
        row = run_instance(self.template, self.reference, self.lexicon, Stub(), PipelineConfig(formulations=1))
        self.assertEqual(self.reference, before)
        self.assertEqual(len(row["attempts"]), 2)
        self.assertEqual(row["attempts"][-1]["validation"]["decision"], "accept")
        for payload in payloads:
            self.assertEqual(set(payload), {"frame", "lexical_context", "diagnostics"})
            serialized = json.dumps(payload)
            for forbidden in ("Alice Founder", "Managing Director", "answerability", "answer_graph",
                              "instance_id", "witness_index", "perturbation", "answer_tuples"):
                self.assertNotIn(forbidden, serialized)

    def test_composite_public_label_is_withheld_from_generator(self):
        graph = self.kg.graph
        graph.remove((E.research, RDFS.label, None))
        graph.add((E.research, RDFS.label, Literal("Research Hub for Alice Founder")))
        kg = load_kg(graph)
        ref = instantiate_reference(kg, self.template, {department: E.research})
        class NoCall:
            name = "test-abstain"
            def generate(self, *args, **kwargs):
                raise AssertionError("A label containing a reference answer reached the generator")
        row = run_instance(self.template, ref, Lexicon(kg.graph), NoCall())
        self.assertEqual(row["lexical_context"], [])
        self.assertTrue(all(attempt["generation"]["reason"] == "lexical_context_withheld" for attempt in row["attempts"]))

    def test_verified_negative_global_and_three_modes(self):
        negative = instantiate_reference(self.kg, self.template, {department: E.archives})
        self.assertEqual(negative["answerability"], "verified_negative")
        for mode, status in (("automatic", "accept"), ("semi_automatic", "accept"), ("systematic", "pending")):
            row = run_instance(self.template, negative, self.lexicon, ControlledBackend(), PipelineConfig(mode))
            self.assertEqual({r["status"] for r in row["candidates"]}, {status})
            self.assertEqual(len(row["candidates"]), 2)
            self.assertEqual(human_metrics([row])["status"], "pending")
        global_template = Template(self.template.pattern, self.template.answer_variables, (), (m, department),
                                   type_provenance=("fixture",))
        result = instantiate_reference(self.kg, global_template, {})
        row = run_instance(global_template, result, self.lexicon, ControlledBackend())
        self.assertEqual(summarize([row])["accepted_instances"], 1)

    def test_reviews_correction_requires_revalidation_and_independence(self):
        report = run_instance(self.template, self.reference, self.lexicon, ControlledBackend(),
                              PipelineConfig(mode="systematic", formulations=1))
        item = report["candidates"][0]
        base = {"variant_id": item["id"], "naturalness": 4, "semantic_fidelity": 5, "review_seconds": 2}
        report = review(report, {**base, "reviewer": "A", "decision": "accept"},
                        self.template, self.reference, self.lexicon)
        with self.assertRaisesRegex(ValueError, "independent"):
            review(report, {**base, "reviewer": "A", "decision": "reject"},
                   self.template, self.reference, self.lexicon)
        report = review(report, {**base, "reviewer": "B", "decision": "reject"},
                        self.template, self.reference, self.lexicon)
        correction = {"variant_id": item["id"], "reviewer": "C", "role": "adjudicator",
                      "decision": "correct", "adjudication_seconds": 3, "correction_seconds": 4,
                      "corrected_text": render(report["frame"], report["lexical_context"], variant=1)}
        report = review(report, correction, self.template, self.reference, self.lexicon)
        self.assertEqual(report["candidates"][-1]["automatic"], "accept")
        self.assertEqual(report["candidates"][-1]["status"], "pending")
        self.assertEqual(human_metrics([report])["decision_agreement"], 0)

    def test_cli_and_api_parity_local_backend_only(self):
        with self.assertRaisesRegex(ValueError, "loopback"):
            OllamaBackend("test", endpoint="https://example.com")
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            graph, template, source, config, output = [folder/p for p in ("fixture.nt","template.json",
                                                                          "data.json","config.json","out.json")]
            self.kg.graph.serialize(graph, format="nt")
            template.write_text(json.dumps(self.template.to_document()))
            source.write_text(json.dumps([self.reference]))
            config.write_text("{}")
            subprocess.run([sys.executable, "-m", "enabling_kgrag.cli", "validate-questions",
                            "--kg", str(graph), "--template", str(template), "--instances", str(source),
                            "--config", str(config), "--output", str(output)], check=True)
            self.assertEqual(json.loads(output.read_text()),
                             generate(self.kg, [self.reference], {self.template.template_id:self.template}))

    def test_gui_generation_and_review(self):
        app = AppTest.from_string("""
import streamlit as st
from test_pipeline import fixture
from enabling_kgrag.templates.catalogue import TemplateCatalogue
from enabling_kgrag.explorer.question_review import render
kg, template, record = fixture()
selection = {"selected_ids": [record["instance_id"]], "selected": [record],
             "request": {"formulations_per_instance": 1}}
catalogue = TemplateCatalogue({"templates": [{"template": template.to_document()}]})
render(kg, selection, catalogue, st.session_state, "test_")
""").run(timeout=20)
        app.selectbox(key="test_language_mode").set_value("systematic").run(timeout=20)
        app.button(key="test_language_run").click().run(timeout=20)
        self.assertFalse(app.exception)
        app.text_input(key="test_language_reviewer").set_value("unit-test").run(timeout=20)
        app.button(key="test_language_seal_natural").click().run(timeout=20)
        app.button(key="test_language_submit").click().run(timeout=20)
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["test_language_report"]["human"]["events"], 1)

if __name__ == "__main__":
    unittest.main()
