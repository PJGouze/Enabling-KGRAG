"""Frozen-scope paired Nobel experiment."""

from collections import Counter
from fractions import Fraction
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import resource
from time import perf_counter

from enabling_kgrag import Catalogue, load_kg
from enabling_kgrag.evaluation import complexity, evidence
from enabling_kgrag.evaluation.coverage import coverage
from enabling_kgrag.sampling import allocate_quotas
from enabling_kgrag.sampling.capacity_composer import compose, evaluate_composition, fingerprint
from enabling_kgrag.templates.catalogue import TemplateCatalogue, generate_template_catalogue
from enabling_kgrag.templates.role_assignment import RoleConfig

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
B = HERE.parent / "B-sensitivity"
ROLE = ROOT / "essai-12-competency-questions/12-B-role-assignment/catalogues"
CAT = ROOT / "essai-09-pattern-extraction/integration/catalogues/nobel.json.gz"
KG = ROOT / "essai-08-macos-nobel/nobel/sources/nobel.nt"


def read(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


def write(path, value):
    raw = (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
    path.write_bytes(gzip.compress(raw, mtime=0) if path.suffix == ".gz" else raw)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def freeze(motifs, protocol):
    records = sorted(motifs.document["patterns"], key=lambda p: (
        p["identifiers"]["structural_pattern_id"], p["identifiers"]["semantic_pattern_id"]))
    old = read(B / "populations/nobel-metadata.json")
    diagnostics = {}
    for path in sorted(ROLE.glob("nobel-*.json.gz")):
        document = read(path)
        diagnostics[path.name] = {
            "source_families": Counter(row["family"] for row in document["sources"].values()),
            "template_families": Counter(document["sources"][entry["source"]]["family"]
                                         for entry in document["templates"]),
            "statistics": document["statistics"], "configuration": document["configuration"],
            "truncation": document["truncation"],
        }
    rng = Random(protocol["freeze_seed"])
    scopes, definitions = {}, {}
    families = sorted({p["topology"]["family"] for p in records})
    for family in families:
        frame = [p["identifiers"]["semantic_pattern_id"] for p in records if p["topology"]["family"] == family]
        chosen = rng.sample(sorted(set(frame)), min(protocol["motifs_per_family"], len(set(frame))))
        definitions[family] = {"source_records": len(frame), "first_position": next(
            i for i, p in enumerate(records, 1) if p["topology"]["family"] == family), "sampled_motifs": chosen}
        rules = RoleConfig(policy="ranked", max_patterns=protocol["motifs_per_family"],
                           max_assignments=4096, max_per_pattern=4, max_parameters=3, max_templates=32)
        doc = generate_template_catalogue(motifs, chosen, rules).document
        scopes[family] = doc
        definitions[family]["template_count"] = len(doc["templates"])
    base = next(iter(scopes.values()))
    combined = {**base, "sources": {}, "templates": [], "statistics": {}, "truncation": {},
                "configuration": base["configuration"], "family_runs": definitions}
    seen = set()
    for doc in scopes.values():
        combined["sources"].update(doc["sources"])
        for entry in doc["templates"]:
            key = entry["template"]["template_id"]
            if key not in seen:
                combined["templates"].append(entry)
                seen.add(key)
    write(HERE / "populations/nobel-template-scope.json.gz", combined)
    write(HERE / "controles/diagnostic.json", {
        "catalogues": diagnostics, "families": definitions, "bis_b_budget": old["configuration"],
        "bis_b_traversed": Counter(row["family"] for row in read(B / "populations/nobel-capacites.json.gz")),
        "bis_b_admission": old["admission"], "bis_b_eligible": old["eligible_families"],
    })
    return TemplateCatalogue(combined)


def main():
    cached = lru_cache(maxsize=8192)(complexity.contract.__wrapped__)
    complexity.contract = evidence.contract = cached
    protocol = read(HERE / "configurations/protocole.json")
    kg, motifs = load_kg(KG), Catalogue.load(CAT)
    templates = freeze(motifs, protocol)
    old_pool = read(B / "populations/nobel.json.gz")
    old_runs = read(B / "populations/nobel-capacites.json.gz")
    keys = sorted({row["template_id"] for row in old_pool} |
                  {entry["template"]["template_id"] for entry in templates.document["templates"]})
    oracle = {"version": fingerprint(keys), "type": "catalogue", "field": "template_id", "keys": keys}
    weights = read(B / "configurations/nobel-weights.json")
    reference = {"id": digest(CAT), "kind": "catalogue", "shares": {
        key: str(Fraction(value, sum(weights["A"].values()))) for key, value in weights["A"].items()}}
    write(HERE / "configurations/univers.json", oracle)
    write(HERE / "configurations/reference.json", reference)
    old_counts = Counter(row["family"] for row in old_pool)
    old_own = {"version": digest(B / "populations/nobel.json.gz"), "type": "eligible_population",
               "field": "template_id", "keys": sorted({row["template_id"] for row in old_pool})}
    history = read(B / "resultats.json")["runs"]
    imported = {row["instance_id"]: row for row in old_pool}
    results, costs = {}, {}
    for target, family_weights in weights.items():
        quotas = allocate_quotas(family_weights, protocol["target"])
        total = sum(family_weights.values())
        shares = {family: str(Fraction(amount, total)) for family, amount in family_weights.items()}
        for seed in protocol["paired_seeds"]:
            historical = next(row for row in history if row["graph"] == "nobel" and row["scale"] == "protocol"
                              and row["target"] == target and row["strategy"] == "B2" and row["seed"] == seed)
            ids = read(B / f"selections/{historical['key']}.json.gz")
            old_selected = [imported[key] for key in ids]
            identifier = f"{target}-{seed}-historical"
            bounds = {family: {"status": "lower_bound" if n else "unknown", "observed": n}
                      for family in family_weights for n in [old_counts[family]]}
            report = evaluate_composition(kg, old_selected, old_pool, old_runs, shares, quotas, bounds,
                                          historical["allocated"], oracle, reference)
            write(HERE / f"evaluations/{identifier}.json.gz", report)
            results[identifier] = extract(report, old_counts, len(old_runs), coverage(old_pool, oracle),
                                          coverage(old_selected, old_own), quotas)
            for policy in ("unguided", "deficit"):
                identifier = f"{target}-{seed}-{policy}"
                conf = {"schema_version": "0.1.0", "policy": policy, "seed": seed, "target": protocol["target"],
                        "family_weights": family_weights, "budget": protocol["budget"]}
                write(HERE / f"configurations/{identifier}.json", conf)
                started = perf_counter()
                result = compose(kg, motifs, templates, conf, oracle=oracle, reference=reference)
                costs[identifier] = {"seconds": perf_counter() - started,
                                     "process_peak_rss": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
                report = result.pop("evaluation")
                write(HERE / f"evaluations/{identifier}.json.gz", report)
                write(HERE / f"populations/{identifier}.json.gz", result)
                results[identifier] = extract(report, Counter(row["family"] for row in result["pool"]),
                                              len(result["traversals"]), coverage(result["pool"], oracle),
                                              result["coverage_own"], quotas)
                results[identifier]["capacity"] = result["capacity"]
            print(target, seed, results[f"{target}-{seed}-unguided"]["size"],
                  results[f"{target}-{seed}-deficit"]["size"], flush=True)
    write(HERE / "resultats.json", {"schema_version": "0.1.0", "runs": results})
    write(HERE / "traces/costs.json", costs)


def extract(report, counts, traversed, population_coverage, own_coverage, quotas):
    m = report["metrics"]
    return {
        "capacity_observed": {key: counts.get(key, 0) for key in quotas}, "traversed": traversed,
        "size": report["dataset"]["distinct_instances"], "common_coverage": m["M14"],
        "population_common_coverage": population_coverage, "own_coverage": own_coverage,
        "diversity": m["M08"]["value"]["template"], "quota": m["M15"]["value"]["produced"],
        "reference": m["M16"], "evidence": m["M18"]["value"]["witness_outcomes"],
        "indecidable_evidence": m["M18"]["value"]["unassessed"],
    }


if __name__ == "__main__":
    main()
