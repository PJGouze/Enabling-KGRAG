"""Check experiment boundaries without a model backend."""
from copy import deepcopy
import json
from unittest import TestCase, main
from unittest.mock import patch

from controls import fixture
from model_run import generator_input, run
from enabling_kgrag.verbalisation.controlled_language import render
from enabling_kgrag.verbalisation.free_form import model_parse


class Recorder:
    def __init__(self):
        self.payloads = []

    def call(self, instruction, payload, **config):
        self.payloads.append(payload)
        return {"status": "generated", "text": "Which entity matches?"}


class Boundaries(TestCase):
    def test_generator_projections(self):
        frame, lex, *_ = fixture()
        q = render(frame, lex)
        for method in ("M1", "M2", "M3"):
            payload = generator_input(method, frame, lex, q)
            dump = json.dumps(payload)
            self.assertNotIn("urn:16c:", dump)
            self.assertNotIn("Alice", dump)
            self.assertNotIn("answerability", dump)
            self.assertNotIn("reference_sha", dump)
        data = deepcopy(lex)
        for item in data:
            if item["label"] in ("Research Hub", "Administrative Office"):
                item["label"] = "Shared spelling"
        legend = generator_input("M3", frame, data, q)["textual_contract"]["legend"]
        self.assertEqual(sum("Shared spelling" in v.values() for v in legend.values()), 2)

    def test_parser_question_only(self):
        model = Recorder()
        context = fixture()[3]
        parsed, _ = model_parse("Which member?", context, model, seed=16)
        self.assertIsNone(parsed)
        self.assertEqual(model.payloads, [{"question": "Which member?"}])

    def test_retry_filter_and_cap(self):
        model = Recorder()
        ref = {"accepted_controlled_formulations": [{"text_pointer": {"unused": True}}],
               "status": "verbalisable"}
        result = {"decision": "reject", "baseline": {"feedback": ["missing_constraint", "gold_answer"]},
                  "model_parser": {"status": "undetermined"}}
        with patch("model_run.resolve", return_value="Which member?"), patch("model_run.assess", return_value=result):
            report = run("M1", model, ref, fixture())
        self.assertEqual(len(report["attempts"]), 2)
        self.assertEqual(model.payloads[1]["authorized_diagnostics"], ["missing_constraint"])
        self.assertNotIn("gold_answer", json.dumps(model.payloads))

    def test_blocked_never_sent(self):
        model = Recorder()
        result = run("M3", model, {"status": "blocked", "generation_attempt_reasons": ["unresolved_term"]}, None)
        self.assertEqual(result["status"], "ineligible")
        self.assertEqual(model.payloads, [])


if __name__ == "__main__":
    main()
