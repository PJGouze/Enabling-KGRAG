"""Profile four frozen graphs, compare allocation and paired negative search."""
from collections import Counter
from dataclasses import replace
import gzip
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

from rdflib import Variable

from enabling_kgrag import load_kg, ValidationBudget
from enabling_kgrag.patterns.model import decode_term
from enabling_kgrag.sampling.capacity_composer import admission, legacy_allocate
from enabling_kgrag.sampling.capacity_profiles import ProfileConfig, profile_template
from enabling_kgrag.sampling.controlled_composer import _ga_bin, compose_verified
from enabling_kgrag.templates import Template
from enabling_kgrag.templates.instance_model import json_bytes
from enabling_kgrag.templates.instantiation import InstantiationConfig, discover_parameters, instantiate_template
from enabling_kgrag.templates.negatives import NegativePolicy, generate_negatives
from enabling_kgrag.templates.reference import ReferenceBudget
from enabling_kgrag.validation import Matcher

ROOT = Path("essai-14-formal-framework-alignment")
PREVIOUS_A = next(ROOT.glob("14-A-*"))
PREVIOUS_B = next(ROOT.glob("14-B-*"))
GRAPHS = {
    "org": "essai-02-queryfy-local/upstream/org.ttl",
    "org-negative": "essai-05-q2forge/org-jointure-negative.ttl",
    "nobel-small": "essai-08-macos-nobel/nobel/extraits/nobel-small.nt",
    "nobel-full": "essai-08-macos-nobel/nobel/sources/nobel.nt",
}
SEEDS = (12, 42, 73, 101, 202)
BINS = [8, 24]
DISCOVERY = InstantiationConfig(discovery=ValidationBudget(bindings=512, states=12000), max_tuples=512)
GUIDANCE_DISCOVERY = InstantiationConfig(discovery=ValidationBudget(bindings=4096, states=32000), max_tuples=4096)
REFERENCE = ReferenceBudget(search=ValidationBudget(bindings=512, states=12000), max_retained_bindings=64)


def paired(kg, guide, measure):
    # Both low-marginal compatibility and candidate outcomes are snapshot-relative.
    started = perf_counter()
    found = discover_parameters(kg, guide, GUIDANCE_DISCOVERY)
    guidance_seconds = perf_counter() - started
    years = Variable("annee")
    categories = Variable("categorie")
    # Use the known typed 2014 Chemistry parent from the 12-C controls.
    archive = Path("essai-12-competency-questions/12-C-instantiation/controles/references-12a-09d.json")
    parent_archive = next(r["instance"]["parameters"] for r in json.loads(archive.read_bytes())
                          if r["case"] == "year-category" and r["graph"] == "nobel")
    parent = {years: decode_term(parent_archive["annee"]), categories: decode_term(parent_archive["categorie"])}
    results = []
    for seed in SEEDS:
        settings = NegativePolicy(max_substitutions=1, max_candidates_per_parent=8, max_candidates=8, seed=seed)
        for strategy in ("random", "joint_guided"):
            start = perf_counter()
            report = generate_negatives(kg, guide, [parent], settings, REFERENCE, measure=measure,
                                        joint_observations=found["tuples"] if strategy == "joint_guided" else None,
                                        screening_limit=256)
            assert all(p["answerability"] == "positive" for p in report["parents"])
            assert report["parents"] and len(report["candidates"]) == 8
            verified = [r for r in report["candidates"] if r["status"] == "verified_negative"]
            assert all(r["instance"]["verification"]["status"] == "verified" for r in verified)
            results.append({"strategy": strategy, "seed": seed, "report": report,
                            "negative_ids": sorted(r["instance_id"] for r in verified),
                            "attempted_roles": dict(Counter(change["parameter"] for r in report["candidates"]
                                                            for change in r["perturbation"]["substitutions"])),
                            **({"seconds": perf_counter() - start} if measure else {})})
    return {"observed_joint_tuples": len(found["tuples"]), "joint_search_complete": found["exhaustive"],
            "joint_search_stop": found["stop_reason"], "rows": results,
            **({"guidance_seconds": guidance_seconds} if measure else {})}


def quotas(name, entries, *dimensions):
    values = Counter(tuple(entry[dim] for dim in dimensions) for entry in entries)
    return {"name": name, "buckets": [{"id": str(i+1), "where": dict(zip(dimensions, key)), "count": n}
                                     for i, (key, n) in enumerate(sorted(values.items()))]}


def allocations(reports, measure):
    pool = {}
    common, shared_reports = [], []
    for report in reports:
        profiles = []
        for profile in report["profiles"]:
            shared_rows = []
            for entry in profile["records"]:
                row = entry["instance"]
                values = {**entry["features"], "answerability": row["answerability"],
                          "ga_bin": _ga_bin(row["answer_graph"]["triple_count"], BINS)}
                pool.setdefault(row["instance_id"], values)
                if (entry.get("portability") == "portable" and row["answerability"] == "positive"
                        and row["completeness"]["witness_index"] == "exact"):
                    legacy = {"instance_id": row["instance_id"], "family": values["family_id"]}
                    common.append(legacy)
                    shared_rows.append(entry)
            profiles.append({**profile, "records": shared_rows, "population_complete": True})
        shared_reports.append({"schema_version": "0.4.0", "scope": {**report["scope"], "complete": True,
                               "population": "frozen_common_positive_intersection"}, "profiles": profiles})
    common = list({row["instance_id"]: row for row in common}.values())
    assert len(common) >= 5
    positive_ids = [k for k in sorted(pool) if pool[k]["answerability"] == "positive"]
    family_heads = {}
    for key in positive_ids:
        family_heads.setdefault(pool[key]["family_id"], key)
    positive_ids = list(dict.fromkeys([*family_heads.values(), *positive_ids]))
    shared_heads = {}
    for row in common:
        shared_heads.setdefault(row["family"], row["instance_id"])
    common_map = {r["instance_id"]: r for r in common}
    common_examples = [common_map[key] for key in dict.fromkeys([*shared_heads.values(), *common_map])][:5]
    negative_ids = [k for k in sorted(pool) if pool[k]["answerability"] == "verified_negative"]
    assert negative_ids
    selected = [pool[k] for k in positive_ids[:4] + negative_ids[:2]]
    outcomes = []
    for seed in SEEDS:
        for label, dimensions in (("structure", ("family_id",)), ("ga_size", ("ga_bin",)),
                                  ("joint", ("family_id", "ga_bin", "answerability"))):
            target = {"target": len(selected), "seed": seed, "ga_upper_bounds": BINS,
                      "distributions": [quotas(label, selected, *dimensions)]}
            if label == "joint":
                target["distributions"] += [quotas("arity", selected, "answer_arity")]
            report = compose_verified(reports, target, measure=measure)
            assert report["allocation_status"] == "exact"
            outcomes.append({"scenario": label, "config": target, "report": report})
        family = common[0]["family"]
        for scenario, buckets in (
            ("common_allocation", quotas("structure", [{"family_id": r["family"]} for r in common_examples], "family_id")),
            ("common_shortfall", {"name": "structure", "buckets": [
                {"id": "missing", "where": {"family_id": family + "-outside-pool"}, "count": 5}]}),
        ):
            target = {"target": 5, "seed": seed, "distributions": [buckets]}
            old, counts = legacy_allocate(sorted(common, key=lambda row: row["instance_id"]),
                                          {r["where"]["family_id"]: r["count"] for r in buckets["buckets"]},
                                          5, Random(seed))
            new = compose_verified(shared_reports, target, measure=measure)
            after = None
            if scenario.endswith("shortfall"):
                assert not new["selected"]
                after = compose_verified(shared_reports, target, approval={
                    "proposal_id": new["proposal"]["proposal_id"],
                    "reason": "Experimental approval for the recorded alternative"}, measure=measure)
            else:
                assert new["allocation_status"] == "exact"
            outcomes.append({"scenario": scenario, "config": target, "legacy_ids": sorted(r["instance_id"] for r in old),
                             "legacy_counts": dict(counts), "report": new, "approved_report": after})
    return {"targets": outcomes, "common_positive_ids": sorted(r["instance_id"] for r in common)}


def compare_discovery(kg, template, matcher, measure):
    """Compare one positive-only representative template with identical search and retention caps."""
    rows = []
    for seed in SEEDS:
        settings = replace(DISCOVERY, evidence=REFERENCE.search, max_evidence_bindings=64,
                           max_instances_per_template=8, max_instances=8, strategy="sample_distinct", seed=seed)
        start = perf_counter()
        old = instantiate_template(kg, template, settings, matcher=matcher)
        old_seconds = perf_counter() - start
        start = perf_counter()
        new = profile_template(kg, template, ProfileConfig(max_positive_references=8, seed=seed),
                               settings, REFERENCE, matcher=matcher)
        new_seconds = perf_counter() - start
        assert old["symmetry_reduced_formal"] == new["positive_formal"]
        old_ids = {row["instance_id"] for row in old["instances"] if admission(row) == "pass"}
        new_ids = {row["instance"]["instance_id"] for row in new["records"] if row["portability"] == "portable"}
        rows.append({"seed": seed, "template_id": template.template_id, "legacy_formal": old["symmetry_reduced_formal"],
                     "new_formal": new["positive_formal"], "legacy_admitted_ids": sorted(old_ids),
                     "new_portable_ids": sorted(new_ids), "common": len(old_ids & new_ids),
                     **({"legacy_seconds": old_seconds, "new_seconds": new_seconds} if measure else {})})
    return rows


def main(destination, measure):
    frozen = [json.loads(line) for line in (PREVIOUS_A/"outputs/instances.jsonl").read_text().splitlines()]
    templates = Path("essai-12-competency-questions/12-A-template-model/templates")
    guide = Template.from_document(json.loads((templates/"year-category.json").read_bytes()))
    negative_results, reports, discovery_comparison = {}, [], {}
    for fixture, source in GRAPHS.items():
        kg = load_kg(source)
        matcher = Matcher(kg.graph)
        rows = [r for r in frozen if r["fixture"] == fixture]
        chosen = rows if fixture.startswith("org") else [r for r in rows if r["case"] in ("N01", "N04", "year-category")]
        profiles = []
        for entry in chosen:
            template = Template.from_document(entry["template"])
            negative = (NegativePolicy(max_candidates=24, max_candidates_per_parent=8, seed=14)
                        if fixture == "org" and len(template.parameter_variables) == 2 else None)
            profile = profile_template(kg, template, ProfileConfig(max_positive_references=8, max_negative_parents=3, seed=14),
                                       DISCOVERY, REFERENCE, negative_policy=negative, matcher=matcher, measure=measure)
            profiles.append(profile)
        reports.append({"schema_version": "0.4.0", "fixture": fixture,
                        "scope": {"graph_fingerprint": kg.metadata["graph_sha256"],
                                  "template_ids": sorted(p["template_id"] for p in profiles),
                                  "complete": all(p["population_complete"] for p in profiles)}, "profiles": profiles})
        representative = next(r for r in chosen if r["case"] == ("ORG-personne" if fixture.startswith("org") else "N01"))
        discovery_comparison[fixture] = compare_discovery(kg, Template.from_document(representative["template"]), matcher, measure)
        print(fixture, "profiles", len(profiles), "references", sum(len(p["records"]) for p in profiles), flush=True)
        if fixture.startswith("nobel"):
            negative_results[fixture] = paired(kg, guide, measure)
            print(fixture, "paired", [(r["seed"], r["strategy"], len(r["negative_ids"]))
                                     for r in negative_results[fixture]["rows"]], flush=True)

    b = json.loads((PREVIOUS_B/"outputs/references.json").read_bytes())
    prior = {fixture: {"input_arity": len(report["settings"]["replaceable"]),
                       "attempts": len(report["candidates"]), "counts": report["status_counts"]}
             for fixture, report in b["negative_jobs"].items() if fixture.startswith("nobel")}
    report = {"populations": reports, "negative_comparison": negative_results,
              "nobel_14b": prior, "allocation": allocations(reports, measure), "discovery_comparison": discovery_comparison}
    payload = json_bytes(report)
    destination.write_bytes(gzip.compress(payload, mtime=0) if destination.suffix == ".gz" else payload)

if __name__ == "__main__":
    main(Path(sys.argv[1]), "--measure" in sys.argv[2:])
