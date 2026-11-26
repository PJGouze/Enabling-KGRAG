import copy
from dataclasses import replace
from importlib.resources import files
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from rdflib import BNode, Graph, Literal, Namespace, RDF, Variable

from enabling_kgrag import Catalogue, Guard, Pattern, ValidationBudget, graph_view, load_kg
from enabling_kgrag.sampling import (
    SamplingConfig, allocate_quotas, build_plan, load_plan, make_selection, records, sample_instantiations,
    save_plan, structural_features, validate_plan, validate_selection,
)

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "essai-09-pattern-extraction/integration/catalogues"
EX = Namespace("urn:test:")
X, Y, Z = map(Variable, "xyz")


class Sampling(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = Catalogue.load(ARCHIVE / "org.json.gz")
        cls.ids = sorted(records(cls.catalogue))
        cls.selection = make_selection(cls.catalogue, cls.ids)

    def test_hamilton_and_zero(self):
        self.assertEqual(allocate_quotas({"b": 1, "a": 1, "c": 0}, 1), {"a": 1, "b": 0, "c": 0})
        self.assertEqual(allocate_quotas({"a": 0}, 0), {"a": 0})
        self.assertEqual(allocate_quotas({"a": 10**90, "b": 1}, 7), {"a": 7, "b": 0})
        for weights, target in (({}, 1), ({"a": 0}, 1), ({"a": -1}, 0), ({"a": float("inf")}, 0), ({}, -1)):
            with self.subTest(weights=weights, target=target), self.assertRaises(ValueError):
                allocate_quotas(weights, target)

    def test_family_and_proportional(self):
        for strategy in ("uniform", "catalogue-proportional", "family-balanced"):
            plan = build_plan(self.catalogue, self.selection, SamplingConfig(target=11, strategy=strategy))
            self.assertEqual(sum(plan["quotas"].values()), 11)
            families = plan["distributions"]["family"]
            if strategy == "family-balanced":
                self.assertEqual(sorted(row["allocated"] for row in families.values()), [2, 2, 2, 2, 3])
            else:
                self.assertEqual(families["tree"]["target_share"], "97/185")
            self.assertIsNone(plan["feasibility"]["known_capacity"])
            self.assertEqual(plan["feasibility"]["generated"], 0)

    def test_custom_relative_weights_and_absent_families(self):
        first, second = [i for i in self.ids if records(self.catalogue)[i]["topology"]["family"] == "tree"][:2]
        selection = make_selection(self.catalogue, [first, second])
        config = SamplingConfig(target=7, strategy="custom", pattern_weights={first: 3, second: 0})
        self.assertEqual(build_plan(self.catalogue, selection, config)["quotas"], {first: 7, second: 0})
        for weights in ({"tree": 0}, {"tree": -1}, {"absent": 2}):
            with self.assertRaises(ValueError):
                build_plan(self.catalogue, selection, replace(config, family_weights=weights))

    def test_unknown_partial_and_exact_support(self):
        first, second = self.ids[:2]
        selection = make_selection(self.catalogue, [first, second])
        measure = "distinct_bindings"
        config = SamplingConfig(target=17, strategy="support", support_measure=measure)
        obs = {first: {"measure": measure, "status": "exact", "count": 8},
               second: {"measure": measure, "status": "partial", "count": None}}
        for values in ({}, obs):
            with self.assertRaisesRegex(ValueError, "unavailable"):
                build_plan(self.catalogue, selection, config, values)
        plan = build_plan(self.catalogue, selection, replace(config, unavailable="exclude"), obs)
        self.assertEqual(plan["quotas"], {first: 17, second: 0})
        self.assertEqual(plan["support_excluded"], [second])
        with self.assertRaises(ValueError):
            build_plan(self.catalogue, selection, replace(config, support_measure="distinct_proofs"), obs)

    def test_empty_and_fingerprints(self):
        selection = make_selection(self.catalogue, [])
        self.assertEqual(build_plan(self.catalogue, selection, SamplingConfig(target=0))["quotas"], {})
        with self.assertRaises(ValueError):
            build_plan(self.catalogue, selection, SamplingConfig(target=1))
        for invalid in (selection | {"catalogue_sha256": "0" * 64},
                        selection | {"graph_sha256": "0" * 64}, selection | {"pattern_ids": ["missing"]}):
            with self.assertRaises(ValueError):
                validate_selection(self.catalogue, invalid)
        self.assertEqual(make_selection(self.catalogue, [self.ids[0]] * 2)["pattern_ids"], self.ids[:1])

    def test_roundtrip_and_tampering(self):
        config = SamplingConfig(target=317, stratum="classes")
        plan = build_plan(self.catalogue, self.selection, config)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "plan.json"
            save_plan(self.catalogue, plan, path)
            self.assertEqual(load_plan(self.catalogue, path), plan)
        altered = copy.deepcopy(plan)
        altered["quotas"][self.ids[0]] += 1
        with self.assertRaises(ValueError):
            validate_plan(self.catalogue, altered)

    def test_schema(self):
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            self.skipTest("optional schema validator unavailable")
        schema = json.loads(files("enabling_kgrag.sampling").joinpath("schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(build_plan(self.catalogue, self.selection))

    def test_distinct_bindings_can_share_a_proof(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.ttl"
            path.write_text("<urn:test:a> <urn:test:p> <urn:test:b> .\n"
                            "<urn:test:b> <urn:test:p> <urn:test:a> .\n")
            kg = load_kg(path)
        pattern = Pattern(((X, EX.p, Y), (Y, EX.p, X)))
        catalogue = Catalogue({"kg": kg.metadata, "patterns": [{
            "identifiers": {"structural_pattern_id": "str-ab", "semantic_pattern_id": "sem-ab"},
            "possible_roots": [], "graph": graph_view(pattern)}]})
        sample = sample_instantiations(kg, catalogue, "str-ab")
        self.assertEqual(sample["population_examined"], 2)
        self.assertEqual(sample["proofs_examined"], 1)
        self.assertNotEqual(sample["samples"][0]["binding_id"], sample["samples"][1]["binding_id"])
        self.assertEqual(sample["samples"][0]["proof_id"], sample["samples"][1]["proof_id"])

    def test_relations_loops_and_shared_variables(self):
        graph = Graph()
        blank = BNode()
        graph.add((EX.one, EX.p, blank))
        graph.add((EX.one, EX.q, blank))
        graph.add((blank, EX.loop, blank))
        graph.add((blank, EX.label, Literal("texte", lang="fr")))
        graph.add((EX.one, RDF.type, EX.Type))
        graph.add((EX.two, EX.p, blank))
        graph.add((EX.two, EX.q, blank))
        graph.add((EX.two, RDF.type, EX.Type))
        pattern = Pattern(((X, EX.p, Y), (X, EX.q, Y), (Y, EX.loop, Y), (Y, EX.label, Z)),
                          ((X, RDF.type, EX.Type),), (Guard(Z, "language", "fr"),))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.ttl"
            graph.serialize(path, format="turtle")
            kg = load_kg(path)
        source = {"identifiers": {"structural_pattern_id": "str-ab", "semantic_pattern_id": "sem-ab",
                                  "topology_id": "top-ab"},
                  "possible_roots": [], "graph": graph_view(pattern), "topology": {"family": "tree"},
                  "observed_profiles": {}, "effective_constraints": {}}
        catalogue = Catalogue({"kg": kg.metadata, "patterns": [source]})
        facts = structural_features(source)
        self.assertTrue(all(facts[k] for k in ("loops", "parallel", "directed_cycle", "undirected_cycle")))
        full = sample_instantiations(kg, catalogue, "str-ab")
        self.assertTrue(full["exhaustive"])
        self.assertEqual(full["population_examined"], 2)
        for row in full["samples"]:
            self.assertEqual(len(row["binding"]), 3)
            self.assertEqual(row["binding"]["y"]["kind"], "bnode")
            self.assertEqual(row["binding"]["z"]["language"], "fr")
            self.assertEqual(len(row["proof"]), 5)
        config = SamplingConfig(sampling_budget=ValidationBudget(bindings=1, states=100))
        self.assertFalse(sample_instantiations(kg, catalogue, "str-ab", config)["exhaustive"])


if __name__ == "__main__":
    unittest.main()
