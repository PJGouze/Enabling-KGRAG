"""Run experiment commands locally and capture results and raw output."""
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
import time

root = Path.cwd()
here = Path(__file__).resolve().parents[1]
output = here / "outputs"

def run(case):
    name, cwd, args = case
    started = time.monotonic()
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1",
           "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false"}
    with (output / (name + ".log")).open("w") as stream:
        try:
            code = subprocess.run(args, cwd=cwd, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                  timeout=420).returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            code = None
            print(exc, file=stream)
    print(name, code, flush=True)
    return dict(name=name, cwd=str(cwd), command=args, returncode=code,
                seconds=round(time.monotonic()-started, 3), log=f"outputs/{name}.log")

if __name__ == "__main__":
    clone, yaml_path = map(Path, sys.argv[1:3])
    python = str(root / ".venv/bin/python")
    commands = [
        ("lock", root, ["poetry", "check", "--lock"]),
        ("build", root, ["poetry", "build", "--output", str(clone / "dist")]),
        ("historical", root, ["env", f"AUDIT_YAML_PATH={yaml_path}", "bash",
                              "essai-11-dataset-composer/controles/historique.sh"]),
    ]
    for name, path in (
        ("bis-a", "essai-12-C-bis-benchmark-evaluation/A-metrics/controles/verifier.py"),
        ("bis-c", "essai-12-C-bis-benchmark-evaluation/C-capacity-aware-composer/controles/verifier.py"),
        ("12d", "essai-12-competency-questions/12-D-canonical-verbalisation/controles/verifier.py"),
    ):
        commands.append((name, clone, [python, path, "-v"]))
    # The verifier and byte replay share a temporary checkout. Sequence them.
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(run, commands))
    rows.append(run(("12d-replay", clone, [python,
        "essai-12-competency-questions/12-D-canonical-verbalisation/controles/reproductibilite.py"])))
    (output / "replay-commands.json").write_text(json.dumps(rows, indent=2) + "\n")
