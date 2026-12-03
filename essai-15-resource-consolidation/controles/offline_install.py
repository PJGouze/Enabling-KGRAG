"""Exercise the built wheel in a new venv without network or host imports."""
from base64 import urlsafe_b64encode
from hashlib import sha256
from importlib.metadata import distribution
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent


def pack_local(name, wheelhouse):
    """Reuse the immutable files of an installed pure-Python distribution."""
    dist = distribution(name)
    canonical_name = name.replace("-", "_")
    target = wheelhouse / f"{canonical_name}-{dist.version}-py3-none-any.whl"
    record = []
    with ZipFile(target, "w", ZIP_DEFLATED) as wheel:
        for path in sorted(dist.files):
            if ".." in path.parts or path.suffix == ".pyc" or path.name in ("RECORD", "INSTALLER", "REQUESTED"):
                continue
            payload = dist.locate_file(path).read_bytes()
            wheel.writestr(str(path), payload)
            digest = urlsafe_b64encode(sha256(payload).digest()).decode().rstrip("=")
            record.append(f"{path},sha256={digest},{len(payload)}")
        record_path = f"{canonical_name}-{dist.version}.dist-info/RECORD"
        wheel.writestr(record_path, "\n".join([*record, f"{record_path},,"]) + "\n")
    return {"version": dist.version, "kind": "repacked_installed_files"}


def main():
    base_env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    base_env.update(PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
    with tempfile.TemporaryDirectory(prefix="kgrag-release-") as directory:
        root = Path(directory)
        wheelhouse = root / "wheels"
        wheelhouse.mkdir()
        poetry = Path.home() / ".local/share/enabling-kgrag/poetry/bin/poetry"
        executable = str(poetry) if poetry.exists() else "poetry"
        command = [executable, "build", "--format", "wheel", "--output", str(wheelhouse)]
        build = subprocess.run(command, cwd=ROOT, env=base_env, capture_output=True, text=True, check=True)
        wheel = next(wheelhouse.glob("enabling_kgrag-*.whl"))
        with ZipFile(wheel) as contents:
            packaged = set(contents.namelist())
            for expected in ("enabling_kgrag/dataset/schema.json", "enabling_kgrag/explorer/assets/cytoscape.min.js",
                             "enabling_kgrag/explorer/assets/CYTOSCAPE-LICENSE.txt",
                             "enabling_kgrag/evaluation/kgqa.py"):
                assert expected in packaged
        env_path = root / "env"
        subprocess.run([sys.executable, "-m", "venv", str(env_path)], env=base_env, check=True)
        python = str(env_path / "bin/python")
        installation = [python, "-I", "-m", "pip", "install", "--no-index", "--find-links", str(wheelhouse), str(wheel)]
        raw = subprocess.run(installation, cwd=root, env=base_env, capture_output=True, text=True)
        dependencies = {name: pack_local(name, wheelhouse) for name in ("rdflib", "pyparsing")}
        subprocess.run(installation, cwd=root, env=base_env, capture_output=True, text=True, check=True)
        subprocess.run([python, "-I", "-m", "pip", "check"], cwd=root, env=base_env, capture_output=True,
                       text=True, check=True)
        subprocess.run([str(env_path / "bin/enabling-kgrag"), "--help"], cwd=root, env=base_env,
                       capture_output=True, text=True, check=True)
        location = subprocess.check_output([python, "-I", "-c", "import enabling_kgrag; print(enabling_kgrag.__file__)"],
                                           cwd=root, env=base_env, text=True).strip()
        assert Path(location).is_relative_to(env_path)
        smoke = subprocess.check_output([python, "-I", str(HERE / "controles/smoke.py")],
                                        cwd=root, env=base_env, text=True)
        print(json.dumps({"status": "passed_core_wheel_smoke", "offline_original_wheelhouse_exit": raw.returncode,
                          "offline_original_wheelhouse_error": raw.stderr.strip().splitlines(),
                          "dependencies": dependencies, "build": build.stdout.strip(),
                          "wheel_sha256": sha256(wheel.read_bytes()).hexdigest(),
                          "pip_check": "pass", "isolated_import": True, "pipeline": json.loads(smoke)}, indent=2))


if __name__ == "__main__":
    main()
