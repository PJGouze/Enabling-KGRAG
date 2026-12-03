"""Verify retained records and summarize the restored study without rewriting it."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
NOBEL = ROOT / "essai-08-macos-nobel/nobel"
VERBALISATION = "src/enabling_kgrag/verbalisation"
LINUX_TREE = "5fadfd26827700465f7e6cda3ea81741a154b208"


def read(path):
    return json.loads(path.read_bytes())


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def records(path):
    with path.open() as stream:
        return {r["id"]: r for r in map(json.loads, stream)}


def main():
    before, after = HERE.parent / "dataset", HERE / "rejeu-14e/dataset"
    initial, new = {}, {}
    for name in ("evaluation.jsonl", "supervision.jsonl"):
        original, extended = records(before / name), records(after / name)
        if len(original) != 312 or len(extended) != 432 or any(extended.get(k) != v for k, v in original.items()):
            raise ValueError(f"{name} changes the frozen Linux records")
        initial[name], new[name] = checksum(before / name), checksum(after / name)
    manifest = read(after / "manifest.json")
    for filename, entry in manifest["files"].items():
        if checksum(after / filename) != entry["sha256"]:
            raise ValueError(f"Dataset checksum mismatch: {filename}")

    expected = read(NOBEL / "manifest.json")["ressources"]
    restored = {name: checksum(NOBEL / name) for name in (
        "sources/nobel.nt", "sources/instances-select.json", "ontologies/nobel.rdf",
    )}
    if any(expected[k]["sha256"] != value for k, value in restored.items()):
        raise ValueError("Restored input differs from original")
    reconciliation = {}
    for filename in ("controlled_language.py", "free_form.py", "lexicon.py", "semantic.py", "pipeline.py"):
        path = f"{VERBALISATION}/{filename}"
        archived = subprocess.check_output(["git", "show", f"{LINUX_TREE}:{path}"], cwd=ROOT)
        reconciliation[path] = {
            "sha256": checksum(ROOT / path), "matches_linux_tree": archived == (ROOT / path).read_bytes(),
        }
    if not all(row["matches_linux_tree"] for row in reconciliation.values()):
        raise ValueError("Replayed linguistic code differs from archived Linux code")
    prior = read(HERE / "outputs/regression-summary.json")
    supplemental = (HERE / "outputs/explorer-non-gui.log").read_text()
    late = (HERE / "outputs/14d-bis.log").read_text()
    if "Ran 2 tests" not in supplemental or "Ran 4 tests" not in late or not all(
        log.rstrip().endswith("OK") for log in (supplemental, late)
    ):
        raise ValueError("Supplemental controls were not successfully executed")
    results = {
        "original_linux_records_preserved": 312,
        "extended_records": 432,
        "dataset_sha256_before": initial, "dataset_sha256_after": new,
        "restored_input_sha256": restored, "archived_linux_tree": LINUX_TREE,
        "linguistic_code": reconciliation,
        "historical_controls": {"archive_passed": prior["archive_5563e16_passed"],
                                "current_passed": prior["current_passed"] + 2 + 4,
                                "missing_streamlit": 5, "total": 174},
        "artifacts": {
            name: checksum(HERE / name) for name in (
                "outputs/prepartition-audit.json", "outputs/restored-snapshot.json",
                "rejeu-14e/resultats.json", "rejeu-14e/dataset/manifest.json",
                "rejeu-14e/outputs/partition-audits.json",
            )
        },
        "new_dataset_controls_passed": 5,
    }
    (HERE / "resultats.json").write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
