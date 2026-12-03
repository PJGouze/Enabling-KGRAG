"""Consolidate common generation runs and verify raw and export fingerprints."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess

from rdflib import __version__ as rdflib_version

from run import CONTEXT, DISCOVERY, EXTRACTION, NEGATIVE, PROFILE, REFERENCE, ROLES, SEED, asdict, objectives

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
LABELS = ("nobel", "wikidata", "opencitations")


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n")


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def hashes(paths):
    return {str(path.relative_to(ROOT)): checksum(path) for path in sorted(paths)}


def main():
    by_snapshot = {}
    acquisition = {}
    all_files = []
    for label in LABELS:
        output = HERE / "exports" / label
        result = read(output / "result.json")
        source = ROOT / result["source"]
        if checksum(source) != result["source_sha256"]:
            raise ValueError(f"{label} snapshot changed")
        originals = {"kind": "local_frozen_snapshot", "fresh_bytes": 0}
        if label != "nobel":
            capture = HERE / "captures" / label
            document = read(capture / "capture.json")
            for row in document["requests"]:
                if "file" in row and checksum(capture / row["file"]) != row["sha256"]:
                    raise ValueError("Raw capture changed")
            originals = {"kind": "approved_bounded_official_capture", "fresh_bytes": document["bytes"],
                         "requests": len(document["requests"]), "interruption": document["interruption"],
                         "capture_manifest_sha256": checksum(capture / "capture.json")}
            all_files.extend(capture.glob("*"))
        acquisition[label] = originals
        identities, questions, formulations = set(), set(), set()
        for bundle_manifest in output.glob("*/manifest.json"):
            for name, metadata in read(bundle_manifest)["files"].items():
                if checksum(bundle_manifest.parent / name) != metadata["sha256"]:
                    raise ValueError(f"Dataset file changed: {name}")
            if bundle_manifest.parent.name == "integration-only":
                continue
            with (bundle_manifest.parent / "supervision.jsonl").open() as stream:
                for line in stream:
                    row = json.loads(line)
                    identities.add(row["metadata"]["instance_id"])
                    formulations.add(row["metadata"]["formulation_id"])
                    questions.add(row["q"])
        result["unique_across_composition_arms"] = {"instances": len(identities), "formulations": len(formulations),
                                                    "exact_questions": len(questions)}
        by_snapshot[label] = result
        all_files.append(source)
    controls = {
        aggregation: asdict(configuration) for aggregation, configuration in (
            ("extraction", EXTRACTION), ("roles", ROLES), ("discovery", DISCOVERY), ("references", REFERENCE),
            ("profile", PROFILE), ("negative", NEGATIVE), ("context", CONTEXT),
        )
    }
    write(HERE / "resultats.json", {"snapshots": by_snapshot, "acquisition": acquisition,
                                  "objectives": objectives(), "configuration": controls, "seed": SEED})
    outputs = [p for p in HERE.rglob("*") if p.is_file() and p.name != "manifest.json"
               and "__pycache__" not in p.parts and "captures" not in p.relative_to(HERE).parts]
    inputs = [ROOT / "pyproject.toml", ROOT / "poetry.lock", ROOT / "essai-08-macos-nobel/nobel/manifest.json"]
    write(HERE / "manifest.json", {
        "experiment": "16-A", "date": "2026-12-03", "seed": SEED,
        "base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "environment": {"python": platform.python_version(), "rdflib": rdflib_version, "os": platform.system()},
        "engine_changes": [], "dataset_access": "local_only",
        "acquisition_approval": {"wikidata_bytes_max": 24 * 1024**2, "opencitations_bytes_max": 12 * 1024**2,
                                 "requests_per_source_max": 48, "triplets_per_extract_max": 4000,
                                 "wikidata": "approved", "opencitations": "approved"},
        "input_sha256": hashes(set(inputs + all_files)), "deliverable_sha256": hashes(outputs),
        "bundle_manifest_sha256": hashes(HERE.glob("exports/*/*/manifest.json")),
    })


if __name__ == "__main__":
    main()
