"""Fingerprint the assembled study, the historical inputs and the private pilot files."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess

from study import D, HERE, PREP, ROOT, population

result = json.loads((HERE / "resultats.json").read_bytes())
inv, _, visited = population()
inputs = {ROOT / path for path in [*visited, *inv["source_file_sha256"]]}
inputs.update(PREP.iterdir())
inputs.update(D / "outputs" / f"{status}.jsonl" for status in ("reject", "undetermined"))


def hashes(paths):
    return {str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


outputs = [p for p in HERE.rglob("*") if p.is_file() and p != HERE / "manifest.json"
           and PREP not in p.parents and "__pycache__" not in p.parts]
document = {
    "experiment": "16-C", "date": "2026-12-03", "seed": 16,
    "base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
    "environment": {"python": platform.python_version(), "os": platform.system()},
    "cohort": {"size": 67, "original_l2": 61, "multivariable_pilot": 6, "lexically_blocked": 11},
    "evaluation": {"new_controls": 16, "historical_controls": 16, "llm_attempts": 0,
                   "boundary_tests_passed": 4, "native_model_inputs_verified": 56},
    "ollama": result["ollama"], "human_annotations_collected": 0, "private_exports": "local_only",
    "input_sha256": hashes(inputs), "artifact_sha256": hashes(outputs),
}
(HERE / "manifest.json").write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
