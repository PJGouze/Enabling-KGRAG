"""Evaluate all archived 12-C portfolios locally."""

from collections import Counter
from hashlib import sha256
import gzip
from importlib.metadata import version
import platform
import json

from inventorier import ARCHIVE, GRAPHS, HERE, PORTFOLIOS, ROOT, inventory
from enabling_kgrag import load_kg
from enabling_kgrag.evaluation import evaluate, load_instances
from enabling_kgrag.evaluation.process import archive_retention


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def run():
    archived = inventory()
    reference_path = ARCHIVE / "controles/references-12a-09d.json"
    references = json.loads(reference_path.read_text())
    reference_digest = sha256(reference_path.read_bytes()).hexdigest()
    inputs = {"reference_sha256": reference_digest, "graphs": {}}
    reports = {}
    for name, path in GRAPHS.items():
        kg = load_kg(ROOT / path)
        catalog_path = ROOT / f"essai-09-pattern-extraction/integration/catalogues/{name}.json.gz"
        with gzip.open(catalog_path, "rt", encoding="utf-8") as stream:
            catalogue = json.load(stream)
        if catalogue["kg"]["graph_sha256"] != kg.metadata["graph_sha256"]:
            raise ValueError(f"Catalogue fingerprint mismatch: {name}")
        topology = {p["identifiers"]["structural_pattern_id"]: p["identifiers"]["topology_id"]
                    for p in catalogue["patterns"]}
        oracle_graph = "org" if name == "org-negatif" else name
        oracle = sorted({r["instance"]["template_id"] for r in references if r["graph"] == oracle_graph})
        annotations = {
            "oracle": {"field": "template_id", "keys": oracle, "type": "targeted_reference_contracts",
                       "version": reference_digest, "source_graph": oracle_graph},
            "eligibility_field": "portable_admissible",
            "distribution": {"field": "portfolio_stratum"},
        }
        # Report actual producer strata only where all annotations can be joined.
        capacities, records, portfolio_reports = [], [], {}
        for portfolio in PORTFOLIOS:
            relative = f"capacites/{name}-{portfolio}.json"
            data = (ARCHIVE / relative).read_bytes()
            cap = json.loads(data)
            strata = {identity: json.dumps(item["stratum"], separators=(",", ":"))
                      for item in cap for identity in item["instance_ids"]}
            rows = load_instances(ARCHIVE / f"instances/{name}-{portfolio}.jsonl")
            for row in rows:
                row["topology_id"] = topology.get(row["structural_pattern_id"])
                profile = row["portability_status"]["profile"]
                if profile != "unknown":
                    row["portable_admissible"] = profile == "eligible"
                if row["instance_id"] in strata:
                    row["portfolio_stratum"] = strata[row["instance_id"]]
            capacities.extend(cap)
            records.extend(rows)
            portfolio_reports[portfolio] = evaluate(kg, rows, annotations={**annotations, "stages": archive_retention(cap)}, capacities=cap)
        conflicts = Counter()
        observed = {}
        for row in records:
            identity, stratum = row["instance_id"], row.get("portfolio_stratum")
            if identity in observed and observed[identity] != stratum:
                conflicts[identity] += 1
            observed[identity] = stratum
        union_annotations = annotations if not conflicts else {
            **annotations, "distribution": None, "conflicting_strata": sorted(conflicts),
        }
        reports[name] = {"union": evaluate(kg, records, annotations=union_annotations, capacities=capacities),
                         "portfolios": portfolio_reports}
        inputs["graphs"][name] = {
            **archived["graphs"][name],
            "source_sha256": kg.metadata["file_sha256"],
            "catalogue_sha256": sha256(catalog_path.read_bytes()).hexdigest(),
            "capacity_sha256": {portfolio: sha256(
                (ARCHIVE / f"capacites/{name}-{portfolio}.json").read_bytes()).hexdigest()
                for portfolio in PORTFOLIOS},
        }
    save(HERE / "resultats.json", {"schema_version": "0.1.0", "graphs": reports})
    save(HERE / "manifest.json", {"schema_version": "0.1.0", "inputs": inputs,
                                 "specification_sha256": {name: sha256((ROOT / "docs/benchmark-evaluation" / name).read_bytes()).hexdigest()
                                                         for name in ("RELATED-WORK.md", "METRICS.md",
                                                                      "GENERATION-PARAMETERS.md", "PARAMETER-METRIC-MATRIX.md",
                                                                      "EXPERIMENTAL-PROTOCOL.md")},
                                 "environment": {"python": platform.python_version(), "rdflib": version("rdflib"),
                                                 "platform": platform.system(), "machine": platform.machine()},
                                 "artifacts_sha256": {
                                     name: sha256((HERE / name).read_bytes()).hexdigest()
                                     for name in ("resultats.json", "metric-registry.json",
                                                  "controles/inventaire-12c.json", "controles/references.json")
                                 }})
    for name, report in reports.items():
        print(name, report["union"]["dataset"], flush=True)


if __name__ == "__main__":
    run()
