"""Re-run the fixture protocol and tests locally, including hash-seed reproducibility."""
from concurrent.futures import ThreadPoolExecutor
import json

from replay import ROOT, HERE, OUT, run

if __name__ == "__main__":
    python = str(ROOT / ".venv/bin/python")
    controls = HERE / "controles"
    experiment = str(controls / "experiment.py")
    primary = str(OUT / "study.json.gz")
    alternate = str(OUT / "study-seed191.json.gz")
    jobs = [
        ("synthetic", ROOT, [python, str(controls / "test_composition.py"), "-v"], "current"),
        ("experiment", ROOT, [python, experiment, primary], "current"),
        ("experiment-seed191", ROOT, ["env", "PYTHONHASHSEED=191", python, experiment, alternate], "current"),
    ]
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(run, jobs))
    rows.append(run(("reproducibility", ROOT, ["cmp", primary, alternate], "current")))
    rows.append(run(("experiment-costs", ROOT, [python, experiment, str(OUT / "study-measured.json.gz"), "--measure"], "current")))
    (OUT / "new-commands.json").write_text(json.dumps(rows, indent=2) + "\n")
    raise SystemExit(any(row["returncode"] != 0 for row in rows))
