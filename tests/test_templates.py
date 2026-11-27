"""Formal identities, portable projections and graph-local evidence."""
from copy import deepcopy
from dataclasses import replace
from importlib.resources import files
from importlib.util import find_spec
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from rdflib import BNode, Graph, Literal, RDF, URIRef, Variable
from rdflib.namespace import XSD

from enabling_kgrag import Catalogue, Pattern, load_kg
from enabling_kgrag.configuration import ValidationBudget
from enabling_kgrag.evidence.reconstruction import FragmentNonPrisEnCharge, reconstruire
from enabling_kgrag.patterns.model import Guard
from enabling_kgrag.templates import (
    Constraint, Template, UnsupportedCompilation, check_witness, compile_template, find_witness,
    parameter_status, reconstruct_template, semantic_obligations, validate_template,
)

P, Q = URIRef("urn:p"), URIRef("urn:q")
A, B, C = map(URIRef, ("urn:a", "urn:b", "urn:c"))
X, Y, Z = map(Variable, "xyz")
ROOT = Path(__file__).resolve().parents[1]


class TemplateTests(unittest.TestCase):
    def setUp(self):
        self.template = Template(Pattern(((X, P, Y), (Y, Q, Z))), (X,), (Z,), (Y,))

    def test_catalogue_and_schema_roundtrip(self):
        catalogue = Catalogue.load(ROOT / "essai-09-pattern-extraction/integration/catalogues/org.json.gz")
        pattern = catalogue.pattern("str-8ff4dea1f109124ae10b8271")
        center = next(s for s, n, _ in pattern.triples if str(n).endswith("#member"))
        person = next(o for _, n, o in pattern.triples if str(n).endswith("#member"))
        parameters = tuple(sorted({o for _, _, o in pattern.triples} - {person}))
        template = Template(pattern, (person,), parameters, (center,))
        doc = json.loads(json.dumps(template.to_document()))
        self.assertEqual(Template.from_document(doc), template)
        self.assertEqual(validate_template(template, pattern)["source_pattern"], "compatible")
        self.assertEqual(validate_template(template, Pattern(((X, P, Y),)))["source_pattern"], "incompatible")

    @unittest.skipUnless(find_spec("jsonschema"), "optional schema validator")
    def test_json_schema_and_tampering(self):
        from jsonschema import Draft202012Validator, ValidationError

        doc = self.template.to_document()
        schema = json.loads(files("enabling_kgrag.templates").joinpath("schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        validator.validate(doc)
        self.assertEqual(Template.from_document(doc), self.template)
        altered = deepcopy(doc)
        altered["template_id"] = "tpl-" + "0" * 24
        validator.validate(altered)
        with self.assertRaisesRegex(ValueError, "Inconsistent"):
            Template.from_document(altered)
        altered = deepcopy(doc)
        altered["effective_constraints"] = [{"variable": "v0", "kind": "filter", "value": "?", "provenance": "synthetic"}]
        with self.assertRaises(ValidationError):
            validator.validate(altered)
        with self.assertRaisesRegex(ValueError, "Unsupported RDF guard"):
            Template.from_document(altered)

    def test_alpha_renaming_and_incident_obligations(self):
        i, j, k = map(Variable, ("alice", "bob", "carol"))
        renamed = Template(Pattern(((j, Q, k), (i, P, j)), root=k), (i,), (k,), (j,),
                           lexical_annotations={"noun": "something else"}, provenance={"author": "fixture"})
        self.assertEqual(self.template.template_id, renamed.template_id)
        self.assertEqual(semantic_obligations(self.template), semantic_obligations(renamed))
        self.assertIn("shared_variable", {row["kind"] for row in semantic_obligations(renamed)})
        self.assertNotEqual(self.template.template_id, replace(self.template, answer_variables=(Z,),
                                                                 parameter_variables=(X,)).template_id)

    def test_automorphisms_and_role_colors(self):
        pattern = Pattern(((X, P, Y), (X, P, Z)))
        first = Template(pattern, (Y,), (X,), (Z,))
        second = Template(pattern, (Z,), (X,), (Y,))
        self.assertEqual(first.template_id, second.template_id)
        self.assertEqual(semantic_obligations(first), semantic_obligations(second))
        guard = Constraint(Guard(Y, "literal"), "synthetic")
        self.assertNotEqual(replace(first, effective_constraints=(guard,)).template_id,
                            replace(second, effective_constraints=(guard,)).template_id)
        self.assertNotEqual(first.template_id, Template(pattern, (X,), (Y,), (Z,)).template_id)

    def test_loops_parallel_and_shared_variables(self):
        loop = Template(Pattern(((X, P, X),)), (X,))
        parallel = Template(Pattern(((X, P, Y), (X, Q, Y))), (X,), (), (Y,))
        split = Template(Pattern(((X, P, Y), (X, Q, Z))), (X,), (), (Y, Z))
        reversed_arc = Template(Pattern(((X, P, Y), (Y, Q, X))), (X,), (), (Y,))
        self.assertEqual(len({t.template_id for t in (loop, parallel, split, reversed_arc)}), 4)
        graph = Graph().add((A, P, A)).add((A, Q, A))
        self.assertEqual(reconstruct_template(graph, loop)["answers"], [(A,)])
        solution = reconstruct_template(graph, split)["solutions"][0][0]
        self.assertEqual({solution[X], solution[Y], solution[Z]}, {A})

    def test_exact_rdf_constants(self):
        constants = (A, B, Literal("01", datatype=XSD.integer, normalize=False), Literal(1),
                     Literal("01", datatype=XSD.string), Literal("bonjour", lang="fr"),
                     Literal("bonjour", lang="en"))
        variants = [Template(Pattern(((X, P, obj),)), (X,)) for obj in constants]
        self.assertEqual(len({t.template_id for t in variants}), len(constants))
        for obj, template in zip(constants, variants):
            self.assertEqual(Template.from_document(template.to_document()).triples[0][2], obj)
        graph = Graph().add((A, P, constants[2])).add((B, P, constants[3]))
        self.assertEqual(reconstruct_template(graph, variants[2])["answers"], [(A,)])
        self.assertEqual(find_witness(load_kg(graph), variants[2], {})["status"], "verified")
        serialized = Literal('line\n"quoted" \\backslash \t café', lang="en")
        candidate = Template(Pattern(((X, P, Y),)), (X,), (Y,))
        graph = Graph().add((A, P, serialized))
        self.assertEqual(reconstruct_template(graph, candidate, {Y: serialized})["answers"], [(A,)])
        graph.add((A, P, constants[2])).add((B, P, constants[3]))
        self.assertEqual(reconstruct_template(graph, candidate, {Y: constants[2]})["answers"], [(A,)])
        # RDFLib may reject a raw backslash-u sequence. Never allow silent drift.
        unsupported = Template(Pattern(((X, P, Literal(chr(92) + "u0041")),)), (X,))
        with self.assertRaises(UnsupportedCompilation):
            compile_template(unsupported)
        self.assertEqual(unsupported.to_document()["compilation_status"], "unsupported_rdf_serialization")

    def test_partition_and_explicit_type_provenance(self):
        for kwargs in (
            {"answer_variables": ()}, {"answer_variables": (Variable("absent"),)},
            {"parameter_variables": (X, Z)}, {"parameter_variables": (Variable("unknown"),)},
            {"existential_variables": ()},
            {"effective_constraints": (Constraint(Guard(Variable("unknown"), "iri"), "fixture"),)},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                replace(self.template, **kwargs)
        typed = replace(self.template.pattern, types=((Y, RDF.type, A),))
        with self.assertRaisesRegex(ValueError, "provenance"):
            replace(self.template, pattern=typed)
        with self.assertRaisesRegex(ValueError, "pattern.types"):
            replace(self.template, pattern=Pattern(self.template.triples + typed.types))
        chosen = replace(self.template, pattern=typed, type_provenance=("guided fixture",))
        self.assertNotEqual(self.template.template_id, chosen.template_id)
        self.assertEqual(chosen.template_id, replace(chosen, type_provenance=("new description",)).template_id)
        self.assertIn("type", {item["kind"] for item in semantic_obligations(chosen)})
        with self.assertRaisesRegex(ValueError, "exactly"):
            compile_template(chosen, {Y: A})
        with self.assertRaisesRegex(ValueError, "explicit"):
            reconstruct_template(Graph(), chosen)

    def test_guards_and_no_solution(self):
        guards = (Constraint(Guard(Z, "language", "EN"), "fixture"),
                  Constraint(Guard(Z, "literal"), "second source"))
        guarded = replace(self.template, effective_constraints=guards)
        self.assertEqual(guarded.template_id, replace(guarded, effective_constraints=guards[::-1]).template_id)
        with self.assertRaisesRegex(UnsupportedCompilation, "FILTER"):
            compile_template(guarded)
        with self.assertRaisesRegex(ValueError, "Unsupported RDF guard"):
            Guard(Y, "filter")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            replace(guarded, effective_constraints=guards + (Constraint(Guard(Z, "language", "en"), "fixture"),))
        text = Literal("hello", lang="en")
        graph = Graph().add((A, P, B)).add((B, Q, text))
        kg = load_kg(graph)
        result = find_witness(kg, guarded, {Z: text})
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["graph_sha256"], kg.metadata["graph_sha256"])
        self.assertEqual(check_witness(kg, guarded, result["binding"], {Z: Literal("other", lang="en")})["status"],
                         "invalid")
        self.assertEqual(find_witness(kg, guarded, {Z: Literal("absent")})["status"], "no_solution")
        small = ValidationBudget(states=1)
        self.assertEqual(find_witness(kg, guarded, {Z: text}, small)["status"], "unknown")
        self.assertEqual(reconstruct_template(graph, self.template, {Z: A})["answers"], [])
        compiled = compile_template(self.template, {Z: text})
        with self.assertRaises(FragmentNonPrisEnCharge):
            reconstruire(graph, compiled.answer_query.replace("SELECT ", "SELECT DISTINCT ", 1))

    def test_bnodes_and_projected_answer_uniqueness(self):
        blank = BNode("fixture")
        graph = Graph().add((A, P, blank)).add((blank, Q, B)).add((A, P, C)).add((C, Q, B))
        result = reconstruct_template(graph, self.template, {Z: B})
        self.assertEqual(result["answers"], [(A,)])
        self.assertEqual(len(result["solutions"]), 2)
        blank_answer = Template(Pattern(((A, P, X),)), (X,))
        projected = reconstruct_template(graph, blank_answer)
        statuses = dict(zip(projected["answers"], projected["answer_binding_status"]))
        self.assertEqual(statuses[(blank,)], ("graph-local-bnode",))
        self.assertEqual(parameter_status(blank), "graph-local-bnode")
        blank_parameter = Template(Pattern(((X, P, Y),)), (X,), (Y,))
        with self.assertRaisesRegex(UnsupportedCompilation, "blank nodes"):
            compile_template(blank_parameter, {Y: blank})
        kg = load_kg(graph)
        local = next(obj for obj in kg.graph.objects(A, P) if isinstance(obj, BNode))
        self.assertEqual(find_witness(kg, blank_parameter, {Y: local})["binding"][X], A)
        self.assertEqual(blank_answer.to_document()["compatibility"]["scope"], "global")

    def test_hash_seed_processes(self):
        lexical_variant = Literal("01", datatype=XSD.integer, normalize=False)
        pattern = Pattern(self.template.triples + ((X, P, lexical_variant), (X, P, Literal(1))))
        document = replace(self.template, pattern=pattern).to_document()
        command = (
            "import json,sys; from enabling_kgrag.templates import Template, semantic_obligations; "
            "t=Template.from_document(json.load(sys.stdin)); "
            "print(json.dumps([t.template_id, semantic_obligations(t)],sort_keys=True))"
        )
        results = [subprocess.check_output([sys.executable, "-c", command], text=True,
                                          input=json.dumps(document), env=dict(os.environ, PYTHONHASHSEED=seed))
                   for seed in ("1", "417", "823")]
        self.assertEqual(len(set(results)), 1)


if __name__ == "__main__":
    unittest.main()
