"""Write the version matrix and content hashes for the complete evaluation."""
from csv import DictWriter
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess

from rdflib import __version__ as rdflib_version

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
PREVIOUS = next(HERE.parent.glob("14-E-*"))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def hashes(paths):
    return {str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def main():
    old = PREVIOUS / "IMPLEMENTATION-MATRIX-v7.json"
    matrix = json.loads(old.read_bytes())
    gaps = {
        2: "Lexical neighborhood measured. Local LLM adapter fixture verified; Ollama offline.",
        3: "Correlated tuples measured on the controlled benchmark. Free-form model performance unmeasured.",
        4: "Public lexical linker covers controlled questions. Native role names use public vocabulary heuristics.",
        6: "Role mismatch and term match scored independently with zero-denominator reporting.",
        16: "No structural split approved for training. Existing partition overlaps audited descriptively.",
        17: "Prediction and scoring time and process RSS measured. Human effort not measured.",
        21: "Paired instance bootstrap for exact-match differences. Related-instance dependence remains.",
    }
    for entry in matrix:
        if entry["Formal section"] != "F13":
            continue
        num = int(entry["Requirement ID"].split(".")[1])
        entry["Status"] = ("BLOCKED" if num == 16 else "PARTIALLY_IMPLEMENTED" if num == 17
                           else "IMPLEMENTED_VERIFIED")
        name = "kgqa_baselines.py" if num in (2, 3, 4) else "kgqa.py"
        entry["Source location"] = (f"src/enabling_kgrag/evaluation/{name}" if num <= 12 or num in (19, 20)
                                    else "14-F controles/experiment.py")
        entry["Gap"] = gaps.get(num, "Verified in the controlled diagnostic fixture or 14-E extended dataset replay.")
        entry["Test evidence"] = "14-F resultats.json, outputs/diagnostics.json, outputs/f13-tests.log"
    write(HERE / "IMPLEMENTATION-MATRIX-v8.json", matrix)
    with (HERE / "IMPLEMENTATION-MATRIX-v8.csv").open("w", newline="", encoding="utf-8") as file:
        writer = DictWriter(file, fieldnames=list(matrix[0]))
        writer.writeheader()
        writer.writerows(matrix)
    dataset = PREVIOUS / "suivi-linux/rejeu-14e/dataset"
    result = json.loads((HERE / "resultats.json").read_bytes())
    source = ROOT / "src/enabling_kgrag/evaluation"
    inputs = [old, dataset / "manifest.json", dataset / "partitions.json",
              dataset / "evaluation.jsonl", dataset / "supervision.jsonl",
              ROOT / "docs/FORMAL-FRAMEWORK.md"]
    outputs = [p for p in HERE.rglob("*") if p.is_file() and p != HERE / "manifest.json"
               and "__pycache__" not in p.parts]
    replay = json.loads((HERE / "outputs/regression/regression-summary.json").read_bytes())
    supplemental = {"explorer-non-gui": 2, "14d-bis": 4, "14e": 5}
    for name, count in supplemental.items():
        text = (HERE / f"outputs/regression/{name}.log").read_text()
        if f"Ran {count} tests" not in text or not text.rstrip().endswith("OK"):
            raise ValueError(f"Incomplete supplemental regression {name}")
    current = replay["current_passed"] + sum(supplemental.values())
    archive = replay["archive_5563e16_passed"]
    write(HERE / "manifest.json", {
        "experiment": "14-F", "metrics_version": "1.0.0",
        "base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "environment": {"python": platform.python_version(), "platform": platform.system(), "rdflib": rdflib_version},
        "configuration": result["configuration"],
        "prior_controls": {"expected": 179, "current_passed": current, "historical_archive_passed": archive,
                           "missing_streamlit": 179-current-archive},
        "new_controls": 6, "artifact_access": "local_only",
        "input_sha256": hashes(inputs), "code_sha256": hashes(source / name for name in ("kgqa.py", "kgqa_baselines.py")),
        "deliverable_sha256": hashes(outputs),
    })


if __name__ == "__main__":
    main()
