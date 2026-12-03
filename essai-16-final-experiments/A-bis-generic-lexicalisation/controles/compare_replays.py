"""Verify matching lexical artifacts and timing-independent summaries."""
import json
from pathlib import Path
import sys


def normalized(path):
    result = json.loads((path / "resultats.json").read_bytes())
    for snap in result["snapshots"].values():
        snap["local_resources"].pop("load_seconds")
        snap["external_resources"].pop("load_seconds")
        for arm in snap["configurations"].values():
            arm.pop("base_index_seconds")
            arm.pop("prepare_and_run_seconds")
    return result


if __name__ == "__main__":
    a, b = map(Path, sys.argv[1:])
    assert normalized(a) == normalized(b)
    files = list((a / "exports").glob("*.json"))
    assert len(files) == 9
    for report in files:
        assert report.read_bytes() == (b / "exports" / report.name).read_bytes(), report.name
    print("All nine lexical reports match byte-for-byte across hash seeds 0 and 191; aggregate measures match excluding timing.")
