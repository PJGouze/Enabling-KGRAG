"""Replay new 14-A synthetic and fixture checks from the repository root."""
import concurrent.futures
import json

from run import run, root, here, output

if __name__ == "__main__":
    python = str(root / ".venv/bin/python")
    fixture = str(here / "controles/experiment.py")
    primary = str(output / "instances.jsonl")
    secondary = str(output / "instances-seed191.jsonl")
    cases = [
        ("synthetic", root, [python, str(here / "controles/test_alignment.py"), "-v"]),
        ("experiment", root, [python, fixture, primary]),
        ("experiment-alt-seed", root, ["env", "PYTHONHASHSEED=191", python, fixture, secondary]),
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(run, cases))
    if all(row["returncode"] == 0 for row in rows):
        rows.append(run(("experiment-reproducibility", root, ["cmp", primary, secondary])))
    (output / "new-commands.json").write_text(json.dumps(rows, indent=2) + "\n")
    raise SystemExit(any(row["returncode"] != 0 for row in rows))
