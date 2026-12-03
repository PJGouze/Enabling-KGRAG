"""Re-lexicalise frozen 16-A selections without changing reference contracts."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import logging
from pathlib import Path
from time import perf_counter

from rdflib import Graph, URIRef, Variable

from acquire import BOUNDS, external
from frozen import HERE, KGS, PRIOR, ROOT, frozen
from enabling_kgrag import load_kg
from enabling_kgrag.dataset.partition import normalize
from enabling_kgrag.patterns.model import decode_term
from enabling_kgrag.sampling.capacity_composer import fingerprint
from enabling_kgrag.verbalisation.backends import ControlledBackend
from enabling_kgrag.verbalisation.lexical_resources import LexicalResource, LayeredLexicon, PrefixRoute
from enabling_kgrag.verbalisation.lexicon import Lexicon
from enabling_kgrag.verbalisation.pipeline import PipelineConfig, prepare, run_instance
from enabling_kgrag.verbalisation.semantic import contract_of, label_cache, signature

ROUTE = PrefixRoute("predicate", "http://www.wikidata.org/prop/direct/", "http://www.wikidata.org/entity/", r"P[0-9]+")
IDENTIFIERS = ((URIRef("http://purl.org/dc/terms/identifier"),),
               (URIRef("http://purl.org/spar/datacite/hasIdentifier"),
                URIRef("http://www.essepuntato.it/2010/06/literalreification/hasLiteralValue")))


def write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n")


def resource(folder, name, label):
    path = folder / "capture.json"
    if not path.is_file():
        return [], {"status": "unavailable", "responses": 0, "bytes": 0}
    manifest = json.loads(path.read_bytes())
    graph = Graph()
    successful = 0
    for response in manifest["requests"]:
        if "file" not in response or response.get("error"):
            continue
        data = (folder / response["file"]).read_bytes()
        if sha256(data).hexdigest() != response["sha256"]:
            raise ValueError(f"Capture changed: {folder}")
        for triple in external.rdf(data, response["media"]):
            graph.add(triple)
        successful += 1
    stats = {"status": "loaded" if successful else "unavailable", "responses": successful,
             "attempts": len(manifest["requests"]), "bytes": manifest["bytes"], "rdf_triples": len(graph),
             "manifest": str(path.relative_to(ROOT))}
    if not successful:
        return [], stats
    label += ":" + sha256(path.read_bytes()).hexdigest()
    return [LexicalResource(label, graph, routes=(ROUTE,) if name == "wikidata" else (),
                            identifier_paths=IDENTIFIERS if name == "opencitations" else ())], stats


def base_resources(name):
    if name != "nobel":
        return resource(PRIOR / "captures" / name, name, "16A-local-" + name)
    ontology = ROOT / "essai-08-macos-nobel/nobel/ontologies/nobel.rdf"
    digest = sha256(ontology.read_bytes()).hexdigest()
    graph = external.rdf(ontology.read_bytes(), "application/rdf+xml")
    return [LexicalResource("frozen-nobel-ontology:" + digest, graph)], {
        "status": "loaded", "responses": 0, "bytes": ontology.stat().st_size, "rdf_triples": len(graph),
    }


def coverage(entries):
    counts = defaultdict(Counter)
    identities = defaultdict(set)
    for entry in entries:
        role, source, term = entry["role"], entry["source"], entry["term"]
        identity = fingerprint(term)
        if identity in identities[role]:
            continue
        identities[role].add(identity)
        if entry["ambiguous"]:
            kind = "ambiguous"
        elif term["kind"] == "bnode" or term["kind"] == "iri" and source == "formal_fallback":
            kind = "unresolved"
        elif source in ("disambiguated_alias", "opaque_award_alias", "nobel-category-v1"):
            kind = "alias"
        elif source.startswith("derived") or source == "iri_local_name":
            kind = "derived"
        else:
            kind = "explicit"
        counts[role][kind] += 1
    return {role: {**counts[role], "total": len(identities[role]),
                   "resolved": len(identities[role]) - counts[role]["unresolved"] - counts[role]["ambiguous"]}
            for role in ("entity", "predicate", "class")}


def summarize(ids, reports, refs, contract_keys):
    entries = [e for i in ids for e in reports[i]["lexical"]]
    accepted, candidates = {}, {}
    histogram, by_alias = defaultdict(Counter), defaultdict(Counter)
    strings, surfaces = defaultdict(set), defaultdict(set)
    for i in ids:
        report = reports[i]
        ref = refs[i]
        label = ref["answerability"]
        selected = report["candidates"]
        alias = any(e["source"] in ("disambiguated_alias", "opaque_award_alias", "nobel-category-v1")
                    for e in report["lexical"])
        by_alias["alias" if alias else "no_alias"][label] += 1
        for e in report["lexical"]:
            if e["source"] != "formal_fallback":
                surfaces[e["role"], normalize(e["label"])].add(fingerprint(e["term"]))
        candidates.update((c["id"], c["text"]) for c in selected)
        for c in selected:
            if c["status"] == "accept":
                accepted[i] = True
                strings[normalize(c["text"])].add(contract_keys[i])
        for stage, include in (("selected", True), ("verbalized", bool(selected)), ("accepted", i in accepted)):
            if include:
                for key, value in (("answerability", label), ("ga_size", len(ref["answer_graph"]["triples"])),
                                   ("arity", len(ref["answer_variables"])), ("family", report["lineage"]["family_id"]),
                                   ("topology", report["lineage"]["directed_topology_id"])):
                    histogram[stage, key][str(value)] += 1

    n = len(ids)
    accepted_variants = {c["id"]: c["text"] for i in ids for c in reports[i]["candidates"] if c["status"] == "accept"}
    a = by_alias["alias"]["verified_negative"]
    b = by_alias["alias"]["positive"]
    c = by_alias["no_alias"]["verified_negative"]
    d = by_alias["no_alias"]["positive"]
    product = (a+b)*(a+c)*(b+d)*(c+d)
    return {
        "selected_instances": n, "requested_formulations": 2*n,
        "verbalized_instances": sum(bool(reports[i]["candidates"]) for i in ids),
        "accepted_instances": len(accepted), "generated_formulations": len(candidates),
        "accepted_formulations": len(accepted_variants), "accepted_unique_texts": len(set(accepted_variants.values())),
        "acceptance_rate_instances": len(accepted)/n if n else None,
        "verbalization_rate_instances": sum(bool(reports[i]["candidates"]) for i in ids)/n if n else None,
        "coverage": coverage(entries),
        "visible_surface_collisions": sum(len(values) > 1 for values in surfaces.values()),
        "distinct_contract_question_collisions": sum(len(contracts) > 1 for contracts in strings.values()),
        "alias_answerability": {key: dict(values) for key, values in by_alias.items()},
        "alias_negative_phi": (a*d-b*c) / product**0.5 if product else None,
        "lexical_sources": dict(Counter(e["source"] for e in entries)),
        "attempt_reasons": dict(Counter(a["generation"].get("reason", a["generation"]["status"])
                                         for i in ids for a in reports[i]["attempts"])),
        "controls": dict(Counter(c["status"] for i in ids for c in reports[i]["candidates"])),
        "distributions": {stage: {dim: dict(counts) for (s, dim), counts in histogram.items() if s == stage}
                          for stage in ("selected", "verbalized", "accepted")},
        "accepted_ids": sorted(accepted),
    }


def run(name, output):
    result, refs, templates, profiles = frozen(name)
    source = ROOT / result["source"]
    snapshot_file_hash = sha256(source.read_bytes()).hexdigest()
    kg = load_kg(source)
    if (snapshot_file_hash, kg.metadata["graph_sha256"]) != (result["source_sha256"], result["snapshot"]):
        raise ValueError(f"Frozen graph mismatch for {name}")
    digests = {i: fingerprint(ref) for i, ref in refs.items()}
    ga_ea = {i: fingerprint([ref["answers"], ref["answer_graph"]]) for i, ref in refs.items()}
    identifiers = {i: templates[r["template_id"]].template_id for i, r in refs.items()}
    templates_before = {key: fingerprint(templates[key].to_document()) for key in set(identifiers.values())}
    contract_keys = {i: fingerprint(signature(contract_of(templates[r["template_id"]], {
        Variable(k): decode_term(v) for k, v in r["parameters"].items()
    }), grounded=True)) for i, r in refs.items()}
    started = perf_counter()
    local, local_stats = base_resources(name)
    local_stats["load_seconds"] = perf_counter() - started
    started = perf_counter()
    if name in BOUNDS:
        remote, remote_stats = resource(HERE / "captures" / name, name, "approved-L2-" + name)
    else:
        remote, remote_stats = [], {"status": "no_new_nobel_resource", "responses": 0, "bytes": 0}
    remote_stats["load_seconds"] = perf_counter() - started

    runs = {}
    for mode, resources in (("L0", None), ("L1", local), ("L2", [*local, *remote])):
        started = perf_counter()
        lexicon = Lexicon(kg.graph) if resources is None else LayeredLexicon(kg.graph, resources=resources)
        context = label_cache(lexicon)
        index_seconds = perf_counter() - started
        started = perf_counter()
        reports = {}
        for ident, ref in refs.items():
            template = templates[ref["template_id"]]
            _, lexical, _, _ = prepare(template, ref, lexicon, context)
            output_report = run_instance(template, ref, lexicon, ControlledBackend(), PipelineConfig(seed=16),
                                         context=context)
            reports[ident] = {**output_report, "lexical": lexical}
        elapsed = perf_counter() - started
        summaries = {}
        for arm, original in result["experiments"].items():
            ids = original["selected_ids"]
            arm_metrics = summarize(ids, reports, refs, contract_keys)
            accepted = set(arm_metrics["accepted_ids"])
            distributions = []
            for group in original["distributions"]:
                buckets = []
                for bucket in group["buckets"]:
                    count = sum(all((("0" if refs[i]["answer_graph"]["triple_count"] == 0 else
                                     "1-4" if refs[i]["answer_graph"]["triple_count"] <= 4 else "5+")
                                    if dim == "ga_bin" else refs[i]["answerability"] if dim == "answerability"
                                    else profiles[i]["features"].get(dim)) == value
                                    for dim, value in bucket["where"].items()) for i in accepted)
                    buckets.append({"id": bucket["id"], "target": bucket["count"], "formal": bucket["selected"],
                                    "accepted": count, "deficit": bucket["count"] - count})
                distributions.append({"name": group["name"], "buckets": buckets})
            summaries[arm] = {**arm_metrics, "quota_comparison": distributions}
            if mode == "L0":
                counts = original["linguistic"]
                for key in ("accepted_instances", "accepted_formulations", "generated_instances"):
                    observed = arm_metrics["verbalized_instances" if key == "generated_instances" else key]
                    if observed != counts[key]:
                        raise ValueError(f"L0 differs from 16-A in {name}/{arm}/{key}")
                path = PRIOR / "exports" / name / arm / "supervision.jsonl"
                expected_ids = {json.loads(line)["metadata"]["formulation_id"] for line in path.read_text().splitlines()}
                observed_ids = {c["id"] for i in ids for c in reports[i]["candidates"] if c["status"] == "accept"}
                if expected_ids != observed_ids:
                    raise ValueError(f"L0 formulation IDs differ in {name}/{arm}")
        runs[mode] = {"all": summarize(list(refs), reports, refs, contract_keys), "arms": summaries,
                      "base_index_seconds": index_seconds, "prepare_and_run_seconds": elapsed,
                      "has_new_external_resources": mode == "L2" and bool(remote)}
        (output / "exports").mkdir(parents=True, exist_ok=True)
        write(output / "exports" / f"{name}-{mode}.json", reports)
    if (digests != {i: fingerprint(ref) for i, ref in refs.items()}
            or ga_ea != {i: fingerprint([ref["answers"], ref["answer_graph"]]) for i, ref in refs.items()}
            or templates_before != {key: fingerprint(templates[key].to_document()) for key in templates_before}
            or sha256(source.read_bytes()).hexdigest() != snapshot_file_hash
            or load_kg(kg.graph).metadata["graph_sha256"] != result["snapshot"]):
        raise ValueError("Reference, snapshot, contract, Ea or Ga mutated")
    return {"snapshot": result["snapshot"], "snapshot_file_sha256": snapshot_file_hash, "instances": len(refs),
            "reference_sha256": digests, "ea_ga_sha256": ga_ea, "template_sha256": templates_before,
            "l0_verified_against_16a": True, "local_resources": local_stats, "external_resources": remote_stats,
            "configurations": runs}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    args = parser.parse_args()
    logging.getLogger("rdflib.term").setLevel(logging.ERROR)
    results = {name: run(name, args.output) for name in KGS}
    write(args.output / "resultats.json", {"schema_version": "1.0", "seed": 16, "snapshots": results})
    for name, result in results.items():
        print(name, [(mode, data["all"]["accepted_instances"], data["all"]["accepted_formulations"])
                     for mode, data in result["configurations"].items()])
