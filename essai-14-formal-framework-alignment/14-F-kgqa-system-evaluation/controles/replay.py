"""Re-run the unchanged historical controls with the verified Nobel inputs."""
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1]
RESTORED = next(HERE.parent.glob("14-E-*/suivi-linux/controles/replay_restored.py"))
FRAMEWORK = HERE.parent
OUTPUT = HERE / "outputs" / "regression"
OUTPUT.mkdir(exist_ok=True)
source = RESTORED.read_text()
source = source.replace("HERE = Path(__file__).resolve().parents[1]", f"HERE = Path({str(OUTPUT.parent)!r})")
source = source.replace("FRAMEWORK = HERE.parents[1]", f"FRAMEWORK = Path({str(FRAMEWORK)!r})")
source = source.replace('driver.HERE, driver.OUT = HERE, HERE / "outputs"',
                        f"driver.HERE, driver.OUT = HERE, Path({str(OUTPUT)!r})")
exec(compile(source, str(RESTORED), "exec"), {"__name__": "__main__"})

suites = {
    "explorer-non-gui": RESTORED.with_name("replay_explorer_non_gui.py"),
    "14d-bis": next(FRAMEWORK.glob("14-D-bis-*/controles/test_free_form.py")),
    "14e": next(FRAMEWORK.glob("14-E-*/controles/test_dataset.py")),
}
for name, path in suites.items():
    with (OUTPUT / f"{name}.log").open("w") as log:
        process = subprocess.run([sys.executable, str(path), "-v"], env={**os.environ, "PYTHONPATH": os.environ["PYTHONPATH"] + ":/usr/lib/python3/dist-packages"},
                                 stdout=log, stderr=subprocess.STDOUT)
        print(name, process.returncode, flush=True)
