"""Inventory frozen 12-C inputs without interpreting benchmark metrics."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
ARCHIVE = ROOT / "essai-12-competency-questions/12-C-instantiation"
GRAPHS = {
    "org": "essai-02-queryfy-local/upstream/org.ttl",
    "org-negatif": "essai-05-q2forge/org-jointure-negative.ttl",
    "nobel-small": "essai-08-macos-nobel/nobel/extraits/nobel-small.nt",
    "nobel": "essai-08-macos-nobel/nobel/sources/nobel.nt",
}
PORTFOLIOS = ("A", "B", "C-anchored", "C-exhaustive_bounded", "C-ranked", "D-typed")


def inventory():
    frozen = json.loads((ARCHIVE / "manifest.json").read_text())
    graphs = {}
    for name, path in GRAPHS.items():
        occurrences = defaultdict(list)
        portfolios = {}
        fingerprints = set()
        for portfolio in PORTFOLIOS:
            relative = f"instances/{name}-{portfolio}.jsonl"
            data = (ARCHIVE / relative).read_bytes()
            digest = sha256(data).hexdigest()
            if digest != frozen["artifact_sha256"][relative]:
                raise ValueError(f"Archive checksum mismatch: {relative}")
            records = [json.loads(line) for line in data.splitlines()]
            for row in records:
                occurrences[row["instance_id"]].append(row)
                fingerprints.add(row["graph_fingerprint"])
            portfolios[portfolio] = {
                "records": len(records),
                "sha256": digest,
            }
        if len(fingerprints) != 1:
            raise ValueError(f"Expected a single archive graph fingerprint for {name}")
        graphs[name] = {
            "graph_path": path,
            "source_file_present": (ROOT / path).is_file(),
            "archived_graph_fingerprint": next(iter(fingerprints)),
            "portfolios": portfolios,
            "archived_records": sum(map(len, occurrences.values())),
            "distinct_archive_instance_ids": len(occurrences),
            "completeness_statuses_by_instance_id": {
                field: dict(Counter(
                    "|".join(sorted({row["completeness_status"].get(field, "missing") for row in rows}))
                    for rows in occurrences.values()
                ))
                for field in ("answers", "evidence_search", "evidence_export", "sparql_replay")
            },
        }
    return {"schema_version": "0.1.0", "kind": "archive_inventory", "graphs": graphs}


if __name__ == "__main__":
    print(json.dumps(inventory(), ensure_ascii=False, indent=2, sort_keys=True))
