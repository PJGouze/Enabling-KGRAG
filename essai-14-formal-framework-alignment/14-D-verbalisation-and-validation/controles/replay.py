"""Replay checkpoint and 14-A suites, using a scratch archive for old scripts."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "outputs"

def run(spec):
    name, cwd, args, platform = spec
    started = time.monotonic()
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1",
           "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false"}
    log = OUT / f"{name}.log"
    with log.open("w") as stream:
        try:
            code = subprocess.run(args, cwd=cwd, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                  timeout=420).returncode
        except (OSError, subprocess.TimeoutExpired) as error:
            code = None
            print(error, file=stream)
    print(name, code, flush=True)
    return dict(name=name, cwd=str(cwd), argv=args, returncode=code, seconds=round(time.monotonic()-started, 3),
                scope=platform, log=str(log.relative_to(HERE)))

def main():
    scratch, yaml_root = map(Path, sys.argv[1:3])
    python = str(ROOT / ".venv/bin/python")
    a = next((ROOT/"essai-14-formal-framework-alignment").glob("14-A-*"))
    b = next((ROOT/"essai-14-formal-framework-alignment").glob("14-B-*"))
    c = next((ROOT/"essai-14-formal-framework-alignment").glob("14-C-*"))
    experiments = [
        ("lock", ROOT, ["poetry", "check", "--lock"], "current"),
        ("build", ROOT, ["poetry", "build", "--output", str(scratch/"dist")], "current"),
        ("historical", ROOT, ["env", f"AUDIT_YAML_PATH={yaml_root}", "bash",
                              "essai-11-dataset-composer/controles/historique.sh"], "mixed_5563e16_and_current"),
        ("bis-a", scratch, [python, "essai-12-C-bis-benchmark-evaluation/A-metrics/controles/verifier.py", "-v"], "current"),
        ("bis-c", scratch, [python, "essai-12-C-bis-benchmark-evaluation/C-capacity-aware-composer/controles/verifier.py", "-v"], "current"),
        ("12d", scratch, [python, "essai-12-competency-questions/12-D-canonical-verbalisation/controles/verifier.py", "-v"], "current"),
        ("14a", ROOT, [python, str(a/"controles/test_alignment.py"), "-v"], "current"),
        ("14b", ROOT, [python, str(b/"controles/test_reference.py"), "-v"], "current"),
        ("14c", ROOT, [python, str(c/"controles/test_composition.py"), "-v"], "current"),
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(run, experiments))
    rows.append(run(("12d-replay", scratch, [python,
        "essai-12-competency-questions/12-D-canonical-verbalisation/controles/reproductibilite.py"], "current")))
    (OUT/"replay-commands.json").write_text(json.dumps(rows, indent=2)+"\n")
    return any(row["returncode"] != 0 for row in rows)

if __name__ == "__main__":
    raise SystemExit(main())
