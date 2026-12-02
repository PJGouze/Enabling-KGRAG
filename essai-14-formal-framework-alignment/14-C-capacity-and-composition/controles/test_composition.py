from collections import defaultdict
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rdflib import Graph, Namespace, Variable
from streamlit.testing.v1 import AppTest

from enabling_kgrag import load_kg, Catalogue
from enabling_kgrag.patterns.model import Pattern
from enabling_kgrag.sampling.capacity_profiles import ProfileConfig, profile_template
from enabling_kgrag.sampling.controlled_cli import profile_job
from enabling_kgrag.sampling.controlled_composer import _solve, compose_verified
from enabling_kgrag.templates import Template
from enabling_kgrag.templates.catalogue import generate_template_catalogue

ORG = "essai-02-queryfy-local/upstream/org.ttl"
CAT = "essai-09-pattern-extraction/integration/catalogues/org.json.gz"
E = Namespace("urn:14c:")

def reference(key, family, n, kind="positive", arity=1):
    term = {"kind": "iri", "value": str(E.example)}
    graph = {"scope": "graph", "triple_count": n, "exhaustive": True,
             "triples": [[term, term, {"kind": "iri", "value": str(E[str(i)])}] for i in range(n)]}
    return {"instance": {"schema_version": "0.3.0", "instance_id": key, "template_id": "template",
                         "graph_fingerprint": "graph", "answerability": kind, "reference_complete": True,
                         "verification": {"status": "verified", **dict.fromkeys(
                             ("source_answers_equal", "graph_answers_equal", "witness_union_equal",
                              "source_contains_graph", "size_matches"), True)},
                         "completeness": dict.fromkeys(("search", "answers", "answer_graph"), "exact"),
                         "answers": [[term] * arity] if n else [],
                         "answer_variables": [str(i) for i in range(arity)], "answer_graph": graph},
            "features": {"family_id": family}}

def population(rows, complete=True):
    return {"schema_version": "0.4.0", "scope": {"graph_fingerprint": "graph",
            "template_ids": ["template"], "complete": complete},
            "profiles": [{"template_id": "template", "population_complete": complete,
                          "records": rows, "exclusions": {}}]}

def rule(name, *selectors):
    return {"name": name, "buckets": [{"id": str(i), "where": where, "count": quota}
                                      for i, (where, quota) in enumerate(selectors)]}

class Composition(unittest.TestCase):
    def test_solver_against_brute_force(self):
        universe = [(1, 1, 0), (1, 1, 1), (1, 1, 1), (1, 0, 1), (1, 0, 0)]
        groups = defaultdict(list)
        for key, signature in enumerate(universe):
            groups[signature].append(str(key))
        for quotas in product(range(6), range(4), range(4)):
            expected = any(tuple(map(sum, zip(*rows))) == quotas for rows in
                           combinations(universe, quotas[0]) if rows) or quotas == (0, 0, 0)
            selected, _, decided = _solve(groups, quotas, 1000)
            self.assertTrue(decided)
            self.assertEqual(selected is not None, expected, quotas)
            if selected:
                self.assertEqual(tuple(map(sum, zip(*(universe[int(key)] for key in selected)))), quotas)

    def test_joint_negative_quota_overlap_and_duplicates(self):
        a = reference("a", "star", 6, arity=2)
        b = reference("b", "direct", 0, "verified_negative")
        c = reference("c", "direct", 3)
        sources = [population([a, b, c, a])]
        config = {"target": 2, "ga_upper_bounds": [5], "formulations_per_instance": 3,
                  "distributions": [
                      rule("joint", ({"family_id": "star", "ga_bin": "6+"}, 1),
                           ({"answerability": "verified_negative", "ga_bin": "0"}, 1)),
                      rule("overlap", ({"family_id": "star"}, 1), ({"answer_arity": 2}, 1)),
                  ]}
        result = compose_verified(sources, config)
        self.assertEqual(result["selected_ids"], ["a", "b"])
        self.assertEqual(result["exclusions"]["duplicate_reference"], 1)
        self.assertEqual(result["distributions"][0]["tv"], 0)
        self.assertIsNone(result["distributions"][1]["tv"])
        self.assertIsNone(result["distributions"][1]["quota_fulfilment"])
        self.assertEqual(result["stages"]["requested_linguistic_variants"], 6)
        self.assertEqual(compose_verified(sources, config), result)

    def test_rational_weights_and_independent_topology_dimensions(self):
        rows = [reference("a", "star", 6), reference("b", "direct", 2), reference("c", "direct", 2)]
        for row, direction in zip(rows, ("out", "in", "in")):
            row["features"].update(directed_topology_id=direction, undirected_topology_id="shared")
        config = {"target": 3, "distributions": [
            {"name": "directions", "buckets": [
                {"id": "out", "where": {"directed_topology_id": "out"}, "weight": "1/3"},
                {"id": "in", "where": {"directed_topology_id": "in"}, "weight": "2/3"}]},
            rule("undirected", ({"undirected_topology_id": "shared"}, 3)),
        ]}
        result = compose_verified([population(rows)], config)
        self.assertEqual(result["feasibility"], "feasible")
        self.assertEqual(result["distributions"][0]["tv"], 0)
        self.assertEqual([x["count"] for x in result["distributions"][0]["buckets"]], [1, 2])

    def test_feasibility_and_explicit_approval(self):
        rows = [reference("a", "star", 3), reference("b", "direct", 6)]
        request = {"target": 1, "ga_upper_bounds": [5], "distributions": [
            rule("family", ({"family_id": "star"}, 1)), rule("size", ({"ga_bin": "6+"}, 1))]}
        result = compose_verified([population(rows)], request)
        self.assertEqual(result["feasibility"], "incompatible_constraints")
        self.assertFalse(result["selected_ids"])
        pending = compose_verified([population(rows, False)], request)
        self.assertEqual(pending["feasibility"], "indeterminate")
        self.assertEqual(pending["within_verified_pool"], "infeasible")
        deficient = compose_verified([population(rows)], {"target": 3})
        self.assertEqual(deficient["feasibility"], "infeasible_in_verified_population")
        with self.assertRaisesRegex(ValueError, "current proposal"):
            compose_verified([population(rows)], request, approval={"proposal_id": "stale", "reason": "approve"})
        approved = compose_verified([population(rows)], request, approval={
            "proposal_id": result["proposal"]["proposal_id"], "reason": "User approved"})
        self.assertEqual(approved["allocation_status"], "approved_adjustment")
        self.assertEqual(len(approved["selected_ids"]), 1)
        self.assertEqual(approved["approval"]["reason"], "User approved")

    def test_reject_unverified_and_solver_budget(self):
        row = reference("a", "star", 3)
        pending = reference("b", "star", 0, "verified_negative")
        pending["instance"]["verification"]["witness_union_equal"] = False
        rejected = compose_verified([population([row, pending])], {"target": 2})
        self.assertEqual(rejected["exclusions"]["unverified_reference"], 1)
        self.assertEqual(rejected["feasibility"], "indeterminate")
        limited = compose_verified([population([row])], {"target": 1, "solver_states": 1})
        self.assertFalse(limited["solver_decided"])
        self.assertEqual(limited["feasibility"], "indeterminate")

    def test_profile_histograms_and_partial_reference_population(self):
        x, y = Variable("x"), Variable("y")
        graph = Graph()
        graph.add((E.a, E.rel, E.b))
        graph.add((E.c, E.rel, E.d))
        kg = load_kg(graph)
        template = Template(Pattern(((x,E.rel,y),)), (y,), (x,))
        full = profile_template(kg, template)
        self.assertEqual(full["positive_formal"]["value"], 2)
        self.assertEqual(full["portable"]["value"], 2)
        self.assertEqual(full["histograms"]["positive"]["ga_triples"], {"1": 2})
        cut = profile_template(kg, template, ProfileConfig(max_positive_references=1))
        self.assertEqual(cut["positive_formal"]["status"], "exact")
        self.assertEqual(cut["histograms"]["positive"]["status"], "lower_bound")
        self.assertFalse(cut["population_complete"])

    def test_cli_profile_and_allocation_parity(self):
        catalogue = Catalogue.load(CAT)
        templates = generate_template_catalogue(catalogue, [catalogue.document["patterns"][0]["identifiers"]["semantic_pattern_id"]])
        key = templates.document["templates"][0]["template"]["template_id"]
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            templates_file, job, output, allocation = [folder/p for p in ("templates.json","job.json","population.json","allocation.json")]
            templates.export(templates_file)
            job.write_text("{}")
            subprocess.run([sys.executable, "-m", "enabling_kgrag.cli", "profile-capacity", "--kg", ORG,
                            "--templates", str(templates_file), "--template", key, "--config", str(job),
                            "--output", str(output)], check=True)
            data = json.loads(output.read_bytes())
            self.assertEqual(data, profile_job(load_kg(ORG), templates, [key], {}))
            config = {"target": 1, "distributions": []}
            job.write_text(json.dumps(config))
            subprocess.run([sys.executable, "-m", "enabling_kgrag.cli", "compose-verified", "--population",
                            str(output), "--config", str(job), "--output", str(allocation)], check=True)
            self.assertEqual(json.loads(allocation.read_bytes()), compose_verified([data], config))

    def test_gui_select_profile_and_approve(self):
        window = AppTest.from_string(f"""
import streamlit as st
from enabling_kgrag import load_kg, Catalogue
from enabling_kgrag.explorer.controlled_composer import render
cat = Catalogue.load({CAT!r})
st.session_state.update(kg=load_kg({ORG!r}), selection={{cat.document["patterns"][0]["identifiers"]["structural_pattern_id"]}})
render(cat, st.session_state, "test_")
""").run(timeout=20)
        window.button(key="test_verified_orient").click().run(timeout=20)
        self.assertFalse(window.exception)
        templates = window.session_state["test_verified_templates"]
        key = templates.document["templates"][0]["template"]["template_id"]
        window.multiselect(key="test_verified_selected").set_value([key]).run(timeout=20)
        window.button(key="test_verified_profile").click().run(timeout=20)
        self.assertFalse(window.exception)
        window.text_area(key="test_verified_config").set_value('{"target": 1000}').run(timeout=20)
        window.button(key="test_verified_run").click().run(timeout=20)
        self.assertFalse(window.session_state["test_verified_result"]["selected"])
        window.text_input(key="test_verified_reason").set_value("test approval").run(timeout=20)
        window.button(key="test_verified_approve").click().run(timeout=20)
        self.assertFalse(window.exception)
        self.assertEqual(window.session_state["test_verified_result"]["allocation_status"], "approved_adjustment")

if __name__ == "__main__":
    unittest.main()
