"""Summarize the 14-C study and verify the preserved evidence chain."""
from collections import Counter
import csv
import gzip
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import zipfile

from experiment import GRAPHS, PREVIOUS_A, PREVIOUS_B, SEEDS
from replay import ROOT, HERE, OUT

def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")

def summarize(data, timed):
    profiles, negative, allocations = [], {}, []
    for group, measured in zip(data["populations"], timed["populations"], strict=True):
        group_rows = []
        for new, cost in zip(group["profiles"], measured["profiles"], strict=True):
            for polarity in ("positive", "verified_negative"):
                histogram = new["histograms"][polarity]
                n = sum(row["instance"]["answerability"] == polarity for row in new["records"])
                assert sum(histogram["ga_triples"].values()) == n
                assert sum(histogram["answer_cardinality"].values()) == n
                if polarity == "verified_negative":
                    assert not set(histogram["ga_triples"]) - {"0"}
            fields = ("template_id", "features", "positive_formal", "negative_formal", "portable",
                      "verified_references", "histograms", "population_complete", "exclusions", "discovery")
            group_rows.append({k: new[k] for k in fields} | {"costs": cost["costs"], "records": len(new["records"])})
        profiles.append({"fixture": group["fixture"], "scope": group["scope"], "profiles": group_rows})
    for fixture, pilot in data["negative_comparison"].items():
        measured = timed["negative_comparison"][fixture]
        negative[fixture] = {k: v for k, v in pilot.items() if k != "rows"}
        negative[fixture]["guide_seconds"] = measured["guidance_seconds"]
        negative[fixture]["strategies"] = {}
        for mode in ("random", "joint_guided"):
            rows = [r for r in measured["rows"] if r["strategy"] == mode]
            counts = {str(r["seed"]): len(r["negative_ids"]) for r in rows}
            roles = Counter()
            for row in rows:
                roles.update(row["attempted_roles"])
            negative[fixture]["strategies"][mode] = {
                "verified_by_seed": counts, "verified_cumulative": sum(counts.values()),
                "attempts": sum(len(r["report"]["candidates"]) for r in rows),
                "distinct_negative_ids": len({i for r in rows for i in r["negative_ids"]}),
                "evaluation_and_screen_seconds": sum(r["seconds"] for r in rows), "roles": dict(roles),
            }
    for case, measured in zip(data["allocation"]["targets"], timed["allocation"]["targets"], strict=True):
        report = case["report"]
        assert all(row["instance"]["reference_complete"] for row in report["selected"])
        summary = {k: report[k] for k in ("feasibility", "request", "allocation_status", "selected_ids",
                                         "coverage", "distributions", "exclusions", "scopes")}
        summary.update(scenario=case["scenario"], costs=measured["report"]["costs"])
        if "legacy_ids" in case:
            summary.update(legacy_ids=case["legacy_ids"], legacy_counts=case["legacy_counts"])
        if case.get("approved_report"):
            approved = case["approved_report"]
            summary["approved_adjustment"] = {k: approved[k] for k in ("proposal", "approval", "selected_ids")}
            assert not report["selected_ids"] and approved["approval"]["reason"]
        allocations.append(summary)
    return profiles, negative, allocations

def matrix_v4():
    rows = read(PREVIOUS_B / "IMPLEMENTATION-MATRIX-v3.json")
    profile = "src/enabling_kgrag/sampling/capacity_profiles.py"
    allocation = "src/enabling_kgrag/sampling/controlled_composer.py"
    gui = "src/enabling_kgrag/explorer/controlled_composer.py"
    updates = {
        "F5.02": ("IMPLEMENTED_VERIFIED", profile, "Formal positive count is deduplicated and scoped to complete discovery or an observed prefix."),
        "F5.03": ("IMPLEMENTED_VERIFIED", profile, "Portable and complete verified references counted for declared positive and negative populations."),
        "F5.08": ("IMPLEMENTED_VERIFIED", profile, "Configured parent cohort and finite policy preserved. Joint-compatible screening does not imply negative verification."),
        "F5.09": ("IMPLEMENTED_VERIFIED", profile, "Per-template Ga and answer cardinality histograms with independent exactness by answerability."),
        "F5.10": ("PARTIALLY_IMPLEMENTED", profile, "Formal, portable and verified reference stages available; linguistic realization and acceptance remain future work."),
        "F8.01": ("IMPLEMENTED_VERIFIED", gui, "Explorer selection exposes bounded orientation selection and verified-capacity profiling."),
        "F8.02": ("IMPLEMENTED_VERIFIED", allocation, "Exact counts and Hamilton quotas recorded by declared category."),
        "F8.03": ("IMPLEMENTED_VERIFIED", allocation, "Scoped feasibility and bucket deficits with explicit unknowns."),
        "F8.04": ("IMPLEMENTED_VERIFIED", allocation, "Simultaneous marginal constraints with a bounded exact solver."),
        "F8.05": ("IMPLEMENTED_VERIFIED", allocation, "Joint selectors use conjunctions of supported dimensions."),
        "F8.06": ("IMPLEMENTED_VERIFIED", allocation, "Disjoint Ga bins use independently verified distinct triple counts."),
        "F8.07": ("IMPLEMENTED_VERIFIED", allocation, "Only verified negatives may fill negative quotas."),
        "F8.08": ("IMPLEMENTED_VERIFIED", allocation, "Adjustments require an explicit approval digest and reason."),
        "F8.09": ("PARTIALLY_IMPLEMENTED", allocation, "Requested formulations counted separately without language generation."),
        "F8.10": ("PARTIALLY_IMPLEMENTED", allocation, "Formal report carries stable units and placeholders for post-validation stages."),
        "F8.11": ("IMPLEMENTED_VERIFIED", allocation, "Explicit user objectives without imposed scientific presets."),
    }
    for row in rows:
        updated = updates.get(row["Requirement ID"])
        if updated:
            row["Status"], row["Source location"], row["Gap"] = updated
            row["Test evidence"] = "14-C synthetic.log and scoped fixture study; see resultats.json."
    write(HERE/"IMPLEMENTATION-MATRIX-v4.json", rows)
    path = HERE/"IMPLEMENTATION-MATRIX-v4.csv"
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with path.open(newline="") as stream:
        assert list(csv.DictReader(stream)) == rows
    return len(rows)

def tables(profiles, experiment):
    lines = ["# Résultats sur fixtures", "",
             "| Snapshot | Orientations profilées | Références | Portée fermée |",
             "|---|---:|---:|---|"]
    for row in profiles:
        lines.append(f"| {row['fixture']} | {len(row['profiles'])} | "
                     f"{sum(p['records'] for p in row['profiles'])} | {'oui' if row['scope']['complete'] else 'non'} |")
    lines += ["", "| Cible | Graines | Statut | Instances sélectionnées |",
              "|---|---:|---|---|"]
    grouped = {}
    for run in experiment:
        grouped.setdefault(run["scenario"], []).append(run)
    for name, runs in grouped.items():
        count = ", ".join(sorted({str(len(r["selected_ids"])) for r in runs}))
        statuses = ", ".join(sorted({r["feasibility"] for r in runs}))
        lines.append(f"| {name} | {len(runs)} | {statuses} | {count} |")
    lines += ["", "Pour common_shortfall, aucune sélection avant approbation. Après approbation de la proposition, cinq instances sont sélectionnées dans chaque rejeu."]
    (HERE/"TABLEAU.md").write_text("\n".join(lines)+"\n")

def main(scratch):
    commands = read(OUT/"replay-commands.json") + read(OUT/"new-commands.json")
    assert all(r["returncode"] == 0 for r in commands)
    groups = {}
    for row in commands:
        log = (HERE / row["log"]).read_text()
        n = sum(map(int, re.findall(r"^Ran (\d+) tests?", log, re.M)))
        if n:
            assert not re.search(r"^FAILED|\.\.\. skipped", log, re.M)
            groups[row["name"]] = n
    assert sum(v for k,v in groups.items() if k != "synthetic") == 153 and groups["synthetic"] == 8
    for historical in [ROOT/"essai-13-implementation-gap-analysis", PREVIOUS_A, PREVIOUS_B]:
        manifest = read(historical/"manifest.json")
        items = manifest.get("artifact_sha256", manifest.get("artifact_hashes_relative_to_audit"))
        assert all(digest(historical / p) == h for p, h in items.items())
    study = read(OUT/"study.json.gz")
    measured = read(OUT/"study-measured.json.gz")
    assert digest(OUT/"study.json.gz") == digest(OUT/"study-seed191.json.gz")
    profiles, negative, allocations = summarize(study, measured)
    tables(profiles, allocations)
    matrix_length = matrix_v4()
    write(HERE/"resultats.json", {"test_groups": groups, "replay_tests": {
        "passed": 153, "failed": 0, "skipped": 0, "blocked": 0, "current_package": 140,
        "historical_archive_5563e16": 13}, "new_tests": {"passed": 8, "failed": 0, "skipped": 0, "blocked": 0},
        "profiles": profiles, "negative_comparison": negative, "historical_nobel_negative_pilot": study["nobel_14b"],
        "allocation": allocations, "common_positive_instances": len(study["allocation"]["common_positive_ids"]),
        "matched_discovery": measured["discovery_comparison"], "commands": commands,
        "study_artifacts": ["outputs/study.json.gz", "outputs/study-measured.json.gz"]})
    baseline = read(OUT/"baseline.json")
    assert all(digest(ROOT / p) == h for p,h in baseline["reference_sha256"].items())
    assert subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip() == baseline["head"]
    paths = sorted(set(subprocess.check_output(
        ["git","ls-files","-m","-o","--exclude-standard","--","src","docs"],text=True).splitlines()))
    changed = {p:digest(ROOT/p) for p in paths if baseline["uncommitted_source_sha256"].get(p) != digest(ROOT/p)}
    wheel = next((scratch/"dist").glob("*.whl"))
    with zipfile.ZipFile(wheel) as package:
        for path in changed:
            if path.startswith("src/"):
                assert package.read(path.removeprefix("src/")) == (ROOT/path).read_bytes()
    hashes = {str(p.relative_to(HERE)):digest(p) for p in HERE.rglob("*")
              if p.is_file() and "__pycache__" not in p.parts and p.name != "manifest.json"}
    write(HERE/"manifest.json", {"baseline": baseline, "date": "2026-12-02",
        "environment": {"platform": platform.platform(), "python": platform.python_version(),
                        "poetry":subprocess.check_output(["poetry","--version"],text=True).strip(),
                        **{p:version(p) for p in ("rdflib","jsonschema","streamlit","enabling-kgrag")}},
        "graphs": {row["fixture"]: {"path": GRAPHS[row["fixture"]], "file_sha256": digest(ROOT/GRAPHS[row["fixture"]]),
                                    "graph_sha256": row["scope"]["graph_fingerprint"]} for row in profiles},
        "configuration": {"experimental_seeds": SEEDS, "byte_replay_hash_seeds": [0,191],
                          "full_configurations": "outputs/study.json.gz"},
        "commands": commands, "updated_source_sha256": changed, "artifact_sha256": hashes,
        "build_sha256": {p.name:digest(p) for p in (scratch/"dist").iterdir() if p.is_file()}})
    assert all(digest(HERE / p) == h for p,h in hashes.items())
    print(f"Verified 153 replay tests, 8 new tests, {matrix_length} requirements and {len(hashes)} artifact hashes.")

if __name__ == "__main__":
    main(Path(sys.argv[1]))
