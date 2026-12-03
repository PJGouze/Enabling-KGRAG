"""Verification fixtures for context selection, exchange and group constraints."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rdflib import BNode, Graph, Literal, Namespace, Variable, XSD

from enabling_kgrag import load_kg
from enabling_kgrag.dataset import ContextConfig, FORMATS, TOPOLOGIES, build_records, evaluation_inputs, loads, dumps, partition
from enabling_kgrag.dataset.contexts import Exploration, STRATEGIES, decode_rows
from enabling_kgrag.patterns.model import Pattern
from enabling_kgrag.templates import Template
from enabling_kgrag.templates.reference import instantiate_reference
from enabling_kgrag.verbalisation.backends import ControlledBackend
from enabling_kgrag.verbalisation.lexicon import Lexicon
from enabling_kgrag.verbalisation.pipeline import PipelineConfig, run_instance

EX = Namespace("urn:14e:")


def fixture(path=None):
    target, value, entity, source = map(Variable, ("target", "value", "entity", "source"))
    graph = Graph()
    graph.add((EX.assignment, EX.hasSource, EX.example))
    graph.add((EX.assignment, EX.hasValue, Literal("01", datatype=XSD.integer, normalize=False)))
    graph.add((EX.assignment, EX.hasEntity, BNode("example")))
    graph.add((EX.other, EX.hasSource, EX.missing))
    graph.add((EX.other, EX.hasComment, Literal("bonjour", lang="fr")))
    graph.add((EX.other, EX.hasValue, Literal("01", datatype=XSD.integer, normalize=False)))
    if path:
        graph.serialize(destination=path, format="nt", encoding="utf-8")
    kg = load_kg(path or graph)
    template = Template(Pattern(((target, EX.hasSource, source), (target, EX.hasValue, value),
                                 (target, EX.hasEntity, entity))), (value, entity), (source,), (target,))
    lexicon = Lexicon(kg.graph)
    items = []
    for parameter in (EX.example, EX.missing):
        reference = instantiate_reference(kg, template, {source: parameter})
        report = run_instance(template, reference, lexicon, ControlledBackend(), PipelineConfig(seed=14))
        items.append((template, reference, report))
    return kg, items


class DatasetTests(unittest.TestCase):
    def test_strategies_nested_and_negative(self):
        kg, items = fixture()
        frozen = deepcopy(items[0][1])
        for name in STRATEGIES:
            config = ContextConfig(sizes=(3, 6), weights={name: 1}, depth=2)
            result, _ = build_records(kg, items, config)
            self.assertEqual(len(result), 8)
            self.assertEqual(result, build_records(kg, items, config)[0])
            for start in range(0, len(result), 2):
                first, second = result[start:start + 2]
                self.assertLessEqual(decode_rows(first["Ga"]), decode_rows(first["Gq"]))
                self.assertLessEqual(decode_rows(first["Gq"]), decode_rows(second["Gq"]))
                self.assertLessEqual(decode_rows(second["Gq"]), set(kg.graph))
                self.assertTrue(first["Gq"])
                self.assertEqual(first["Ea"], second["Ea"])
                self.assertTrue(all(x["strategy"] in (name, "negative_anchor")
                                    for x in second["metadata"]["context"]["provenance"]))
        self.assertEqual(frozen, items[0][1])

    def test_roundtrip_graph_scope_optional_and_blind(self):
        kg, items = fixture()
        rows, _ = build_records(kg, items)
        rows[-1]["Gq"] = []
        rows[1]["snapshot"] = "0" * 64
        columns = rows[0]["Ea"][0]
        self.assertEqual(next(t["value"] for t in columns if t["kind"] == "literal"), "01")
        self.assertIn("bnode", {t["kind"] for t in columns})
        self.assertNotIn("Gq", rows[0])
        for format in FORMATS:
            self.assertEqual(loads(dumps(rows, format), format), rows)
            blind = evaluation_inputs(rows)
            self.assertEqual(loads(dumps(blind, format, evaluation=True), format, evaluation=True), blind)
            self.assertTrue(all(set(r) <= {"id", "q", "Eq", "Gq", "snapshot", "schema_version"} for r in blind))
            with self.assertRaises((ValueError, KeyError)):
                loads(dumps(rows, format), format, evaluation=True)
        progressive, _ = build_records(kg, items, ContextConfig(sizes=(6,)))
        payload = dumps(progressive, "nt")
        self.assertIn(b"bonjour", payload)
        self.assertIn(b':language> "fr"', payload)
        self.assertEqual(loads(payload, "nt"), progressive)

    def test_reference_mutation_and_exclusions(self):
        kg, items = fixture()
        template, reference, report = items[0]
        damaged = deepcopy(reference)
        damaged["answers"][0][0]["value"] = "02"
        with self.assertRaises(ValueError):
            Exploration(kg).build(template, damaged)
        unverified = deepcopy(reference)
        unverified["reference_complete"] = False
        rows, archive = build_records(kg, [(template, unverified, report)])
        self.assertEqual(rows, [])
        self.assertEqual(len(archive["incomplete"]), 1)

    def test_all_split_policies_and_crossing_constraints(self):
        kg, items = fixture()
        rows, _ = build_records(kg, items)
        for index, row in enumerate(rows):
            group = index // 2
            row["metadata"].update(template_id=f"template-{group}", semantic_pattern_id=f"pattern-{group}",
                                   directed_topology_id=f"directed-{group}", undirected_topology_id=f"undirected-{group}",
                                   family_id=f"family-{group}")
        for strategy in "ABCDE":
            for topology in (TOPOLOGIES if strategy == "E" else TOPOLOGIES[:1]):
                report = partition(rows, {"train": 2, "test": 2}, strategy=strategy, topology=topology)
                self.assertEqual(report["status"], "exact")
                self.assertFalse(report["audit"]["pairs"][0]["forbidden"])
                self.assertEqual(report["distributions"]["test"]["instances"], 1)
        self.assertEqual(partition(rows, {"train": 3, "test": 1}, strategy="B")["status"], "infeasible")
        self.assertEqual(partition(rows, {"train": 3, "test": 1}, strategy="A",
                                   linguistic_robustness=True)["status"], "exact")
        rows[1]["metadata"]["template_id"] = "template-1"
        crossed = partition(rows, {"train": 2, "test": 2}, strategy="B", additional=["template"])
        self.assertEqual(crossed["component_sizes"], [4])
        self.assertEqual(crossed["status"], "infeasible")
        for row in rows[2:]:
            row["metadata"]["related_parents"] = [rows[0]["metadata"]["instance_id"]]
        self.assertEqual(partition(rows, {"train": 2, "test": 2})["component_sizes"], [4])

    def test_cli_and_api_share_bundle(self):
        from enabling_kgrag.dataset import compose

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            kg, items = fixture(root / "source.nt")
            job = [{"template": t.to_document(), "reference": r, "report": q} for t, r, q in items]
            config = {"contexts": {"sizes": [6]}, "formats": ["jsonl", "nt"],
                      "split": {"sizes": {"train": 2, "test": 2}}}
            (root / "job.json").write_text(json.dumps(job))
            (root / "config.json").write_text(json.dumps(config))
            cmd = [sys.executable, "-m", "enabling_kgrag.cli"]
            subprocess.run([*cmd, "dataset-build", "--kg", str(root / "source.nt"), "--job", str(root / "job.json"),
                            "--config", str(root / "config.json"), "--output", str(root / "bundle")],
                           check=True, capture_output=True)
            files, report = compose(kg, job, config)
            self.assertEqual(report["status"], "exact")
            for name, blob in files.items():
                self.assertEqual((root / "bundle" / name).read_bytes(), blob)
            check = subprocess.run([*cmd, "dataset-validate", str(root / "bundle/evaluation.nt"),
                                    "--format", "nt", "--evaluation"], check=True, capture_output=True)
            self.assertEqual(json.loads(check.stdout)["records"], 4)


if __name__ == "__main__":
    unittest.main()
