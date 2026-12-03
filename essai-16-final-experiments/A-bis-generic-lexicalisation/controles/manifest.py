"""Fingerprint validated reference cohorts, lexical captures and replay outputs."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess

from rdflib import __version__ as rdflib_version

from acquire import BOUNDS
from frozen import HERE, PRIOR, ROOT


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def hashes(paths):
    return {str(path.relative_to(ROOT)): digest(path) for path in sorted(paths)}


def main():
    captures = {}
    inputs = [PRIOR / "manifest.json", PRIOR / "resultats.json", ROOT / "pyproject.toml",
              ROOT / "essai-08-macos-nobel/nobel/ontologies/nobel.rdf"]
    for source, (max_requests, max_bytes) in BOUNDS.items():
        local = HERE / "captures" / source
        capture = read(local / "capture.json")
        raw = {row["file"]: row["sha256"] for row in capture["requests"] if "file" in row}
        if len(capture["requests"]) > max_requests or capture["bytes"] > max_bytes:
            raise ValueError(f"{source} exceeded the approved bounds")
        if any(digest(local / name) != checksum for name, checksum in raw.items()):
            raise ValueError(f"{source} response bytes changed")
        captures[source] = {"approved_requests_max": max_requests, "approved_bytes_max": max_bytes,
                            "requests": len(capture["requests"]), "payload_bytes": capture["bytes"],
                            "successful": sum("triples" in row for row in capture["requests"]),
                            "capture_sha256": digest(local / "capture.json")}
        inputs.extend((PRIOR / "captures" / source).glob("*"))
    results = read(HERE / "resultats.json")
    for source in results["snapshots"]:
        folder = PRIOR / "exports" / source
        inputs.extend(folder / name for name in ("capacity.json", "result.json", "templates.json.gz"))
        inputs.append(ROOT / read(folder / "result.json")["source"])
    regression = (HERE / "outputs/regression.log").read_text()
    tests = (HERE / "outputs/tests.log").read_text()
    replay = (HERE / "outputs/reproducibility.log").read_text()
    if not all(token in regression for token in ("Ran 7 tests", "Ran 4 tests", "Ran 6 tests")) or regression.count("\nOK\n") != 3:
        raise ValueError("Incomplete regression trace")
    if "Ran 4 tests" not in tests or not tests.rstrip().endswith("OK"):
        raise ValueError("Incomplete lexical controls")
    if "byte-for-byte" not in replay:
        raise ValueError("Reproducibility check did not pass")
    artifacts = [p for p in HERE.rglob("*") if p.is_file() and p != HERE / "manifest.json"
                 and "__pycache__" not in p.parts]
    code = [ROOT / "src/enabling_kgrag/verbalisation" / filename for filename in (
        "lexical_resources.py", "lexicon.py", "semantic.py", "pipeline.py", "controlled_language.py",
    )]
    record = {
        "experiment": "16-A-bis", "date": "2026-12-03", "seed": 16,
        "base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "environment": {"python": platform.python_version(), "rdflib": rdflib_version, "os": platform.system()},
        "resource_access": "local_only", "approved_L2_acquisitions": captures,
        "frozen_reference_counts": {k: v["instances"] for k, v in results["snapshots"].items()},
        "verification": {"lexical_tests_passed": 4, "targeted_prior_tests_passed": 17,
                         "l0_formulations_reproduced": True, "replay_hash_seeds": [0, 191],
                         "generation_free_form": False},
        "input_sha256": hashes(set(inputs)), "code_sha256": hashes(code), "artifact_sha256": hashes(artifacts),
    }
    (HERE / "manifest.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
