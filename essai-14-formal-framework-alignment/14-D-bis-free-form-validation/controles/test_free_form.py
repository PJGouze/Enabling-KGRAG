"""Exercise release gating and model I/O contracts without requiring a model."""
import json
import unittest

from rdflib import Graph, Literal, URIRef
from rdflib.namespace import RDFS

from enabling_kgrag.verbalisation.free_form import assess, public_frame, read_model_contract
from enabling_kgrag.verbalisation.lexicon import Lexicon, NOBEL_CATEGORY_POLICY
from enabling_kgrag.verbalisation.semantic import ParseIssue, label_cache
from validation_cases import evaluate, fixture


class FixedResponses:
    """Supply explicitly constructed outputs to test the adapter, not model quality."""

    def __init__(self, contract):
        self.contract = contract
        self.payloads = []

    def call(self, prompt, payload, **options):
        self.payloads.append(payload)
        response = self.contract if len(self.payloads) == 1 else {"verdict": "entails"}
        return {"text": json.dumps(response)}


def reconstructed():
    return {"columns": ["member", "role"], "parameters": {"department": "Research Hub"},
            "triples": [["?assignment", "has member", "?member"], ["?assignment", "has role", "?role"],
                        ["?assignment", "has department", "?department"],
                        ["?assignment", "rdf:type", "Membership"]], "guards": []}


class FreeFormTests(unittest.TestCase):
    def test_namespace_qualifiers_and_collisions(self):
        category = URIRef("http://data.nobelprize.org/resource/category/Chemistry")
        vocabulary = URIRef("http://data.nobelprize.org/terms/Chemistry")
        graph = Graph()
        for term in (category, vocabulary):
            graph.add((term, RDFS.label, Literal("Chemistry")))
        lexicon = Lexicon(graph, alias_policy=NOBEL_CATEGORY_POLICY)
        context = label_cache(lexicon)
        for term in (category, vocabulary):
            alias = lexicon.resolve(term, "entity")
            self.assertFalse(alias.ambiguous_with)
            self.assertEqual(context.resolve(alias.text, "entity"), term)
        with self.assertRaisesRegex(ParseIssue, "ambiguous_entity"):
            context.resolve("Chemistry", "entity")
        graph.add((URIRef("urn:collision"), RDFS.label, Literal("Chemistry (Nobel category resource)")))
        self.assertTrue(Lexicon(graph, alias_policy=NOBEL_CATEGORY_POLICY).resolve(category, "entity").ambiguous_with)

    def test_parser_input_and_experimental_vote_are_independent(self):
        inputs = fixture()
        question = "Which member and role belong to a Membership in Research Hub?"
        model = FixedResponses(reconstructed())
        result = assess(question, *inputs, model)
        self.assertEqual(model.payloads[0], {"question": question})
        self.assertEqual(result["model_parser"]["status"], "canonical_identity")
        self.assertEqual(result["experimental_decision"], "accept")
        self.assertEqual(result["decision"], "undetermined")
        serialized = json.dumps(public_frame(*inputs[:2]))
        self.assertNotIn("urn:14d:", serialized)
        self.assertNotIn("Alice Founder", serialized)

    def test_model_votes_cannot_override_contract_changes(self):
        contract = reconstructed()
        contract["triples"].append(["?assignment", "rdf:type", "Record"])
        result = assess("What is the member and role of a Research Hub membership record?",
                        *fixture(), FixedResponses(contract))
        self.assertEqual(result["model_parser"]["status"], "semantic_difference")
        self.assertEqual(result["experimental_decision"], "reject")

    def test_malformed_contract_and_reservation(self):
        contract = reconstructed()
        contract["columns"] = ["member", "member"]
        with self.assertRaisesRegex(ParseIssue, "answer_projection"):
            read_model_contract(contract, fixture()[3])
        cases = evaluate()
        self.assertEqual(len(cases["14-D"]), 11)
        self.assertEqual(len(cases["held_out_14-D-bis"]), 5)


if __name__ == "__main__":
    unittest.main()
