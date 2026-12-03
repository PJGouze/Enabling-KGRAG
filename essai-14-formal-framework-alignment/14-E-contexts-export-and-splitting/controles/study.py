"""Reproduce the 14-E dataset from unchanged formal and linguistic archives."""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
import gzip
from hashlib import sha256
import json
import logging
from pathlib import Path
import sys
from time import perf_counter

from enabling_kgrag import load_kg
from enabling_kgrag.dataset import ContextConfig, TOPOLOGIES, audit, build_records, bundle, partition
from enabling_kgrag.sampling.capacity_composer import fingerprint
from enabling_kgrag.templates.reference import _rss_bytes

HERE = Path(__file__).resolve().parents[1]
A, C, D, B = (next(HERE.parent.glob(name)) for name in ("14-A-*", "14-C-*", "14-D-verbal*", "14-D-bis-*"))
sys.path.insert(0, str(D / "controles"))
from experiment import GRAPHS, study_inputs


def write(path, data):
    path.write_text(json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n")


def historical_archives():
    source = json.loads(gzip.decompress((C / "outputs/study.json.gz").read_bytes()))
    parents, exclusions = defaultdict(set), defaultdict(list)
    for result in source["negative_comparison"].values():
        for arm in result["rows"]:
            for candidate in arm["report"]["candidates"]:
                status = candidate["status"]
                if status == "verified_negative":
                    parents[candidate["instance_id"]].add(candidate["perturbation"]["positive_parent_id"])
                elif status != "duplicate":
                    category = {"indeterminate": "incomplete"}.get(status, "rejected")
                    exclusions[category].append({"source": "14-C", "status": status, "candidate": candidate})
    for filename, category in (("reject.jsonl", "rejected"), ("undetermined.jsonl", "undetermined")):
        for line in (D / "outputs" / filename).read_text().splitlines():
            item = json.loads(line)
            exclusions[category].append({"source": "14-D", **item})
    return parents, exclusions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--reports", type=Path, default=B / "outputs/controlled-replay.json")
    parser.add_argument("--nobel-full", type=Path, default=Path(GRAPHS["nobel-full"]))
    args = parser.parse_args()
    output = args.output
    for name in ("dataset", "outputs"):
        (output / name).mkdir(parents=True, exist_ok=True)

    # RDFLib preserves invalid lexical dates from the frozen source. Keep a count
    # without repeating identical warning tracebacks for every record validation.
    class LexicalWarnings(logging.Handler):
        count = 0

        def emit(self, record):
            self.count += 1

    warnings = LexicalWarnings()
    lexical_logger = logging.getLogger("rdflib.term")
    lexical_logger.addHandler(warnings)
    lexical_logger.propagate = False
    started = perf_counter()
    reports = json.loads(args.reports.read_bytes())
    grouped = defaultdict(dict)
    for report in reports:
        ident = report["lineage"]["instance_id"]
        if ident in grouped[report["fixture"]]:
            raise ValueError(f"Duplicate report for {ident}")
        grouped[report["fixture"]][ident] = report
    templates, groups = study_inputs()
    parents, exclusions = historical_archives()
    records, fixtures = [], {}
    config = ContextConfig(sizes=(32, 112), seed=14)
    timings = {}

    for name, source in GRAPHS.items():
        path = args.nobel_full if name == "nobel-full" else Path(source)
        before = perf_counter()
        if not path.is_file() or not grouped[name]:
            fixtures[name] = {"status": "blocked", "graph_exists": path.is_file(), "reports": len(grouped[name]),
                              "archived_instances": len(groups[name])}
            for ident, (reference, _) in groups[name].items():
                exclusions["incomplete"].append({"source": "14-D-bis", "instance_id": ident,
                                                 "reference_sha256": fingerprint(reference),
                                                 "reason": "snapshot_or_accepted_report_unavailable"})
            continue
        kg = load_kg(path)
        items = []
        for ident, report in sorted(grouped[name].items()):
            reference = groups[name][ident][0]
            template = templates[reference["template_id"]]
            items.append((template, reference, {**report, "related_parents": sorted(parents[ident])}))
        digests = [fingerprint(ref) for _, ref, _ in items]
        chunk, rejected = build_records(kg, items, config)
        replay, _ = build_records(kg, items, config)
        if chunk != replay or digests != [fingerprint(ref) for _, ref, _ in items]:
            raise ValueError("Context replay or reference immutability failed")
        for category, rows in rejected.items():
            exclusions[category].extend(rows)
        records.extend(chunk)
        fixtures[name] = {"status": "verified", "records": len(chunk), "references": len(items),
                          "snapshot": kg.metadata["graph_sha256"], "source_sha256": sha256(path.read_bytes()).hexdigest()}
        timings[name] = perf_counter() - before

    # These are experiment targets only. They are intentionally identical across policies.
    n = len(records)
    small = (n // 5) // 4 * 4
    sizes = {"train": n - 2 * small, "validation": small, "test": small}
    splits = {}
    policies = [(p, TOPOLOGIES[0], False) for p in "ABCD"]
    policies.append(("A", TOPOLOGIES[0], True))
    policies.extend(("E", topology, False) for topology in TOPOLOGIES)
    for policy, topology, robustness in policies:
        key = policy + ("-" + topology if policy == "E" else "-robustness" if robustness else "")
        configuration = dict(sizes=sizes, strategy=policy, topology=topology, linguistic_robustness=robustness, seed=14)
        exact = partition(records, **configuration)
        best = partition(records, **configuration, exact=False)
        splits[key] = {"exact": exact, "whole_component_allocation": best}
        if any(diff["forbidden"] for report in (exact, best) for diff in report["audit"]["pairs"]):
            raise ValueError("Partition audit found forbidden overlap")
    write(output / "outputs/partition-audits.json", splits)
    before = perf_counter()
    files, _ = bundle(records, exclusions, split={"sizes": sizes, "strategy": "B", "seed": 14},
                      configuration={"contexts": asdict(config), "scope": "local_snapshot_only"})
    for name, data in files.items():
        (output / "dataset" / name).write_bytes(data)
    timings["serialize_validate"] = perf_counter() - before

    labels = Counter()
    attribution = Counter()
    for row in records:
        context = row["metadata"]["context"]
        labels[(row["metadata"]["answerability"], str(context["requested"]), str(len(row["Gq"])))] += 1
        attribution.update(item["strategy"] for item in context["provenance"])
    summary = {
        "fixtures": fixtures, "requested_instances": 108, "requested_formulations": 216,
        "instances": len({r["metadata"]["instance_id"] for r in records}),
        "formulations": len({r["metadata"]["formulation_id"] for r in records}),
        "unique_questions": len({r["q"] for r in records}), "records": n,
        "context_configuration": asdict(config), "sizes_by_status": [
            {"answerability": key[0], "requested": int(key[1]), "achieved": int(key[2]), "records": count}
            for key, count in sorted(labels.items())],
        "distractor_attributions": dict(attribution),
        "archives": {k: len(v) for k, v in exclusions.items()},
        "splits": {k: {mode: {"status": rr["status"], "deficits": rr["deficits"], "unassigned": rr["unassigned"],
                              "component_sizes": rr["component_sizes"]}
                        for mode, rr in modes.items()} for k, modes in splits.items()},
        "global_collision_audit": audit({"all": records}),
        "seconds": {"total": perf_counter() - started, **timings},
        "rdflib_term_warnings": warnings.count, "process_peak_rss_bytes": _rss_bytes(), "file_bytes": {k: len(v) for k, v in files.items()},
        "input_sha256": {"linguistic_reports": sha256(args.reports.read_bytes()).hexdigest()},
    }
    write(output / "resultats.json", summary)
    print(f"{n} records; {warnings.count} RDFLib term warnings; all selected formats round-tripped.")


if __name__ == "__main__":
    main()
