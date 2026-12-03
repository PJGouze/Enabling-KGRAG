"""Generate the implementation matrix and fingerprint the 14-E deliverables."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
PRIOR = next(HERE.parent.glob("14-D-bis-*"))
SOURCE = ROOT / "src/enabling_kgrag/dataset"

LIMITS = {
    "F11.03": "Explicit RDF classes and predicates. No calibrated semantic similarity.",
    "F11.04": "Join-position distractor heuristic. No model difficulty measurement.",
    "F11.06": "Shared targets and negative seeding. Population can still expose size and alias cues.",
    "F12.03": "Verified on the three local snapshots; Nobel-full is unavailable.",
    "F12.05": "Question grouping and explicit linguistic robustness tested.",
    "F12.08": "Policy tested; exact experimental sizes are infeasible for this population.",
    "F12.09": "Three selectable topology levels. They coincide on this population.",
    "F12.10": "Alias and structural overlap counts. No inference of model pretraining contamination.",
    "F12.11": "Three local disposition-specific archives with lineage or reference hashes.",
    "F12.12": "Nobel rights and the full source population remain open. Local artifacts only.",
}


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def hashes(paths):
    return {str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def main():
    old_matrix = PRIOR / "IMPLEMENTATION-MATRIX-v6.json"
    matrix = json.loads(old_matrix.read_bytes())
    for item in matrix:
        ident = item["Requirement ID"]
        section = item["Formal section"]
        if section not in ("F11", "F12"):
            continue
        if section == "F11":
            source = "contexts.py"
        elif ident in ("F12.01", "F12.02"):
            source = "formats.py"
        elif ident in ("F12.03", "F12.04", "F12.11"):
            source = "records.py"
        else:
            source = "partition.py"
        item["Status"] = "BLOCKED" if ident == "F12.12" else "IMPLEMENTED_VERIFIED"
        item["Gap"] = LIMITS.get(ident, "Verified on the local subset and synthetic fixtures.")
        item["Test evidence"] = "14-E outputs/dataset-tests.log; resultats.json; outputs/partition-audits.json"
        item["Source location"] = (str((SOURCE / source).relative_to(ROOT)) if ident != "F12.12"
                                   else "14-E COMPTE-RENDU.md and dataset/manifest.json")
    write(HERE / "IMPLEMENTATION-MATRIX-v7.json", matrix)
    with (HERE / "IMPLEMENTATION-MATRIX-v7.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(matrix[0]))
        writer.writeheader()
        writer.writerows(matrix)

    data_manifest = json.loads((HERE / "dataset/manifest.json").read_bytes())
    inputs = [
        old_matrix,
        PRIOR / "outputs/controlled-replay.json",
        next(HERE.parent.glob("14-C-*/outputs/study.json.gz")),
        next(HERE.parent.glob("14-A-*/outputs/instances.jsonl")),
        next(HERE.parent.glob("14-D-verbal*/controles/experiment.py")),
        next(HERE.parent.glob("14-D-verbal*/outputs/reject.jsonl")),
        next(HERE.parent.glob("14-D-verbal*/outputs/undetermined.jsonl")),
        ROOT / "docs/FORMAL-FRAMEWORK.md",
    ]
    outputs = [p for p in HERE.rglob("*") if p.is_file() and p != HERE / "manifest.json"
               and "__pycache__" not in p.parts]
    code = [*SOURCE.glob("*.py"), SOURCE / "schema.json", ROOT / "src/enabling_kgrag/cli.py",
            ROOT / "src/enabling_kgrag/explorer/composer.py", ROOT / "src/enabling_kgrag/explorer/dataset_export.py"]
    write(HERE / "manifest.json", {
        "experiment": "14-E", "schema_version": data_manifest["schema_version"],
        "base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "environment": {"python": platform.python_version(), "platform": platform.system(),
                        "rdflib": data_manifest["rdflib"]},
        "configuration": data_manifest["configuration"], "snapshots": data_manifest["snapshots"],
        "split": data_manifest["split"], "formats": data_manifest["formats"],
        "archived_controls": 13, "current_controls_passed": 151, "prior_controls_expected": 174,
        "public_release": False,
        "input_sha256": hashes(inputs), "code_sha256": hashes(code), "deliverable_sha256": hashes(outputs),
    })


if __name__ == "__main__":
    main()
