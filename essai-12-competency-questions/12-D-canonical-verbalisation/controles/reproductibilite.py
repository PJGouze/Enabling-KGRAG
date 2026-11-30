"""Check a fresh process against all versioned pilot outputs."""

from hashlib import sha256
from pathlib import Path
import os
import subprocess
import sys

from rejouer import HERE


def checksums():
    fixed = [HERE / "resultats.json", HERE / "annotation-humaine.csv"]
    for group in ("frames", "questions"):
        fixed.extend((HERE / group).glob("*.json"))
    fixed.extend((HERE / "traces").glob("lexicalisation-*.json"))
    fixed.extend(HERE / "controles" / name for name in ("references.json", "ambiguite.json", "entrees.json"))
    return {path.relative_to(HERE): sha256(path.read_bytes()).hexdigest() for path in fixed}


if __name__ == "__main__":
    before = checksums()
    subprocess.run([sys.executable, str(Path(__file__).with_name("rejouer.py"))],
                   env={**os.environ, "PYTHONHASHSEED": "102"}, check=True)
    after = checksums()
    assert before == after, [str(path) for path in before if before[path] != after.get(path)]
    print(f"{len(before)} artefacts reproduits octet pour octet avec PYTHONHASHSEED=102.")
