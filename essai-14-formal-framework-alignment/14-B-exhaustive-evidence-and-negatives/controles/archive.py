"""Summarize checked artifacts and verify earlier experiments were preserved."""
from collections import Counter
import csv
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import zipfile

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from experiment import GRAPHS, PREVIOUS
from replay import HERE, OUT

ROOT = Path.cwd()
SCHEMAS = ROOT / "src/enabling_kgrag/templates"

def get(path):
    return json.loads(path.read_bytes())

def hash_file(path):
    return sha256(path.read_bytes()).hexdigest()

def save(path, payload):
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")

def tests(name, code):
    log = (OUT / f"{name}.log").read_text()
    n = sum(int(i) for i in re.findall(r"^Ran (\d+) tests?", log, re.M))
    assert code == 0 and not re.search(r"^FAILED|\.\.\. skipped", log, re.M)
    return {"passed": n, "failed": 0, "skipped": 0, "blocked": 0}

def verified_experiments():
    rows = get(OUT / "references.json")
    measured = get(OUT / "references-measured.json")
    assert hash_file(OUT / "references.json") == hash_file(OUT / "references-seed191.json")
    definition = get(SCHEMAS / "reference.schema.json")
    registry = Registry().with_resource(definition["$id"], Resource.from_contents(definition))
    references = Draft202012Validator(definition, registry=registry)
    negatives = Draft202012Validator(get(SCHEMAS / "negative-generation.schema.json"), registry=registry)
    cases = []
    for row, timed in zip(rows["references"], measured["references"], strict=True):
        source, reading = row["instance"], timed["instance"]
        references.validate(source)
        assert source["reference_complete"] and source["answer_graph"]["exhaustive"]
        assert {k: v for k, v in reading.items() if k != "costs"} == source
        cases.append({
            "fixture": row["fixture"], "case": row["case"], "counts": source["counts"],
            "graph_triples": source["answer_graph"]["triple_count"], "answerability": source["answerability"],
            "completeness": source["completeness"], "verification": source["verification"],
            "costs": reading["costs"], "instance_json_bytes": len(json.dumps(source, ensure_ascii=False,
                                                                  separators=(",", ":")).encode()),
        })
    reports = {}
    for graph, report in rows["negative_jobs"].items():
        negatives.validate(report)
        counts = report["status_counts"]
        total = sum(counts.values())
        reports[graph] = {"candidates": total, "counts": counts, "capacity": report["negative_capacity"],
                          "stop_reasons": report["stop_reasons"],
                          "verified_negative_fraction": counts["verified_negative"] / total,
                          "indeterminate_fraction": counts["indeterminate"] / total}
    return rows, cases, reports

def update_matrix():
    matrix = get(PREVIOUS / "IMPLEMENTATION-MATRIX-v2.json")
    reference = "src/enabling_kgrag/templates/reference.py"
    negative = "src/enabling_kgrag/templates/negatives.py"
    updates = {
        "F5.06": ("IMPLEMENTED_VERIFIED", negative, "Version 1 perturbs parameters from finite observed-role pools and records parent and edits."),
        "F5.07": ("IMPLEMENTED_VERIFIED", reference, "Independent empty-set and empty-union verification on the source; interrupted candidates remain indeterminate."),
        "F5.08": ("IMPLEMENTED_VERIFIED", negative, "Exactness is decision-complete and scoped to the declared parent and substitution universe."),
        "F5.09": ("PARTIALLY_IMPLEMENTED", reference, "Verified per-instance distinct Ga sizes available. Template-level capacity histograms remain 14-C work."),
        "F6.04": ("IMPLEMENTED_VERIFIED", reference, "Reference schema distinguishes a verified empty tuple relation and Ga from interrupted diagnostics."),
        "F7.02": ("PARTIALLY_IMPLEMENTED", reference, "Tuple-to-assignment-to-witness provenance retained up to its own binding limit."),
        "F7.03": ("IMPLEMENTED_VERIFIED", reference, "One snapshot-scoped union from all complete bindings independently verified."),
        "F7.04": ("IMPLEMENTED_VERIFIED", reference, "Ga includes explicit instantiated type constraints."),
        "F7.05": ("IMPLEMENTED_VERIFIED", reference, "Within snapshot, exact term identity and renamed fixture replay checked."),
        "F7.06": ("IMPLEMENTED_VERIFIED", reference, "Search, tuples, Ga, retained index and oracle outcomes are explicit."),
        "F7.07": ("IMPLEMENTED_VERIFIED", reference, "RDFLib source and Ga projections agree. Incomplete sufficient graph rejected by union comparison."),
        "F12.04": ("PARTIALLY_IMPLEMENTED", reference, "Formal references expose independent verification and answerability. Linguistic acceptance remains separate."),
        "F12.11": ("PARTIALLY_IMPLEMENTED", negative, "Substitution outcomes and incomplete diagnostics retained. Final linguistic rejection archive remains open."),
    }
    for row in matrix:
        update = updates.get(row["Requirement ID"])
        if update:
            row["Status"], row["Source location"], row["Gap"] = update
            row["Test evidence"] = "14-B outputs/synthetic.log and outputs/references.json; see resultats.json."
    save(HERE / "IMPLEMENTATION-MATRIX-v3.json", matrix)
    path = HERE / "IMPLEMENTATION-MATRIX-v3.csv"
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(matrix[0]))
        writer.writeheader()
        writer.writerows(matrix)
    with path.open(newline="") as stream:
        assert list(csv.DictReader(stream)) == matrix
    return len(matrix)

def main(scratch):
    commands = get(OUT / "replay-commands.json") + get(OUT / "new-commands.json")
    assert all(row["returncode"] == 0 for row in commands)
    grouped = {r["name"]: tests(r["name"], r["returncode"]) for r in commands
               if r["name"] in ("historical", "bis-a", "bis-c", "12d", "14a", "synthetic")}
    historical = sum(value["passed"] for key, value in grouped.items() if key != "synthetic")
    assert historical == 144 and grouped["synthetic"]["passed"] == 9
    rows, cases, negatives = verified_experiments()
    assert len(cases) == 19
    assert negatives["org"]["capacity"] == {"observed": 3, "status": "exact"}
    save(HERE / "resultats.json", {"historical_and_14a_test_totals": {
        "passed": historical, "failed": 0, "skipped": 0, "blocked": 0,
        "current_package_tests": 131, "archive_5563e16_tests": 13},
        "new_14b_tests": grouped["synthetic"], "test_groups": grouped,
        "references": cases, "negatives": negatives, "commands": commands,
        "initial_12d_replay": "Missing Nobel-full fixture in scratch archive. Resolved by linking the same frozen input and repeating the replay."})

    table = ["# Résultats sur fixtures", "",
             "| Fixture | Contrat | Arity | Tuples | Affectations | Témoins | Liaisons retenues | Ga (triplets) | Vérification |",
             "|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for row in cases:
        c = row["counts"]
        table.append(f"| {row['fixture']} | {row['case']} | {c['answer_arity']} | {c['answer_tuples']} | "
                     f"{c['satisfying_bindings']} | {c['distinct_witnesses']} | {c['retained_bindings']} | "
                     f"{row['graph_triples']} | {row['verification']['status']} |")
    table.extend(["", "| Génération | Tentatives | Négatifs | Encore positifs | Indéterminés | Capacité |",
                  "|---|---:|---:|---:|---:|---|"])
    for fixture, r in negatives.items():
        table.append(f"| {fixture} | {r['candidates']} | {r['counts']['verified_negative']} | "
                     f"{r['counts']['positive_after_substitution']} | {r['counts']['indeterminate']} | "
                     f"{r['capacity']['observed']} ({r['capacity']['status']}) |")
    (HERE / "TABLEAU.md").write_text("\n".join(table) + "\n")
    matrix_count = update_matrix()

    old_a = get(PREVIOUS/"manifest.json")
    old_13 = ROOT/"essai-13-implementation-gap-analysis"
    for folder, items in [(PREVIOUS, old_a["artifact_sha256"]),
                           (old_13, get(old_13/"manifest.json")["artifact_hashes_relative_to_audit"])]:
        assert all(hash_file(folder / path) == expected for path, expected in items.items())
    baseline = get(OUT/"baseline.json")
    current_head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    assert baseline["head"] == current_head
    modified_from_start = [p for p, h in baseline["uncommitted_14a_sha256"].items()
                           if hash_file(ROOT/p) != h]
    assert set(modified_from_start) == {"src/enabling_kgrag/cli.py", "docs/template-instantiation.md"}
    assert all(hash_file(ROOT / p) == h for p, h in baseline["reference_sha256"].items())
    sources = [ROOT / p for p in modified_from_start] + [
        SCHEMAS / name for name in ("reference.py", "negatives.py", "reference_cli.py", "reference.schema.json",
                                    "negative-generation.schema.json")]
    wheel = next((scratch / "dist").glob("*.whl"))
    with zipfile.ZipFile(wheel) as package:
        for path in sources:
            if "src" in path.relative_to(ROOT).parts:
                assert package.read(str(path.relative_to(ROOT/"src"))) == path.read_bytes()
    snapshot_hashes = {}
    for row in rows["references"]:
        label = row["fixture"]
        snapshot_hashes[label] = {"path": GRAPHS[label], "file_sha256": hash_file(ROOT/GRAPHS[label]),
                                  "graph_sha256": row["instance"]["graph_fingerprint"]}
    artifacts = {str(path.relative_to(HERE)): hash_file(path) for path in sorted(HERE.rglob("*"))
                 if path.is_file() and path.name != "manifest.json" and "__pycache__" not in path.parts}
    save(HERE / "manifest.json", {
        "date": "2026-12-02", "baseline": baseline,
        "environment": {"platform": platform.platform(), "python": platform.python_version(),
                        "poetry": subprocess.check_output(["poetry", "--version"], text=True).strip(),
                        **{p: version(p) for p in ("rdflib", "jsonschema", "streamlit", "enabling-kgrag")}},
        "graph_snapshots": snapshot_hashes,
        "fixture_provenance": {str(PREVIOUS/"outputs/instances.jsonl"): hash_file(PREVIOUS/"outputs/instances.jsonl")},
        "configuration": {"reference": rows["budget"], "negative": rows["negative_policy"],
                          "hash_seeds": [0, 191], "measurement_reproducibility": "Cost telemetry excluded from byte comparison."},
        "commands": commands,
        "changed_14b_sources_sha256": {str(path.relative_to(ROOT)): hash_file(path) for path in sources},
        "artifact_sha256": artifacts,
        "build_sha256": {p.name: hash_file(p) for p in (scratch/"dist").iterdir() if p.is_file()},
    })
    assert all(hash_file(HERE/path)==checksum for path,checksum in artifacts.items())
    print(f"Verified {historical} replay tests, {len(cases)} reference rows, {matrix_count} matrix rows and {len(artifacts)} artifact hashes.")

if __name__ == "__main__":
    main(Path(sys.argv[1]))
