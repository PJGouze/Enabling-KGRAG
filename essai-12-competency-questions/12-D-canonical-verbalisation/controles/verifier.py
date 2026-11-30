"""Answer-blindness, lexical provenance, fidelity controls and CLI parity."""

from collections import Counter
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import unittest

from jsonschema import Draft202012Validator
from rdflib import BNode, Graph, Literal, RDFS, URIRef, Variable
from rdflib.namespace import FOAF
from rdflib.plugins.sparql import prepareQuery

from enabling_kgrag import load_kg
from enabling_kgrag.patterns.model import Guard, Pattern, rdf_term
from enabling_kgrag.templates.model import Template
from enabling_kgrag.verbalisation import Grounding, Lexicon, verbalise

from rejouer import HERE, ROOT, read


def uri(local):
    return URIRef(f"urn:test:{local}")


class DoNotReadGold(dict):
    def __getitem__(self, key):
        if key in {"answers", "answer_cardinality", "evidence_by_answer", "evidence_query"}:
            raise AssertionError(f"Forbidden verbalizer input: {key}")
        return super().__getitem__(key)

    def get(self, key, default=None):
        if key in {"answers", "answer_cardinality", "evidence_by_answer", "evidence_query"}:
            raise AssertionError(f"Forbidden verbalizer input: {key}")
        return super().get(key, default)


class VerbalisationControls(unittest.TestCase):
    def setUp(self):
        self.source = DoNotReadGold({
            "instance_id": "test", "template_id": "template", "graph_fingerprint": "snapshot",
            "answer_variable": "a", "parameters": {"x": rdf_term(uri("root"))},
            "answer_query": "SELECT ?a WHERE { VALUES ?x { <urn:test:root> } ?x <urn:test:member> ?a }",
            "answers": ["secret"], "evidence_by_answer": ["secret-proof"],
        })

    def test_answer_blind_and_no_mutation(self):
        grounding = Grounding.from_instance(self.source)
        graph = Graph().add((uri("root"), RDFS.label, Literal("Committee", lang="en")))
        result = verbalise(grounding, Lexicon(graph))
        self.assertEqual(result["status"], "generated")
        self.assertNotIn("secret", json.dumps(result))
        self.assertEqual(dict.__getitem__(self.source, "answers"), ["secret"])
        self.assertEqual(dict.__getitem__(self.source, "evidence_by_answer"), ["secret-proof"])
        with self.assertRaises(TypeError):
            verbalise(self.source, Lexicon(graph))

    def test_label_provenance_and_ambiguity(self):
        graph, ontology = Graph(), Graph()
        graph.add((uri("root"), FOAF.givenName, Literal("John")))
        graph.add((uri("another"), FOAF.givenName, Literal("John")))
        graph.add((uri("root"), RDFS.label, Literal("Comité", lang="fr")))
        ontology.add((uri("member"), RDFS.label, Literal("member", lang="en")))
        lexicon = Lexicon(graph, ontology)
        self.assertEqual(lexicon.resolve(uri("member"), "predicate").source, "ontology_annotation")
        self.assertEqual(lexicon.resolve(uri("otherThing"), "entity").text, "other thing")
        self.assertEqual(lexicon.resolve(BNode("x"), "entity").source, "formal_fallback")
        result = verbalise(Grounding.from_instance(self.source), lexicon)
        self.assertEqual(result["status"], "ambiguous")
        self.assertIsNone(result["question"])
        self.assertIn(str(uri("another")), lexicon.resolve(uri("root"), "entity").ambiguous_with)
        graph.add((uri("root"), FOAF.name, Literal("John Example")))
        self.assertEqual(verbalise(Grounding.from_instance(self.source), Lexicon(graph, ontology))["status"], "generated")

    def test_unsupported_guards_and_invalid_contract(self):
        a = Variable("a")
        template = Template(Pattern(((uri("root"), uri("member"), a),),
                                    guards=(Guard(a, "language", "en"),)),
                            (a,), guard_provenance=("fixture",))
        grounding = Grounding("fixture", template.template_id, "snapshot", "a", {})
        result = verbalise(grounding, Lexicon(Graph()), template=template)
        self.assertEqual(result["status"], "unsupported")
        guard = next(item for item in result["frame"]["obligations"] if item["kind"] == "guard")
        self.assertEqual(guard["scope"], "rdf_representation")
        self.assertIn("language=en", result["formal_description"])
        broken = {**self.source, "answer_variable": "x"}
        self.assertEqual(verbalise(Grounding.from_instance(broken), Lexicon(Graph()))["status"], "error")

    def test_insufficient_lexicalisation_and_unanchored_cycle(self):
        grounding = Grounding.from_instance(self.source)
        missing = {**grounding.__dict__, "parameters": {"x": rdf_term(uri("123"))},
                   "answer_query": grounding.answer_query.replace("test:root", "test:123")}
        self.assertEqual(verbalise(Grounding(**missing), Lexicon(Graph()))["status"], "insufficient_lexicalisation")
        cycle = Grounding("cycle", "tpl", "snap", "a", {},
                         "SELECT ?a WHERE { ?a <urn:a> ?b . ?b <urn:b> ?c . ?c <urn:c> ?a }")
        self.assertEqual(verbalise(cycle, Lexicon(Graph()))["status"], "unsupported")

    def test_cli_equals_api(self):
        with TemporaryDirectory() as directory:
            dest = Path(directory)
            graph = dest / "fixture.ttl"
            graph.write_text('<urn:test:root> <http://www.w3.org/2000/01/rdf-schema#label> "Committee" .\n')
            kg = load_kg(graph)
            row = {**self.source, "graph_fingerprint": kg.metadata["graph_sha256"]}
            src = dest / "input.jsonl"
            src.write_text(json.dumps(row))
            out = dest / "output.jsonl"
            subprocess.run([sys.executable, "-m", "enabling_kgrag.cli", "verbalise", "--kg", str(graph),
                            "--instances", str(src), "--output", str(out)], check=True)
            api = verbalise(Grounding.from_instance(row), Lexicon(kg.graph))
            result = json.loads(out.read_bytes())
            self.assertEqual(result, json.loads(json.dumps(api)))
            schema = json.loads(files("enabling_kgrag.verbalisation").joinpath("schema.json").read_text())
            Draft202012Validator.check_schema(schema)
            Draft202012Validator(schema).validate(result)

    def test_frozen_reference_discrimination(self):
        controls = read(HERE / "controles/references.json")
        frames = read(HERE / "frames/references.json")
        def one(name, graph):
            return next(row for row in controls if row["case"] == name and row["graph"] == graph
                        and row["origin"] == "frozen_reference")
        org = [one(case, "org") for case in ("ORG-personne", "ORG-departement", "ORG-role", "C-ORG-branche")]
        self.assertTrue(all(row["status"] == "generated" for row in org))
        self.assertEqual(len(set(row["question"] for row in org)), 4)
        shared, split = [one(case, "org-negatif") for case in ("C-ORG-commun-negatif", "C-ORG-separe-bgp")]
        self.assertNotEqual(shared["question"], split["question"])
        frames_by_id = {row["instance_id"]: row["frame"] for row in frames}
        self.assertEqual(len(frames_by_id[shared["instance_id"]]["existential_variables"]), 1)
        self.assertEqual(len(frames_by_id[split["instance_id"]]["existential_variables"]), 2)
        for case in ("N01", "N02", "N03", "N04", "year-category", "C-N-annee", "C-N-categorie"):
            row = one(case, "nobel-small")
            self.assertIsNotNone(frames_by_id[row["instance_id"]])
        n04 = one("N04", "nobel-small")
        self.assertEqual(n04["status"], "generated")
        self.assertIn(" both ", n04["question"])
        self.assertGreater(n04["question"].count("Chemistry 2014"), 1)
        variants = [one(case, "nobel-small")["instance_id"] for case in
                    ("year-category", "C-N-annee", "C-N-categorie")]
        obligations = [frames_by_id[identity]["obligations"] for identity in variants]
        predicates = [{item["triple"][1]["value"].split("/")[-1] for item in rows if item["kind"] == "relation"}
                      for rows in obligations]
        self.assertEqual(predicates[0] - predicates[1], {"year"})
        self.assertEqual(predicates[0] - predicates[2], {"category"})
        names = [one(case, "nobel-small")["question"] for case in ("C-N-alias-1037", "C-N-alias-247")]
        self.assertNotEqual(*names)
        self.assertGreater(len(read(HERE / "controles/ambiguite.json")["rdf_iris"]["nobel-small"]), 1)

    def test_independent_frame_audit(self):
        records = {}
        for path in sorted({row["source"] for row in read(HERE / "frames/pilot.json")}):
            full = ROOT / path
            if full.suffix == ".jsonl":
                rows = [json.loads(line) for line in full.read_bytes().splitlines()]
            else:
                payload = read(full)
                rows = payload["pool"] if isinstance(payload, dict) else payload
            records[path] = {row["instance_id"]: row for row in rows}
        focus = ROOT / "essai-12-competency-questions/12-C-instantiation/controles/references-12a-09d.json"
        records[str(focus.relative_to(ROOT))] = {row["instance"]["instance_id"]: row["instance"] for row in read(focus)}
        audit = {}
        for arm in ("pilot", "references"):
            expected, matched = 0, 0
            questions = read(HERE / f"questions/{arm}.json")
            for row, output in zip(read(HERE / f"frames/{arm}.json"), questions, strict=True):
                item = records[row["source"]][row["instance_id"]]
                doc = row["frame"]
                self.assertEqual(doc["answer_variable"], item["answer_variable"])
                self.assertEqual(doc["parameters"], item["parameters"])
                root = prepareQuery(item["answer_query"]).algebra
                stack, triples = [root.p.p], []
                while stack:
                    branch = stack.pop()
                    if branch.name == "BGP":
                        triples.extend(branch.triples)
                    elif branch.name == "Join":
                        stack.extend((branch.p1, branch.p2))
                    else:
                        self.assertEqual(branch.name, "ToMultiSet")
                occurrences = Counter(t for triple in triples for t in triple if isinstance(t, Variable))
                expected += 1 + len(item["parameters"]) + len(triples) + sum(v > 1 for v in occurrences.values())
                self.assertCountEqual([o["triple"] for o in doc["obligations"] if "triple" in o],
                                      [list(map(rdf_term, triple)) for triple in triples])
                self.assertEqual({o["variable"]: len(o["occurrences"])
                                  for o in doc["obligations"] if o["kind"] == "coreference"},
                                 {str(t): n for t, n in occurrences.items() if n > 1})
                self.assertEqual(set(doc["existential_variables"]),
                                 set(map(str, occurrences)) - {item["answer_variable"], *item["parameters"]})
                ids = {o["id"] for o in doc["obligations"]}
                if output["status"] == "generated":
                    self.assertEqual(set(output["realisation"]), ids)
                else:
                    self.assertIsNone(output["question"])
                matched += len(ids)
            self.assertEqual(expected, matched)
            audit[arm] = {"expected_obligations": expected, "matched_obligations": matched,
                          "coverage": matched / expected}
        (HERE / "controles/audit-frames.json").write_text(json.dumps(audit, indent=2) + "\n")


if __name__ == "__main__":
    unittest.main()
