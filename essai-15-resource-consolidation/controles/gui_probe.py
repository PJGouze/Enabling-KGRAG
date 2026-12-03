"""Reissue five historical GUI tests with installed dependencies only."""
from importlib.util import find_spec
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
jobs = (
    ("14a", "essai-14*/14-A-*/controles/test_alignment.py", "Alignment.test_gui_orientation_controls"),
    ("14c", "essai-14*/14-C-*/controles/test_composition.py", "Composition.test_gui_select_profile_and_approve"),
    ("14d", "essai-14*/14-D-verbal*/controles/test_pipeline.py", "Tests.test_gui_generation_and_review"),
    ("12c-bis", "essai-12-C-bis*/C-*/controles/verifier.py", "ComposerControls.test_ui_cli_api_and_config"),
    ("explorer", "tests/test_explorer.py", "Explorer.test_framework_smoke"),
)


def main():
    optional = find_spec("streamlit") is not None
    results = []
    for name, glob, case in jobs:
        path = next(ROOT.glob(glob))
        target = ROOT / ".venv/bin/python"
        result = subprocess.run([str(target), str(path), case, "-v"], cwd=ROOT, env=os.environ,
                                capture_output=True, text=True, timeout=90)
        output = result.stdout + result.stderr
        if not optional and ("No module named 'streamlit'" in output or "skipped" in output):
            state = "blocked_missing_streamlit"
        elif result.returncode == 0 and "Ran 1 test" in output and "skipped" not in output:
            state = "passed"
        else:
            state = "failed_or_unverified"
        results.append({"suite": name, "case": case, "status": state, "returncode": result.returncode,
                        "output": output})
    print(json.dumps({"streamlit_installed": optional, "controls": results}, indent=2))


if __name__ == "__main__":
    main()
