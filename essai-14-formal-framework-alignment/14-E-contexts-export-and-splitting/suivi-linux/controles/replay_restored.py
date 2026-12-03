"""Replay prior controls without changing their reports or installing dependencies."""
import importlib.util
import json
import os
from pathlib import Path
import re
from shutil import copyfile
import subprocess
import sys
import tempfile

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parents[1]
FRAMEWORK = HERE.parents[1]
PREVIOUS = next(FRAMEWORK.glob("14-D-verbalisation-*"))
spec = importlib.util.spec_from_file_location("historical_driver", PREVIOUS / "controles/replay.py")
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
driver.HERE, driver.OUT = HERE, HERE / "outputs"

if __name__ == "__main__":
    driver.OUT.mkdir(exist_ok=True)
    python = str(Path(sys.executable).absolute())
    with tempfile.TemporaryDirectory(prefix="14d-bis-replay-") as directory:
        archive_path = Path(directory) / "checkout.tar"
        with archive_path.open("wb") as stream:
            subprocess.run(["git", "archive", "HEAD"], stdout=stream, check=True)
        subprocess.run(["tar", "-xf", str(archive_path), "-C", directory], check=True)

        for name in ("sources/nobel.nt", "ontologies/nobel.rdf"):
            relative = Path("essai-08-macos-nobel/nobel") / name
            copyfile(ROOT / relative, Path(directory) / relative)

        sys.argv = ["replay", directory, os.environ["AUDIT_YAML_PATH"]]
        driver.main()
        rows = [driver.run(("14d", ROOT, [python, str(PREVIOUS / "controles/test_pipeline.py"), "-v"], "current"))]
        # Retry suites independently so a missing source in one suite cannot prevent others from running.
        for suite in ("essai-08-macos-nobel/nobel", "essai-08-macos-nobel/reconstruction-nobel",
                      "essai-09-pattern-extraction/shexer", "essai-09-pattern-extraction/characteristic-sets",
                      "essai-09-pattern-extraction/multicentres", "tests"):
            rows.append(driver.run((Path(suite).name, ROOT,
                                   [python, "-m", "unittest", "discover", "-s", suite, "-v"], "current")))
        if importlib.util.find_spec("streamlit") is None:
            for name, folder, relative in (
                ("14a", ROOT, "essai-14*/14-A-*/controles/test_alignment.py"),
                ("14c", ROOT, "essai-14*/14-C-*/controles/test_composition.py"),
                ("14d", ROOT, "essai-14*/14-D-verbal*/controles/test_pipeline.py"),
                ("bis-c", Path(directory), "essai-12-C*/C-*/controles/verifier.py"),
            ):
                script = next(folder.glob(relative))
                rows.append(driver.run((name + "-without-gui", folder,
                                        [python, str(next(FRAMEWORK.glob("14-D-bis-*/controles/run_without_gui.py"))), str(script)],
                                        "current_harness_skips_app_test")))
        (driver.OUT / "additional-replay-commands.json").write_text(json.dumps(rows, indent=2) + "\n")
    suites = ("14a", "14b", "14c", "14d", "bis-a", "bis-c", "12d", "nobel", "reconstruction-nobel",
              "shexer", "characteristic-sets", "multicentres", "tests")
    expected = (8, 9, 8, 9, 7, 3, 7, 4, 10, 7, 9, 11, 65)
    summary = {}
    for name, count in zip(suites, expected, strict=True):
        fallback = driver.OUT / (name + "-without-gui.log")
        log = fallback if fallback.exists() and importlib.util.find_spec("streamlit") is None else driver.OUT / (name + ".log")
        text = log.read_text()
        ran = int(match[1]) if (match := re.search(r"^Ran (\d+) tests?", text, re.M)) else 0
        missed = {label: int(n) for label, n in re.findall(r"(failures|errors|skipped)=(\d+)", text)}
        summary[name] = {"expected": count, "passed": ran - sum(missed.values()), **missed,
                         "not_run": count - ran, "log": log.name}
    historic = (driver.OUT / "historical.log").read_text()
    counts = [int(n) for n in re.findall(r"^Ran (\d+) tests?[^\n]*\nOK$", historic, re.M)][:3]
    archive_passed = sum(counts) if counts == [5, 4, 4] else 0
    (driver.OUT / "regression-summary.json").write_text(json.dumps({
        "current": summary, "current_passed": sum(row["passed"] for row in summary.values()),
        "archive_5563e16_passed": archive_passed, "archive_expected": 13,
        "expected_total": 170,
    }, indent=2) + "\n")
