"""Compare paired selections against a previously frozen eligible pool."""

from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
import gzip
import json
from random import Random
import resource
from statistics import mean, stdev
import sys
from time import sleep
from time import perf_counter

from enabling_kgrag import load_kg
from enabling_kgrag.evaluation import complexity, evidence, evaluate
from enabling_kgrag.evaluation.distributions import compare
from enabling_kgrag.sampling import allocate_quotas

from population import GRAPHS, HERE, ROOT, digest, dump, read


def shares(counts):
    total = sum(counts.values())
    return {key: str(Fraction(value, total)) for key, value in counts.items()}


def select(order, quotas, size, strategy):
    if strategy == "B0":
        return order[:size], None
    if strategy == "B1":
        taken, reserve = [], []
        counts = Counter()
        for row in order:
            key = row["family"]
            if counts[key] < quotas.get(key, 0):
                taken.append(row)
                counts[key] += 1
            else:
                reserve.append(row)
    else:
        groups = defaultdict(list)
        for rank, row in enumerate(order):
            groups[row["family"]].append((rank, row))
        planned = {key: min(quotas.get(key, 0), len(pool)) for key, pool in groups.items()}
        residual = sorted((rank, key) for key, pool in groups.items() for rank, _ in pool[planned[key]:])
        final_quotas = Counter(planned)
        final_quotas.update(key for _, key in residual[:size - sum(planned.values())])
        return [row for key, pool in groups.items() for _, row in pool[:final_quotas[key]]], dict(final_quotas)
    return taken + reserve[:size - len(taken)], None


def retention(capacities, pool, selected):
    dispositions = Counter()
    for cap in capacities:
        dispositions.update(cap["admission"])
    n = len(selected)
    return [
        {"kind": "expansion", "stage": "templates_to_raw_tuples", "parent_count": len(capacities),
         "child_count": sum(row["tuples_observed"] for row in capacities)},
        {"stage": "admission", "unit": "exported candidate record", "entered": sum(dispositions.values()),
         "dispositions": {"pass": 0, "unresolved": 0, "rejected": 0, **dispositions}},
        {"stage": "selection", "unit": "distinct eligible instance", "entered": len(pool),
         "dispositions": {"pass": n, "rejected": 0, "unresolved": 0, "not_selected": len(pool) - n}},
    ]


def experiment(name, protocol, metadata):
    kg = load_kg(ROOT / GRAPHS[name])
    source = HERE / f"populations/{name}.json.gz"
    capacity_source = HERE / f"populations/{name}-capacites.json.gz"
    assert digest(source) == metadata["population_sha256"]
    assert digest(capacity_source) == metadata["capacity_sha256"]
    pool = json.loads(gzip.decompress(source.read_bytes()))
    capacities = json.loads(gzip.decompress(capacity_source.read_bytes()))
    assert pool and len({row["instance_id"] for row in pool}) == len(pool), name
    assert kg.metadata["graph_sha256"] == metadata["graph_sha256"]
    weights = read(HERE / f"configurations/{name}-weights.json")
    available = Counter(row["family"] for row in pool)
    target_size = protocol["target_size"]
    sizes = {"protocol": target_size, "common": min(target_size, max(1, len(pool) // 2))}
    refs = {
        "catalogue": {"id": metadata["motif_sha256"], "kind": "catalogue", "shares": shares(weights["A"])},
        "eligible_instances": {"id": metadata["population_sha256"], "kind": "eligible_instances",
                               "shares": shares(available)},
    }
    oracle = {"version": metadata["population_sha256"], "type": "eligible_population", "field": "template_id",
              "keys": sorted({row["template_id"] for row in pool})}
    runs, costs = [], []
    for scale, requested in sizes.items():
        for target, masses in weights.items():
            quotas = allocate_quotas(masses, requested)
            for seed in protocol["paired_seeds"]:
                order = pool.copy()
                Random(seed).shuffle(order)
                selections = {}
                for strategy in ("B0", "B1", "B2"):
                    started = perf_counter()
                    size = min(requested, len(pool))
                    rows, allocation = select(order, quotas, size, strategy)
                    elapsed_selection = perf_counter() - started
                    ids = sorted(row["instance_id"] for row in rows)
                    assert len(set(ids)) == size
                    selections[strategy] = ids
                    key = f"{name}-{scale}-{target}-{strategy}-{seed}"
                    counts = Counter(row["family"] for row in rows)
                    spec = {
                        "field": "family", "target": shares(masses), "requested_quotas": quotas,
                        "capacity_by_stratum": {family: {"status": "exact", "value": available[family]}
                                                for family in set(masses) | set(available)},
                        "reference": refs["catalogue"],
                    }
                    if strategy == "B2":
                        assert counts == Counter(allocation)
                        spec["allocated"] = allocation
                    started = perf_counter()
                    report = evaluate(kg, rows, annotations={
                        "oracle": oracle, "eligibility_field": "eligible", "distribution": spec,
                        "stages": retention(capacities, pool, rows),
                    }, capacities=capacities)
                    _, _, pool_tv = compare(rows, rows, {**spec, "reference": refs["eligible_instances"]})
                    report["reference_comparison"] = {"eligible_instances": pool_tv}
                    elapsed_evaluation = perf_counter() - started
                    dump(HERE / f"selections/{key}.json.gz", ids)
                    dump(HERE / f"evaluations/{key}.json.gz", report)
                    values = report["metrics"]
                    quota = values["M15"]["value"]["produced"]
                    # Deficits infeasible within the frozen pool need not be infeasible on the graph.
                    runs.append({
                        "key": key, "graph": name, "scale": scale, "target": target, "strategy": strategy,
                        "seed": seed, "requested": requested, "size": size, "observed": dict(counts),
                        "target_shares": spec["target"], "quotas": quotas, "allocated": allocation,
                        "tv": quota["tv"]["value"], "fulfilment": quota["fulfilment"]["value"],
                        "deficits": quota["deficits"], "confirmed_within_pool": quota["confirmed_infeasible"],
                        "unresolved_within_pool": quota["unresolved_deficits"],
                        "unresolved_beyond_pool": quota["confirmed_infeasible"],
                        "tv_catalogue": values["M16"]["value"], "tv_eligible": pool_tv["value"],
                        "coverage": values["M14"]["value"]["coverage"],
                        "D1_template": values["M08"]["value"]["template"]["value"]["D1"],
                        "witness_outcomes": values["M18"]["value"]["witness_outcomes"],
                    })
                    costs.append({"key": key, "selection_seconds": elapsed_selection,
                                  "evaluation_seconds": elapsed_evaluation,
                                  "process_peak_rss": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
                assert selections["B1"] == selections["B2"]
    return runs, costs


ENDPOINTS = ("tv", "fulfilment", "tv_catalogue", "tv_eligible", "coverage", "D1_template")


def stats(values):
    return {"mean": mean(values), "sample_sd": stdev(values)}


def summarize(runs):
    groups = defaultdict(dict)
    for row in runs:
        groups[row["graph"], row["scale"], row["target"]][row["strategy"], row["seed"]] = row
    summary = {}
    for label, group in sorted(groups.items()):
        seeds = sorted({seed for _, seed in group})
        entry = {s: {m: stats([group[s, seed][m] for seed in seeds]) for m in ENDPOINTS}
                 for s in ("B0", "B1", "B2")}
        entry["paired_differences"] = {
            f"{a}-{b}": {m: {
                "by_seed": {seed: group[a, seed][m] - group[b, seed][m] for seed in seeds},
                **stats([group[a, seed][m] - group[b, seed][m] for seed in seeds]),
            } for m in ENDPOINTS}
            for a, b in (("B1", "B0"), ("B2", "B0"), ("B2", "B1"))
        }
        summary["/".join(label)] = entry
    return summary


def main():
    # Keep parsed contracts across paired replicates in this experiment process.
    # Both metrics still execute the same evaluator and RDFLib parser.
    cached_contract = lru_cache(maxsize=4096)(complexity.contract.__wrapped__)
    complexity.contract = evidence.contract = cached_contract
    protocol = read(HERE / "configurations/protocole.json")
    graphs = sys.argv[1:] or list(GRAPHS)
    metadata, runs = {}, []
    for name in graphs:
        metadata_path = HERE / f"populations/{name}-metadata.json"
        for _ in range(240):
            if metadata_path.is_file():
                break
            sleep(2)
        metadata[name] = read(metadata_path)
        samples, costs = experiment(name, protocol, metadata[name])
        dump(HERE / f"traces/{name}-costs.json", costs)
        runs.extend(samples)
        print(name, len(samples), flush=True)
    dump(HERE / "population-manifest.json", {"schema_version": "0.1.0", "snapshots": metadata})
    dump(HERE / "resultats.json", {"schema_version": "0.1.0", "runs": runs, "summary": summarize(runs)})


if __name__ == "__main__":
    main()
