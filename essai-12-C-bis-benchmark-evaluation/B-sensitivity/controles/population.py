"""Freeze independent candidate pools using the archived role catalogue."""

from collections import Counter, defaultdict
from dataclasses import asdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import resource
import sys
from time import perf_counter

from enabling_kgrag import load_kg
from enabling_kgrag.templates.catalogue import TemplateCatalogue
from enabling_kgrag.templates.instantiation import InstantiationConfig, instantiate_template
from enabling_kgrag.templates.model import Template
from enabling_kgrag.configuration import ValidationBudget
from enabling_kgrag.validation import Matcher

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
GRAPHS = {
    "nobel-small": "essai-08-macos-nobel/nobel/extraits/nobel-small.nt",
    "nobel": "essai-08-macos-nobel/nobel/sources/nobel.nt",
    "org": "essai-02-queryfy-local/upstream/org.ttl",
    "org-negatif": "essai-05-q2forge/org-jointure-negative.ttl",
}


def read(path):
    return json.loads(path.read_bytes())


def dump(path, value):
    raw = (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
    path.write_bytes(gzip.compress(raw, mtime=0) if path.suffix == ".gz" else raw)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def stratified(document, limit, seed):
    buckets = defaultdict(list)
    for entry in sorted(document["templates"], key=lambda e: e["template"]["template_id"]):
        template = entry["template"]
        source = document["sources"][entry["source"]]
        buckets[source["family"], len(template["parameter_variables"])].append(entry)
    rng = Random(seed)
    for key in sorted(buckets):
        rng.shuffle(buckets[key])
    chosen = []
    keys = sorted(buckets)
    while keys and len(chosen) < limit:
        rng.shuffle(keys)
        for key in keys:
            if len(chosen) == limit:
                break
            chosen.append(buckets[key].pop())
        keys = [key for key in keys if buckets[key]]
    return chosen


def disposition(row):
    if row["validation_status"] == "error":
        return "validation_error"
    if row["compilation_status"] != "supported":
        return "unsupported"
    profile = row["portability_status"]["profile"]
    if profile == "unknown":
        return "unresolved"
    if profile != "eligible":
        return row["portability_status"]["reason"]
    flags = row["completeness_status"]
    if row["validation_status"] != "verified" or any(
        flags[field] != "exact" for field in ("answers", "evidence_search", "evidence_export", "sparql_replay")
    ):
        return "unresolved"
    return "pass"


def generate(name):
    started = perf_counter()
    protocol = read(HERE / "configurations/protocole.json")
    catalogue_path = ROOT / f"essai-12-competency-questions/12-B-role-assignment/catalogues/{name}-ranked-main.json.gz"
    catalogue = TemplateCatalogue.load(catalogue_path).document
    motifs_path = ROOT / f"essai-09-pattern-extraction/integration/catalogues/{name}.json.gz"
    motifs = json.loads(gzip.decompress(motifs_path.read_bytes()))
    kg = load_kg(ROOT / GRAPHS[name])
    fingerprint = kg.metadata["graph_sha256"]
    assert fingerprint == catalogue["graph_sha256"] == motifs["kg"]["graph_sha256"]
    family_counts = Counter(p["topology"]["family"] for p in motifs["patterns"])
    weights = {
        "A": dict(family_counts),
        "B": dict.fromkeys(family_counts, 1),
        "C": {key: protocol["family_weight_C"].get(key, protocol["default_family_weight_C"])
              for key in family_counts},
    }
    dump(HERE / f"configurations/{name}-weights.json", weights)
    config = dict(protocol["configuration"])
    for key in ("discovery", "evidence"):
        config[key] = ValidationBudget(**config[key])
    config = InstantiationConfig(**config)
    selected = stratified(catalogue, protocol["template_limits"][name], protocol["population_seed"])
    matcher = Matcher(kg.graph)
    admitted, capacities, decisions = {}, [], Counter()
    topology = {p["identifiers"]["structural_pattern_id"]: p["identifiers"]["topology_id"] for p in motifs["patterns"]}
    for entry in selected:
        template = Template.from_document(entry["template"])
        family = catalogue["sources"][entry["source"]]["family"]
        run = instantiate_template(kg, template, config, matcher=matcher)
        rows = run.pop("instances")
        counts = Counter()
        for row in rows:
            reason = disposition(row)
            if reason == "pass":
                if row["instance_id"] in admitted:
                    reason = "duplicate"
                else:
                    row.update(family=family, eligible=True, topology_id=topology[row["structural_pattern_id"]])
                    admitted[row["instance_id"]] = row
            counts[reason] += 1
        decisions.update(counts)
        run.update(family=family, instances_emitted=len(rows), admission=dict(counts))
        capacities.append(run)
        if len(capacities) % 24 == 0:
            print(name, len(capacities), len(admitted), flush=True)
    root = HERE / "populations"
    pool_path = root / f"{name}.json.gz"
    capacity_path = root / f"{name}-capacites.json.gz"
    dump(pool_path, [admitted[key] for key in sorted(admitted)])
    dump(capacity_path, capacities)
    dump(root / f"{name}-metadata.json", {
        "graph": GRAPHS[name], "graph_sha256": fingerprint, "graph_file_sha256": kg.metadata["file_sha256"],
        "orientation_catalogue": str(catalogue_path.relative_to(ROOT)), "orientation_sha256": digest(catalogue_path),
        "motif_catalogue": str(motifs_path.relative_to(ROOT)), "motif_sha256": digest(motifs_path),
        "selection": [e["template"]["template_id"] for e in selected], "configuration": asdict(config),
        "population_sha256": digest(pool_path), "capacity_sha256": digest(capacity_path),
        "status": "bounded_population", "catalogue_families": dict(family_counts),
        "eligible_families": dict(Counter(row["family"] for row in admitted.values())),
        "admission": dict(decisions), "templates_with_nonexact_search": sum(
            row["formal"]["status"] != "exact" for row in capacities),
    })
    print(name, "eligible", len(admitted), "seconds", round(perf_counter() - started, 3),
          "peak_rss", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, flush=True)


if __name__ == "__main__":
    for graph in sys.argv[1:] or GRAPHS:
        generate(graph)
