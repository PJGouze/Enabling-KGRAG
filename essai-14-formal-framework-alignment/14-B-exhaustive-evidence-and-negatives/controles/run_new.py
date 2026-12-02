"""Replay new tests, deterministic artifacts, and separately measured fixture costs."""
from concurrent.futures import ThreadPoolExecutor
import json

from replay import ROOT, HERE, OUT, run

if __name__ == "__main__":
    python = str(ROOT / ".venv/bin/python")
    controls = HERE / "controles"
    experiment = str(controls / "experiment.py")
    primary = str(OUT / "references.json")
    alternate = str(OUT / "references-seed191.json")
    commands = [
        ("synthetic", ROOT, [python, str(controls / "test_reference.py"), "-v"], "current"),
        ("experiment", ROOT, [python, experiment, primary], "current"),
        ("experiment-seed191", ROOT, ["env", "PYTHONHASHSEED=191", python, experiment, alternate], "current"),
    ]
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(run, commands))
    rows.append(run(("reproducibility", ROOT, ["cmp", primary, alternate], "current")))
    rows.append(run(("experiment-costs", ROOT, [python, experiment, str(OUT / "references-measured.json"),
                                                "--measure"], "current")))
    (OUT / "new-commands.json").write_text(json.dumps(rows, indent=2) + "\n")
    raise SystemExit(any(row["returncode"] != 0 for row in rows))
