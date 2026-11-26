"""Replay four preserved graphs, three structural allocations and RDF controls."""
import argparse
from collections import Counter
from dataclasses import asdict
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import resource
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

import rdflib

from enabling_kgrag import Catalogue, ValidationBudget, load_kg, recompute_support
from enabling_kgrag.explorer.composer import distribution_rows
from enabling_kgrag.sampling import (
    SamplingConfig, allocate_quotas, build_plan, make_selection, records, sample_instantiations, save_plan, validate_selection,
)

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parent
INTEGRATION = ROOT / "essai-09-pattern-extraction/integration"
EXPLORER = ROOT / "essai-10-semantic-pattern-explorer"


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def timed(function, repeats=3):
    times = []
    for _ in range(repeats):
        start = perf_counter()
        result = function()
        times.append(perf_counter() - start)
    return result, {"seconds": times, "median_seconds": statistics.median(times)}


def via_cli(cat, selection, config, kg, identifier, expected, expected_rdf):
    hashes = {}
    with TemporaryDirectory() as subdir:
        output = Path(subdir) / "plan.json"
        instances = Path(subdir) / "instances.json"
        for seed in ("1", "777"):
            subprocess.run([sys.executable, "-m", "enabling_kgrag.cli", "sample", "--catalogue", str(cat),
                            "--selection", str(selection), "--config", str(config), "--output", str(output),
                            "--kg", str(kg), "--pattern", identifier, "--instances", str(instances)],
                           env=os.environ | {"PYTHONHASHSEED": seed}, check=True)
            assert output.read_bytes() == expected.read_bytes()
            assert json.loads(instances.read_text()) == expected_rdf
            hashes[seed] = {"plan_sha256": digest(output), "samples_sha256": digest(instances)}
    assert hashes["1"] == hashes["777"]
    return hashes


def run(out):
    for folder in ("plans", "selections", "instanciations", "configurations", "captures", "controles", "traces"):
        (out / folder).mkdir(parents=True, exist_ok=True)
    inputs = json.loads((INTEGRATION / "manifest.json").read_text())
    manifest = {"experiment": "11", "date_locale": "2026-11-26", "python": platform.python_version(),
                "rdflib": rdflib.__version__, "platform": platform.platform(), "inputs": {}}
    results = {}
    for name, source in inputs["entrees"].items():
        kg_path = ROOT / source["fichier_relatif_au_depot"]
        cat_path = INTEGRATION / "catalogues" / f"{name}.json.gz"
        cat_relative = cat_path.relative_to(INTEGRATION).as_posix()
        assert digest(kg_path) == source["sha256"]
        cat_sha = digest(cat_path)
        assert cat_sha == inputs["fichiers_experimentaux_sha256"][cat_relative]
        kg = load_kg(kg_path, format=source["format"])
        catalogue = Catalogue.load(cat_path)
        assert kg.metadata["graph_sha256"] == catalogue.document["kg"]["graph_sha256"]
        assert len(kg.graph) == source["triplets"]
        by_id = records(catalogue)
        legacy = json.loads((EXPLORER / "controles" / f"selection-{name}.json").read_text())
        checked = validate_selection(catalogue, legacy)
        selection, preparation = timed(lambda: make_selection(catalogue, by_id))
        _, validation = timed(lambda: validate_selection(catalogue, selection))
        equal_weights = dict.fromkeys(by_id, Fraction(1))
        _, rounding = timed(lambda: allocate_quotas(equal_weights, 1000))
        selection_path = out / "selections" / f"{name}.json"
        write(selection_path, selection)
        budget = ValidationBudget(bindings=100, states=2500)
        target = 1000 if name.startswith("nobel") else 17
        preferred = {i: 5 for i, r in by_id.items() if "multi_center" in r["topology"]["tags"] and
                     any(p["method"] == "composition" for p in r["provenance"])}
        strategies = {
            "A": SamplingConfig(target=target, strategy="catalogue-proportional", sampling_budget=budget,
                                validation_budget=budget),
            "B": SamplingConfig(target=target, strategy="family-balanced", sampling_budget=budget,
                                validation_budget=budget),
            "C": SamplingConfig(target=target, strategy="custom", sampling_budget=budget,
                                validation_budget=budget, pattern_weights=preferred,
                                family_weights={f: 4 for f in ("tree", "triangle", "cycle")
                                                if f in catalogue.document["statistics"]["topologies"]}),
        }
        report = {"legacy_selection": checked["pattern_ids"], "population": len(by_id),
                  "source_support_statuses": dict(Counter(r["validation"]["support_status"] for r in by_id.values())),
                  "motifs_with_composition_provenance": len(preferred),
                  "distinct_topologies": len({r["identifiers"]["topology_id"] for r in by_id.values()}),
                  "distinct_semantic_ids": len({r["identifiers"]["semantic_pattern_id"] for r in by_id.values()}),
                  "root_orbits": sum(len(r["possible_roots"]) for r in by_id.values()),
                  "prepare_selection": preparation, "validate_selection": validation,
                  "hamilton_1000_equal_motif_weights": rounding, "scenarios": {}}
        manifest["inputs"][name] = {"graph_file": kg_path.relative_to(ROOT).as_posix(), "graph_file_sha256": source["sha256"],
                                    "graph_sha256": selection["graph_sha256"], "triples": len(kg.graph),
                                    "catalogue_file": cat_path.relative_to(ROOT).as_posix(), "catalogue_file_sha256": cat_sha,
                                    "catalogue_sha256": selection["catalogue_sha256"]}
        for letter, config in strategies.items():
            path = out / "plans" / f"{name}-{letter}.json"
            config_path = out / "configurations" / f"{name}-{letter}.json"
            write(config_path, asdict(config))
            plan, allocation = timed(lambda: build_plan(catalogue, selection, config))
            save_plan(catalogue, plan, path)
            _, display = timed(lambda: [distribution_rows(axis, target) for axis in plan["distributions"].values()])
            report["scenarios"][letter] = {"allocation_with_validation": allocation,
                                           "distribution_table_preparation": display,
                                           "patterns_with_quota": sum(n > 0 for n in plan["quotas"].values()),
                                           "composition_quota": sum(plan["quotas"][i] for i in preferred),
                                           "distributions": plan["distributions"]}
        identifier = checked["pattern_ids"][0]
        config = strategies["A"]
        support, report["support_recount"] = timed(
            lambda: recompute_support(kg, catalogue.pattern(identifier), budget), repeats=1)
        evidence, report["rdf_sampling"] = timed(
            lambda: sample_instantiations(kg, catalogue, identifier, config), repeats=1)
        write(out / "instanciations" / f"{name}.json", evidence)
        write(out / "controles" / f"{name}-support.json", support)
        if support["status"] == "exact":
            alternative = next(i for i in sorted(by_id) if i != identifier)
            weighted_selection = make_selection(catalogue, [identifier, alternative])
            support_config = SamplingConfig(target=target, strategy="support", support_measure="distinct_bindings",
                                            unavailable="exclude", validation_budget=budget)
            observations = {identifier: {"measure": "distinct_bindings", "status": "exact",
                                         "count": support["distinct_bindings"]}}
            weighted = build_plan(catalogue, weighted_selection, support_config, observations)
            save_plan(catalogue, weighted, out / "plans" / f"{name}-support.json")
            report["support_weighting"] = {"excluded": weighted["support_excluded"], "quotas": weighted["quotas"]}
        report["rdf"] = {k: v for k, v in evidence.items() if k not in {"configuration", "samples"}}
        report["rdf"].update(sample_size=len(evidence["samples"]),
                             sample_distinct_proofs=len({r["proof_id"] for r in evidence["samples"]}))
        report["hash_seed_replay"] = via_cli(cat_path, selection_path, out / "configurations" / f"{name}-A.json",
                                             kg_path, identifier, out / "plans" / f"{name}-A.json", evidence)
        del kg, catalogue, by_id
        results[name] = report
        print(f"{name}: {report['population']} patterns, {report['rdf']['sample_size']} RDF samples", flush=True)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    write(out / "resultats.json", {"graphs": results, "python_peak_rss_bytes": peak if sys.platform == "darwin" else peak * 1024,
                                  "timing_repetitions_light": 3, "timing_repetitions_rdf": 1})
    write(out / "manifest.json", manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=SOURCE)
    run(parser.parse_args().output)
