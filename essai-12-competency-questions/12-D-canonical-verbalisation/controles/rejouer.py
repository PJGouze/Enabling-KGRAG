"""Replay 12-C frozen references and sample 60 answer-blind pilot items."""

from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
from random import Random

from enabling_kgrag.sampling.capacity_composer import admission
from enabling_kgrag.templates.model import Template
from enabling_kgrag.verbalisation import Grounding, verbalise
from enabling_kgrag.verbalisation.cli import lexical_inputs

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
C = HERE.parent / "12-C-instantiation"
A = HERE.parent / "12-A-template-model"
BIS = ROOT / "essai-12-C-bis-benchmark-evaluation"
GRAPHS = {
    "org": "essai-02-queryfy-local/upstream/org.ttl",
    "org-negatif": "essai-05-q2forge/org-jointure-negative.ttl",
    "nobel-small": "essai-08-macos-nobel/nobel/extraits/nobel-small.nt",
    "nobel": "essai-08-macos-nobel/nobel/sources/nobel.nt",
}
ONTOLOGIES = {
    "org": "essai-06-q2forge-ontology/ontologies/org.ttl",
    "nobel": "essai-08-macos-nobel/nobel/ontologies/nobel.rdf",
}
SEED = 12
PILOT_SIZE = 60


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def write(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def portable_inputs():
    inputs = []
    for name in GRAPHS:
        for portfolio in ("A", "B", "C-anchored", "C-exhaustive_bounded", "C-ranked", "D-typed"):
            path = C / f"instances/{name}-{portfolio}.jsonl"
            inputs.append((name, "12-C", path, [json.loads(line) for line in path.read_bytes().splitlines()]))
    for name in GRAPHS:
        path = BIS / f"B-sensitivity/populations/{name}.json.gz"
        inputs.append((name, "bis-B", path, read(path)))
    for path in sorted((BIS / "C-capacity-aware-composer/populations").glob("*-*-*.json.gz")):
        if path.name != "nobel-template-scope.json.gz":
            inputs.append(("nobel", "bis-C", path, read(path)["pool"]))
    return inputs


def answer_stratum(record):
    count = record["answer_cardinality"]
    return "empty" if count == 0 else "single" if count == 1 else "multiple"


def pilot(inputs, families):
    indexed = {}
    for graph, origin, source, records in inputs:
        for row in records:
            if admission(row) != "pass":
                continue
            identity = (row["graph_fingerprint"], row["instance_id"])
            family = row.get("family") or families[graph].get(row["structural_pattern_id"])
            if family is None:
                raise ValueError(f"Family not archived for {identity}")
            scope = "parameterized" if row["parameters"] else "global"
            case = {"graph": graph, "family": family, "orientation": scope, "origin": origin,
                    "source": str(source.relative_to(ROOT)), "answer_count_stratum": answer_stratum(row)}
            if identity not in indexed:
                indexed[identity] = (Grounding.from_instance(row), case)
    buckets = defaultdict(list)
    for identity, (grounding, case) in sorted(indexed.items()):
        buckets[case["family"], case["graph"], case["orientation"], case["origin"]].append((grounding, case))
    rng = Random(SEED)
    for items in buckets.values():
        rng.shuffle(items)
    observations = []
    # Seed the pilot with one randomly chosen stratum per available family.
    for family in sorted({key[0] for key in buckets}):
        key = rng.choice(sorted(key for key in buckets if key[0] == family))
        observations.append(buckets[key].pop())
    while len(observations) < PILOT_SIZE:
        active = sorted(key for key, rows in buckets.items() if rows)
        if not active:
            break
        rng.shuffle(active)
        for key in active:
            observations.append(buckets[key].pop())
            if len(observations) == PILOT_SIZE:
                break
    return observations, len(indexed)


def metric_counts(rows, field):
    groups = defaultdict(Counter)
    for row in rows:
        groups[row[field]][row["status"]] += 1
    total = len(rows)
    generated = sum(row["status"] == "generated" for row in rows)
    return {key: {"before": sum(values.values()), "after": values["generated"], "statuses": dict(values),
                  "retention": values["generated"] / sum(values.values()),
                  "share_before": sum(values.values()) / total,
                  "share_after": values["generated"] / generated if generated else None}
            for key, values in sorted(groups.items())}


def summary(rows):
    counts = Counter(row["status"] for row in rows)
    duplicates = defaultdict(list)
    obligations = Counter()
    for row in rows:
        if row["question"]:
            label = " ".join(row["question"].casefold().split())
            duplicates[row["graph"], label].append(row["instance_id"])
        if row["frame"]:
            obligations["frame_items"] += 1
            obligations["frame_obligations"] += len(row["frame"]["obligations"])
            obligations["realised_obligations"] += len(row["realisation"])
    collisions = [{"graph": graph, "question_key": text, "instance_ids": sorted(set(ids))}
                  for (graph, text), ids in sorted(duplicates.items()) if len(set(ids)) > 1]
    return {"items": len(rows), "statuses": counts, "generation_rate": counts["generated"] / len(rows),
            "frame_counts": obligations, "without_frame": len(rows) - obligations["frame_items"], "collisions": collisions,
            "by_family": metric_counts(rows, "family"), "by_template": metric_counts(rows, "template_id"),
            "by_source": metric_counts(rows, "origin"), "by_orientation": metric_counts(rows, "orientation"),
            "by_answer_count": metric_counts(rows, "answer_count_stratum"),
            "failures_by_reason": Counter(row["reason"] for row in rows if row["reason"]),
            "family_distribution_tv": (0.5 * sum(abs(item["share_before"] - item["share_after"])
                                                  for item in metric_counts(rows, "family").values())
                                       if counts["generated"] else None),
            "lexical_sources": Counter(label["source"] for row in rows for label in row["lexical_trace"])}


def project(rows, fields):
    return [{field: row[field] for field in fields} for row in rows]


def save_group(group, rows):
    ids = ("graph", "instance_id", "template_id", "family", "orientation", "origin", "source", "answer_count_stratum")
    write(HERE / f"frames/{group}.json", project(rows, (*ids, "frame")))
    write(HERE / f"questions/{group}.json", project(rows, (
        *ids, "question", "formal_description", "status", "reason", "realisation", "linguistic_validation",
    )))
    write(HERE / f"traces/lexicalisation-{group}.json", project(rows, (*ids, "lexical_trace")))


def main():
    family_maps, lexicons, graph_hashes = {}, {}, {}
    data_inputs = set()
    for name, graph in GRAPHS.items():
        ontology = ONTOLOGIES["org" if name.startswith("org") else "nobel"]
        graph_hashes[name], lexicons[name] = lexical_inputs(ROOT / graph, ROOT / ontology)
        catalogue = ROOT / f"essai-09-pattern-extraction/integration/catalogues/{name}.json.gz"
        family_maps[name] = {item["identifiers"]["structural_pattern_id"]: item["topology"]["family"]
                             for item in read(catalogue)["patterns"]}
        data_inputs.update((ROOT / graph, ROOT / ontology, catalogue))
    observations = portable_inputs()
    data_inputs.update(source for _, _, source, _ in observations)
    sampled, population_size = pilot(observations, family_maps)
    rows = []
    for grounding, meta in sampled:
        assert grounding.graph_fingerprint == graph_hashes[meta["graph"]]
        rows.append({**meta, **verbalise(grounding, lexicons[meta["graph"]])})
    save_group("pilot", rows)
    controls = []
    reference = C / "controles/references-12a-09d.json"
    data_inputs.add(reference)
    for record in read(reference):
        graph, frozen = record["graph"], record["instance"]
        grounding = Grounding.from_instance(frozen)
        template_path = A / f"templates/{record['case']}.json"
        native = Template.from_document(read(template_path)) if template_path.exists() else None
        if native is not None and native.template_id != grounding.template_id:
            native = None
        if native:
            data_inputs.add(template_path)
        assert grounding.graph_fingerprint == graph_hashes[graph]
        result = verbalise(grounding, lexicons[graph], template=native)
        meta = {"graph": graph, "family": family_maps[graph].get(frozen["structural_pattern_id"], "reference"),
                "orientation": "parameterized" if grounding.parameters else "global", "origin": record["kind"],
                "source": str(reference.relative_to(ROOT)), "case": record["case"],
                "answer_count_stratum": answer_stratum(frozen)}
        controls.append({**meta, **result})
    save_group("references", controls)
    write(HERE / "controles/references.json", project(controls, (
        "case", "graph", "origin", "instance_id", "status", "reason", "question",
    )))
    shared_aliases = {name: lexicons[name].collisions("John") for name in ("nobel-small", "nobel")}
    write(HERE / "controles/ambiguite.json", {"surface": "John", "rdf_iris": shared_aliases})
    report = {"schema_version": "0.1.0", "seed": SEED, "requested_pilot_size": PILOT_SIZE,
              "eligible_deduplicated_population": population_size, "pilot": summary(rows), "references": summary(controls),
              "human_validation": "not_evaluated"}
    write(HERE / "resultats.json", report)
    with (HERE / "annotation-humaine.csv").open("w", encoding="utf-8", newline="") as stream:
        columns = ["graph", "instance_id", "template_id", "family", "question", "reviewer", "naturalness_1_to_5",
                   "semantic_fidelity", "projection", "parameters", "types", "joint_bindings", "notes"]
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            if row["status"] == "generated":
                for reviewer in ("A", "B"):
                    writer.writerow({**row, "reviewer": reviewer})
    data_inputs.update((ROOT / "docs/benchmark-evaluation/METRICS.md",
                        ROOT / "essai-09-pattern-extraction/revont/COMPTE-RENDU.md"))
    write(HERE / "controles/entrees.json", {"graph_fingerprints": graph_hashes,
          "sha256": {str(path.relative_to(ROOT)): sha256(path.read_bytes()).hexdigest() for path in sorted(data_inputs)}})
    print("Pilot", len(rows), dict(report["pilot"]["statuses"]), "references", len(controls),
          dict(report["references"]["statuses"]), flush=True)


if __name__ == "__main__":
    main()
