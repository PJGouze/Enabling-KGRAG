"""Consolidate the local release-readiness evidence and authenticate its inputs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
FRAMEWORK = ROOT / "essai-14-formal-framework-alignment"
F = next(FRAMEWORK.glob("14-F-*"))
E = next(FRAMEWORK.glob("14-E-*/suivi-linux/rejeu-14e/dataset"))


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def hashes(paths):
    return {str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def main():
    before = read(F / "IMPLEMENTATION-MATRIX-v8.json")
    after = read(HERE / "IMPLEMENTATION-MATRIX-v9.json")
    installation = read(HERE / "controles/offline-install.json")
    audit = read(HERE / "controles/scientific-audit.json")
    gui = read(HERE / "controles/gui-probe.json")
    historical_open = sum(row["Status"] != "IMPLEMENTED_VERIFIED" for row in before)
    audited = [row for row in after if "V8 Status" in row]
    remaining = sum(row["Status"] != "IMPLEMENTED_VERIFIED" for row in after)
    assert historical_open == len(audited) == 27 and remaining == 26
    assert installation["pipeline"]["exact_evaluations"] == 8
    assert audit["references_unchanged"] and audit["public_projection_equal"]
    assert audit["role_alignment"]["instances"]["unique_correct"] == 108
    summary = {
        "matrix": {"rows": len(after), "audited_previous_open_items": len(audited), "open_items": remaining,
                   "v9_statuses": dict(Counter(row["Status"] for row in after)),
                   "release_dispositions": dict(Counter(row["Release disposition"] for row in audited))},
        "installation": installation,
        "streamlit": {"present": gui["streamlit_installed"], "controls": gui["controls"]},
        "scientific_audit": audit,
        "release_ready": False,
        "release_blockers": ["project_software_license", "asset_specific_redistribution_rights",
                             "public_archive_and_persistent_identifier"],
        "new_external_benchmarks": 0, "human_annotations": 0,
    }
    write(HERE / "resultats.json", summary)
    inputs = [ROOT / "pyproject.toml", ROOT / "poetry.lock", ROOT / "README.md",
              ROOT / "docs/resources-track.md", ROOT / "docs/FORMAL-FRAMEWORK.md",
              ROOT / "essai-08-macos-nobel/nobel/manifest.json",
              F / "IMPLEMENTATION-MATRIX-v8.json", F / "resultats.json", F / "manifest.json",
              F / "predictions/runs.jsonl", E / "supervision.jsonl", E / "evaluation.jsonl", E / "manifest.json"]
    outputs = [p for p in HERE.rglob("*") if p.is_file() and p != HERE / "manifest.json"
               and "__pycache__" not in p.parts]
    write(HERE / "manifest.json", {
        "experiment": "15", "date": "2026-12-03",
        "base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "environment": {"python": platform.python_version(), "platform": platform.system()},
        "official_eswc_call": "https://2027.eswc-conferences.org/calls/papers-resource-track/",
        "input_sha256": hashes(inputs), "deliverable_sha256": hashes(outputs),
        "controls": {"network_downloads": 0, "archived_runs_reanalyzed": 1296,
                     "sensitivity_resamples_per_condition": 5000, "sensitivity_seed": 15},
    })


if __name__ == "__main__":
    main()
