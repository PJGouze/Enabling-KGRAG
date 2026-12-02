from dataclasses import replace
from importlib.resources import files
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urljoin

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from rdflib import BNode, Graph, Literal, Namespace, RDF, Variable, XSD
from streamlit.testing.v1 import AppTest

from enabling_kgrag import load_kg, Catalogue
from enabling_kgrag.evaluation import evaluate
from enabling_kgrag.patterns.model import Pattern
from enabling_kgrag.templates import Template
from enabling_kgrag.templates.catalogue import TemplateCatalogue, generate_template_catalogue
from enabling_kgrag.templates.instance_model import answer_terms, instance_id, load_instance, save_instance
from enabling_kgrag.templates.instantiation import instantiate_catalogue, instantiate_parameter
from enabling_kgrag.templates.role_assignment import RoleConfig, enumerate_orientations, orientation_counts
from enabling_kgrag.verbalisation import Grounding, Lexicon, verbalise
from experiment import GRAPHS, load_template, variant

EX = Namespace("urn:14a:")
p, r, m = map(Variable, ("person", "role", "membership"))
PATTERN = Pattern(((m, EX.person, p), (m, EX.role, r)), ((m, RDF.type, EX.Membership),))
ORG_CAT = "essai-09-pattern-extraction/integration/catalogues/org.json.gz"
ORG = GRAPHS["org"]

def schema(name):
    return Draft202012Validator(json.loads(files("enabling_kgrag.templates").joinpath(name).read_text()))

class Alignment(unittest.TestCase):
    def setUp(self):
        graph = Graph()
        self.lit = Literal("01", datatype=XSD.integer, normalize=False)
        self.lang = Literal("chef", lang="fr")
        for who, role, typed in [(EX.alice, self.lit, True), (EX.alice, self.lit, True),
                                 (EX.bob, self.lang, True), (EX.alice, self.lang, False)]:
            edge = BNode()
            graph.add((edge, EX.person, who))
            graph.add((edge, EX.role, role))
            if typed:
                graph.add((edge, RDF.type, EX.Membership))
        self.kg = load_kg(graph)

    def test_topology_direction_loops_multiplicity_and_types(self):
        outbound = Pattern(PATTERN.triples)
        inbound = Pattern(tuple((o, pred, s) for s, pred, o in PATTERN.triples))
        a, b = outbound.topology_ids(), inbound.topology_ids()
        self.assertEqual(a["undirected_topology_id"], b["undirected_topology_id"])
        self.assertNotEqual(a["directed_topology_id"], b["directed_topology_id"])
        self.assertEqual(a, PATTERN.topology_ids())
        self.assertNotEqual(outbound.ids()["semantic_pattern_id"], PATTERN.ids()["semantic_pattern_id"])
        loop = Pattern(((m, EX.person, m),))
        edge = Pattern(((m, EX.person, p),))
        parallel = Pattern((*edge.triples, (m, EX.role, p)))
        antiparallel = Pattern((*edge.triples, (p, EX.role, m)))
        for key in ("directed_topology_id", "undirected_topology_id"):
            self.assertNotEqual(loop.topology_ids()[key], edge.topology_ids()[key])
            self.assertNotEqual(parallel.topology_ids()[key], edge.topology_ids()[key])
        self.assertEqual(parallel.topology_ids()["undirected_topology_id"],
                         antiparallel.topology_ids()["undirected_topology_id"])
        self.assertNotEqual(parallel.topology_ids()["directed_topology_id"],
                            antiparallel.topology_ids()["directed_topology_id"])

    def test_alpha_and_order_invariance(self):
        x, y, z = map(Variable, ("other", "x", "z"))
        rename = {m: x, p: y, r: z}
        triples = [tuple(rename.get(t, t) for t in row) for row in reversed(PATTERN.triples)]
        typed = Pattern(tuple(triples), ((x, RDF.type, EX.Membership),))
        first = Template(PATTERN, (r, p), (), (m,), type_provenance=("fixture",))
        renamed = Template(typed, (z, y), (), (x,), type_provenance=("fixture",))
        self.assertEqual(first.template_id, renamed.template_id)
        self.assertEqual(first.pattern.topology_ids(), renamed.pattern.topology_ids())
        self.assertEqual(tuple(rename[v] for v in first.answer_variables), renamed.answer_variables)
        self.assertEqual(instantiate_parameter(self.kg, first, {})["instance_id"],
                         instantiate_parameter(self.kg, renamed, {})["instance_id"])

    def test_correlated_tuples_multiple_witnesses_and_distinct(self):
        template = Template(PATTERN, (p, r), (), (m,), type_provenance=("fixture",))
        row = instantiate_parameter(self.kg, template, {})
        answers = {tuple(dict(zip(template.answer_variables, answer))[v] for v in (p, r))
                   for answer in map(answer_terms, row["answers"])}
        self.assertEqual(answers, {(EX.alice, self.lit), (EX.bob, self.lang)})
        self.assertEqual(row["validation_status"], "verified")
        self.assertEqual(row["answer_cardinality"], 2)
        self.assertEqual(row["answer_rows_before_deduplication"], 3)
        self.assertEqual(row["distinct_evidence_count"], 3)
        self.assertEqual(sorted(g["distinct_proof_count"] for g in row["evidence_by_answer"]), [1, 2])
        self.assertTrue(row["answer_query"].startswith("SELECT DISTINCT"))
        self.assertEqual(set(map(answer_terms, row["answers"])),
                         {tuple(item) for item in self.kg.graph.query(row["answer_query"])})
        report = evaluate(self.kg, [row])
        metric = report["adaptations"]["answer_tuple_profile_v1"][row["instance_id"]]
        self.assertEqual(metric, {"arity": 2, "status": "exact", "tuples": 2})
        self.assertEqual(report["metrics"]["M18"]["value"]["witness_outcomes"], {"pass": 3})
        self.assertEqual(verbalise(Grounding.from_instance(row), Lexicon(self.kg.graph))["status"], "unsupported")

    def test_three_columns_keep_snapshot_blank_nodes(self):
        template = Template(PATTERN, (m, p, r), type_provenance=("fixture",))
        row = instantiate_parameter(self.kg, template, {})
        self.assertEqual(row["validation_status"], "verified")
        self.assertEqual(row["portability_status"]["profile"], "ineligible")
        self.assertTrue(all(isinstance(answer[template.answer_variables.index(m)], BNode)
                            for answer in map(answer_terms, row["answers"])))

    def test_raw_counts_and_symmetry(self):
        config = RoleConfig(multivariable=True, max_parameters=7, max_assignments=1000, max_per_pattern=1000)
        self.assertEqual([orientation_counts(n, config) for n in range(2, 7)],
                         [(n, n) for n in (5, 19, 65, 211, 665)])
        symmetric = Pattern(((m, EX.arc, p), (m, EX.arc, r)))
        full = enumerate_orientations(symmetric, config, raw=True)
        self.assertEqual(len(full["raw"]), 19)
        self.assertLess(len(full["candidates"]), 19)
        self.assertTrue(any(c.template.multivariable for c in full["candidates"]))
        self.assertTrue(any(c.template.parameter_variables for c in full["candidates"]))
        limited = enumerate_orientations(symmetric, replace(config, max_assignments=2))
        self.assertEqual(limited["statistics"]["unexamined"], 17)

        # An automorphism swapping output columns must not collapse two input rows.
        x, y = map(Variable, ("x", "y"))
        paired = Template(Pattern(((x, EX.arc, p), (y, EX.arc, r))), (p, r), (x, y))
        fingerprint = self.kg.metadata["graph_sha256"]
        self.assertNotEqual(instance_id(paired, {x: EX.alice, y: EX.bob}, fingerprint),
                            instance_id(paired, {x: EX.bob, y: EX.alice}, fingerprint))

    def test_old_and_new_schemas(self):
        legacy = load_template("ORG-personne")
        schema("schema.json").validate(legacy.to_document())
        cfg = RoleConfig(multivariable=True, max_assignments=100, max_per_pattern=100)
        template = Template(PATTERN, (p, r), (), (m,), type_provenance=("fixture",))
        self.assertEqual(Template.from_document(template.to_document()), template)
        schema("schema.json").validate(template.to_document())
        for data in (instantiate_parameter(self.kg, template, {}),
                     instantiate_parameter(self.kg, Template(PATTERN, (p,), (), (m, r),
                                                            type_provenance=("fixture",)), {})):
            schema("instance.schema.json").validate(data)
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "instance.json"
                save_instance(data, path)
                self.assertEqual(load_instance(path), data)
                if data["schema_version"] == "0.2.0":
                    data["answers"][0].pop()
                    save_instance(data, path)
                    with self.assertRaisesRegex(ValueError, "arity"):
                        load_instance(path)

    def test_cli_parity_typed_variants_and_seed_stability(self):
        catalogue = Catalogue.load(ORG_CAT)
        record = catalogue.document["patterns"][0]
        identifier = record["identifiers"]["semantic_pattern_id"]
        kg = load_kg(ORG)
        cfg = RoleConfig(multivariable=True, max_patterns=2, max_assignments=256, max_per_pattern=128)
        expected = generate_template_catalogue(catalogue, [identifier], cfg, typing_kg=kg)
        template_schema = schema("schema.json").schema
        catalogue_schema = schema("catalogue.schema.json").schema
        template_uri = urljoin(catalogue_schema["$id"], "schema.json")
        registry = Registry().with_resource(template_uri, Resource.from_contents(template_schema))
        validator = Draft202012Validator(catalogue_schema, registry=registry)
        validator.validate(expected.document)
        validator.validate(generate_template_catalogue(catalogue, [identifier]).document)
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            config = directory / "config.json"
            from dataclasses import asdict
            config.write_text(json.dumps(asdict(cfg)))
            payloads = []
            for seed in ("0", "191"):
                output = directory / f"{seed}.json"
                subprocess.run([sys.executable, "-m", "enabling_kgrag.cli", "templates",
                                "--catalogue", ORG_CAT, "--pattern", identifier,
                                "--config", str(config), "--multivariable", "--witness-types-kg", ORG,
                                "--output", str(output)], check=True,
                               env={**os.environ, "PYTHONHASHSEED": seed}, capture_output=True)
                payloads.append(output.read_bytes())
                catalogue_result = TemplateCatalogue.load(output)
                self.assertEqual(catalogue_result, expected)
            self.assertEqual(*payloads)
            self.assertGreater(len(expected.document["sources"]), 1)
            ids = [row["identifiers"] for row in expected.document["sources"].values()]
            self.assertEqual(ids[0]["directed_topology_id"], ids[1]["directed_topology_id"])
            self.assertNotEqual(ids[0]["semantic_pattern_id"], ids[1]["semantic_pattern_id"])
            instance_path, capacity_path = directory / "instances.jsonl", directory / "capacities.jsonl"
            chosen = next(entry["template"] for entry in expected.document["templates"]
                          if len(entry["template"]["answer_variables"]) > 1)
            subprocess.run([sys.executable, "-m", "enabling_kgrag.templates.instantiate_cli",
                            "--kg", ORG, "--templates", str(output), "--template", chosen["template_id"],
                            "--output", str(instance_path), "--capacities", str(capacity_path)],
                           check=True, capture_output=True)
            instances = list(map(json.loads, instance_path.read_text().splitlines()))
            self.assertTrue(instances)
            self.assertTrue(all(row["schema_version"] == "0.2.0" for row in instances))
            api_rows = next(instantiate_catalogue(kg, expected, [chosen["template_id"]]))["instances"]
            self.assertEqual(instances, api_rows)

    def test_gui_orientation_controls(self):
        app = AppTest.from_string(f"""
from enabling_kgrag import Catalogue, load_kg
from enabling_kgrag.explorer import app
catalogue = Catalogue.load({ORG_CAT!r})
row = catalogue.document['patterns'][0]
app.STATE.update(kg=load_kg({ORG!r}), selection=set())
app.current_record = lambda catalogue: (row['identifiers']['structural_pattern_id'], row)
app.inspector(catalogue)
""").run(timeout=20)
        self.assertFalse(app.exception)
        app.button(key="inspector-enumerate").click().run(timeout=20)
        self.assertFalse(app.exception)
        self.assertTrue(app.dataframe)
        self.assertIn("answer_variables", app.dataframe[0].value.columns)

if __name__ == "__main__":
    unittest.main()
