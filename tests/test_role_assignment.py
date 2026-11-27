"""Tests for evidence-aware but reference-independent role assignment."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from rdflib import RDF, URIRef, Variable

from enabling_kgrag import Catalogue, Guard, Pattern
from enabling_kgrag.cli import main
from enabling_kgrag.templates.catalogue import TemplateCatalogue, generate_template_catalogue
from enabling_kgrag.templates.role_assignment import RoleConfig, enumerate_orientations, orientation_counts

ROOT = Path(__file__).resolve().parents[1]
P, Q = map(URIRef, ("urn:p", "urn:q"))
X, Y, Z, W = map(Variable, ("x", "y", "z", "w"))
FULL = RoleConfig(max_assignments=2048, max_per_pattern=1024, max_parameters=7)
CATALOGUE = ROOT / "essai-09-pattern-extraction/integration/catalogues/org.json.gz"
ORG = "str-8ff4dea1f109124ae10b8271"


class RoleAssignmentTests(unittest.TestCase):
    def test_formula_and_global(self):
        variables = tuple(Variable(f"v{i}") for i in range(8))
        for n in range(1, 9):
            rows = tuple((variables[i], P, variables[max(0, i - 1)]) for i in range(n))
            result = enumerate_orientations(Pattern(rows), FULL, raw=True)
            theoretical = n * 2 ** (n - 1)
            self.assertEqual(result["statistics"]["theoretical"], theoretical)
            self.assertEqual(len(result["raw"]), theoretical)
            self.assertEqual(sum(not row["parameters"] for row in result["raw"]), n)
        no_global = replace(FULL, include_global=False, max_parameters=0)
        empty = enumerate_orientations(Pattern(((X, P, Y),)), no_global)
        self.assertEqual(empty["statistics"]["examined"], 0)
        self.assertEqual(orientation_counts(0, FULL), (0, 0))

    def test_automorphism_and_asymmetry(self):
        symmetric = Pattern(((X, P, Y), (X, P, Z)))
        asymmetric = Pattern(((X, P, Y), (X, Q, Z)))
        reduced = enumerate_orientations(symmetric, FULL)
        other = enumerate_orientations(asymmetric, FULL)
        self.assertEqual(reduced["statistics"]["examined"], 12)
        self.assertGreater(reduced["statistics"]["duplicates"], 0)
        self.assertEqual(other["statistics"]["duplicates"], 0)
        renamed = Pattern(((Z, Q, Y), (Z, P, X)))
        self.assertEqual({a.identifier for a in other["selected"]},
                         {a.identifier for a in enumerate_orientations(renamed, FULL)["selected"]})

    def test_loop_parallel_and_central_answer(self):
        loop = Pattern(((X, P, X),))
        self.assertEqual(enumerate_orientations(loop, FULL)["statistics"]["selected"], 1)
        multi = Pattern(((X, P, Y), (X, Q, Y), (Y, P, Z), (Z, Q, W)))
        result = enumerate_orientations(multi, FULL)
        for orientation in result["selected"]:
            self.assertEqual(orientation.template.triples, multi.triples)
        self.assertTrue(any(c.template.answer_variables == (Y,) for c in result["selected"]))
        self.assertTrue(any(len(c.template.parameter_variables) == 3 for c in result["selected"]))

    def test_profiles_and_anchoring(self):
        motif = Pattern(((X, P, Y), (Y, Q, Z)))
        iri = {"kind": "iri", "value": "urn:term"}
        blank = {"kind": "bnode", "value": "local"}
        literal = {"kind": "literal", "value": "4", "datatype": "http://www.w3.org/2001/XMLSchema#int"}
        text = {"kind": "literal", "value": "texte", "language": "fr"}
        rows = ({"binding": {"x": iri, "y": blank, "z": literal}},
                {"binding": {"x": iri, "y": iri, "z": text}})
        observed = {"x": {"term": iri, "labels": [], "observed_types": ["urn:t1", "urn:t2"]}}
        config = replace(FULL, policy="anchored")
        result = enumerate_orientations(motif, config, evidence=rows, observed=observed,
                                        support_status="exact", raw=True)
        p = result["profiles"]
        self.assertEqual(p["y"]["observed_kinds"], ["bnode", "iri"])
        self.assertEqual(p["y"]["portability"], "portable_and_local_observed")
        self.assertEqual(p["x"]["observed_types"], ["urn:t1", "urn:t2"])
        self.assertEqual(p["x"]["explicit_types"], [])
        self.assertEqual(p["x"]["observations"]["coverage"], "witness_sample")
        self.assertEqual(p["z"]["languages"], ["fr"])
        self.assertEqual(p["z"]["datatypes"], [literal["datatype"]])
        self.assertIsNone(p["y"]["lexical_observed"])
        self.assertFalse(p["x"]["lexical_observed"])
        self.assertTrue(all(Z in entry.template.parameter_variables for entry in result["selected"]))
        limited = enumerate_orientations(motif, config, evidence=rows[:1], raw=True)
        self.assertEqual(limited["profiles"]["y"]["portability"], "graph_local_observed")
        self.assertTrue(any(row["decision"] == "no_sampled_anchor" for row in result["raw"]))

    def test_rank_decomposition_and_unknown(self):
        motif = Pattern(((X, P, Y),))
        data = enumerate_orientations(motif, replace(FULL, policy="ranked", weights={"terminal_answer": 7}))
        self.assertEqual(len(data["selected"]), 4)
        ranking = data["selected"][0].ranking
        self.assertIn("portable_answer", ranking["missing"])
        self.assertIsNone(ranking["components"]["portable_answer"]["value"])
        self.assertEqual(ranking["components"]["terminal_answer"]["weight"], 7)
        self.assertTrue(all(c.portability["joint_portable_kinds_observed"] is None for c in data["selected"]))

    def test_explicit_types_and_incompatible_guards(self):
        motif = Pattern(((X, P, Y),), ((X, RDF.type, URIRef("urn:class")),))
        self.assertEqual(enumerate_orientations(motif, FULL)["statistics"]["invalid"], 4)
        valid = enumerate_orientations(motif, FULL, type_provenance=("controlled selection",))
        self.assertTrue(all(c.template.pattern.types == motif.types for c in valid["selected"]))
        guarded = replace(motif, guards=(Guard(Y, "literal"),))
        result = enumerate_orientations(guarded, FULL, type_provenance=("source",), guard_provenance=("source",))
        self.assertEqual(result["statistics"]["compatible"], 0)
        self.assertEqual({c.compilation for c in result["candidates"]}, {"internal_only_guards"})

    def test_budgets_and_catalogue_roundtrip(self):
        catalogue = Catalogue.load(CATALOGUE)
        config = RoleConfig(max_patterns=1, max_assignments=3, max_per_pattern=2, max_templates=1)
        result = generate_template_catalogue(catalogue, config=config, raw=True)
        stats, cuts = (result.document[k] for k in ("statistics", "truncation"))
        self.assertEqual((stats["patterns_processed"], stats["examined"], stats["selected"]), (1, 3, 1))
        self.assertTrue(cuts["assignment_limit"] and cuts["motif_limit"])
        self.assertGreater(cuts["unexamined_eligible"], 0)
        self.assertEqual(cuts["catalogue_limit"], 1)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "catalogue.json.gz"
            result.export(path)
            reloaded = TemplateCatalogue.load(path)
            identifier = result.document["templates"][0]["template"]["template_id"]
            self.assertEqual(reloaded.inspect(identifier), result.inspect(identifier))

    def test_duplicate_paths_keep_provenance(self):
        catalogue = Catalogue.load(CATALOGUE)
        record = catalogue.inspect(ORG)
        alternate = {**record, "provenance": [{"method": "fixture", "origin": "alternate route"}]}
        motif_selection = Catalogue({**catalogue.document, "patterns": [record, alternate]})
        result = generate_template_catalogue(motif_selection, config=FULL).document
        self.assertEqual(result["statistics"]["patterns_processed"], 2)
        self.assertEqual(result["statistics"]["canonical"], 32)
        self.assertEqual(result["statistics"]["canonical_duplicates"], 32)
        self.assertTrue(all(len(entry["routes"]) == 2 for entry in result["templates"]))
        self.assertIn(alternate["provenance"], [source["provenance"] for source in result["sources"].values()])

    def test_cli_on_demand(self):
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / "out.json"
            self.assertEqual(main(["templates", "--catalogue", str(CATALOGUE), "--pattern", ORG,
                                   "--output", str(destination), "--raw"]), 0)
            doc = TemplateCatalogue.load(destination).document
            self.assertEqual(doc["statistics"]["patterns_requested"], 1)
            self.assertEqual(doc["statistics"]["examined"], 32)
            self.assertEqual(len(next(iter(doc["sources"].values()))["raw"]), 32)


if __name__ == "__main__":
    unittest.main()
