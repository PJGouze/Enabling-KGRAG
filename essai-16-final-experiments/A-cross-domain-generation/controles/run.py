"""Common local generation study. This driver does not access the network."""
import argparse
from collections import Counter, defaultdict, deque
from contextlib import contextmanager
from dataclasses import asdict
from hashlib import sha256
import json
import logging
from pathlib import Path
from time import perf_counter

from rdflib import RDF, BNode, URIRef

from enabling_kgrag import ExtractionConfig, ValidationBudget, extract_patterns, load_kg
from enabling_kgrag.catalogue import pattern_from_view
from enabling_kgrag.dataset import ContextConfig, build_records, bundle
from enabling_kgrag.sampling.capacity_profiles import ProfileConfig, profile_catalogue, template_features
from enabling_kgrag.sampling.controlled_composer import compose_verified
from enabling_kgrag.templates import Template
from enabling_kgrag.templates.catalogue import generate_template_catalogue
from enabling_kgrag.templates.instantiation import InstantiationConfig
from enabling_kgrag.templates.negatives import NegativePolicy
from enabling_kgrag.templates.reference import ReferenceBudget, _rss_bytes
from enabling_kgrag.templates.role_assignment import RoleConfig
from enabling_kgrag.verbalisation.backends import ControlledBackend
from enabling_kgrag.verbalisation.lexicon import Lexicon
from enabling_kgrag.verbalisation.pipeline import PipelineConfig, run_instance
from enabling_kgrag.verbalisation.semantic import label_cache

HERE = Path(__file__).resolve().parents[1]
SEED = 16
EXTRACTION = ExtractionConfig(max_arcs=3, max_variables=4, max_centers=600, per_signature_width=64,
                              per_star_width=192, star_width=3, per_composition_family=36,
                              discovery_operations=18_000, seed=SEED)
ROLES = RoleConfig(multivariable=True, max_patterns=48, max_assignments=3500, max_templates=240, max_parameters=2)
DISCOVERY = InstantiationConfig(discovery=ValidationBudget(bindings=500, states=12_000), max_tuples=72, seed=SEED)
REFERENCE = ReferenceBudget(search=ValidationBudget(bindings=1600, states=22_000), max_answers=1200,
                            max_graph_triples=4000, max_retained_bindings=8, max_oracle_bindings=1600)
PROFILE = ProfileConfig(max_positive_references=10, max_negative_parents=3, seed=SEED)
NEGATIVE = NegativePolicy(max_candidates_per_parent=8, max_candidates=24, seed=SEED)
CONTEXT = ContextConfig(sizes=(24, 64), seed=SEED)


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def buckets(dimension, specification, name):
    return {"name": name, "buckets": [{"id": key, "where": {dimension: key}, "count": n} for key, n in specification]}


def objectives():
    structural = buckets("family_id", [(f"family-v1-{kind}", 4) for kind in ("direct", "chain", "star")], "structure")
    evidence = buckets("ga_bin", [("0", 2), ("1-4", 6), ("5+", 4)], "evidence_size")
    answerability = buckets("answerability", [("positive", 10), ("verified_negative", 2)], "answerability")
    return {
        label: {"target": 12, "seed": SEED, "ga_upper_bounds": [4], "formulations_per_instance": 2,
                "distributions": distributions}
        for label, distributions in (("structure", [structural]), ("ga_size", [evidence]),
                                      ("multidimensional", [structural, evidence, answerability]))
    }


@contextmanager
def stage(name, costs):
    started = perf_counter()
    before = _rss_bytes()
    try:
        yield
    finally:
        costs[name] = {"seconds": perf_counter() - started, "process_peak_rss_bytes": _rss_bytes(),
                       "new_rss_high_water_bytes": _rss_bytes() - before}


def inventory(graph):
    entities = {t for s, _, o in graph for t in (s, o) if isinstance(t, (URIRef, BNode))}
    return {"triples": len(graph), "entities": len(entities), "predicates": len(set(graph.predicates())),
            "rdf_type_classes": len(set(graph.objects(None, RDF.type))),
            "literal_objects": len({o for _, _, o in graph if not isinstance(o, (URIRef, BNode))}),
            "explicit_type_triples": sum(1 for _ in graph.triples((None, RDF.type, None)))}


def choose_templates(templates):
    queues = defaultdict(deque)
    for entry in templates.document["templates"]:
        template = Template.from_document(entry["template"])
        features = template_features(template)
        queues[(features["family_id"], len(template.parameter_variables))].append(template.template_id)
    chosen = []
    active = sorted(queues, key=lambda key: (-key[1], key[0]))
    while active and len(chosen) < 24:
        for key in active[:]:
            if len(chosen) == 24:
                break
            chosen.append(queues[key].popleft())
            if not queues[key]:
                active.remove(key)
    return chosen


def profile_summary(report):
    result = []
    ga = Counter()
    seen = set()
    costs = Counter()
    for profile in report["profiles"]:
        for row in profile["records"]:
            ref = row["instance"]
            if ref["instance_id"] not in seen:
                ga[(ref["answerability"], ref["answer_graph"]["triple_count"])] += 1
                seen.add(ref["instance_id"])
                costs.update({k: v for k, v in ref.get("costs", {}).items() if k.endswith("_seconds")})
        keys = ("template_id", "features", "positive_formal", "negative_formal", "positive_portable",
                "negative_portable", "verified_references", "population_complete", "histograms", "exclusions", "discovery")
        result.append({k: profile[k] for k in keys})
    return {"profiles": result, "verified_instances": len(seen),
            "verified_reference_cost_seconds": dict(costs),
            "capacity_statuses_by_template": {
                kind: dict(Counter(profile[kind]["status"] for profile in result))
                for kind in ("positive_formal", "negative_formal", "verified_references")
            },
            "ga_distribution": {kind: {str(n): count for (label, n), count in sorted(ga.items()) if label == kind}
                                for kind in ("positive", "verified_negative")}}


def release(kg, selection, template_docs, lexical, context):
    items = []
    accepted = []
    counts = Counter()
    blockers, alias_sources = Counter(), Counter()
    for row in selection:
        # Profiling telemetry stays in capacity.json, outside the scientific reference digest.
        ref = {key: data for key, data in row["instance"].items() if key != "costs"}
        template = template_docs[ref["template_id"]]
        report = run_instance(template, ref, lexical, ControlledBackend(), PipelineConfig(seed=SEED), context=context)
        items.append((template, ref, report))
        counts.update(a["generation"].get("reason", a["generation"]["status"]) for a in report["attempts"])
        accepted.extend((ref, c) for c in report["candidates"] if c["status"] == "accept")
        for entry in report["lexical_context"]:
            alias_sources[entry["source"]] += 1
            kind = entry["term"]["kind"]
            if entry["ambiguous"] or kind == "bnode" or kind == "iri" and entry["source"] == "formal_fallback":
                reason = "ambiguous" if entry["ambiguous"] else "formal_only"
                blockers[f'{entry["role"]}/{kind}/{reason}'] += 1
    linguistic = {"requested_instances": len(selection), "requested_formulations": 2 * len(selection),
                  "generated_instances": sum(bool(r["candidates"]) for _, _, r in items),
                  "generated_formulations": sum(len(r["candidates"]) for _, _, r in items),
                  "accepted_instances": len({ref["instance_id"] for ref, _ in accepted}),
                  "accepted_formulations": len(accepted),
                  "distinct_exact_questions": len({c["text"] for _, c in accepted}),
                  "generation_statuses": dict(counts),
                  "lexical_sources": dict(alias_sources), "blocking_lexical_entries": dict(blockers),
                  "accepted_by_answerability": dict(Counter({kind: len({
                      ref["instance_id"] for ref, _ in accepted if ref["answerability"] == kind
                  }) for kind in ("positive", "verified_negative")}))}
    return items, linguistic


def accepted_distribution(distributions, picked, records):
    accepted = {r["metadata"]["instance_id"] for r in records}
    selections = [entry["features"] for entry in picked if entry["instance"]["instance_id"] in accepted]
    return [{
        "name": group["name"],
        "buckets": [{
            "id": b["id"], "target": b["count"],
            "accepted": sum(all(features.get(k) == v for k, v in b["where"].items()) for features in selections),
        } for b in group["buckets"]],
    } for group in distributions]


def run(source, output, label):
    costs = {}
    output.mkdir(parents=True, exist_ok=True)
    with stage("ingestion_and_inventory", costs):
        kg = load_kg(source)
        structure = inventory(kg.graph)
    with stage("semantic_pattern_extraction", costs):
        catalogue = extract_patterns(kg, EXTRACTION)
    with stage("topology_classification", costs):
        motifs = catalogue.document["patterns"]
        topology = [pattern_from_view(row["graph"]).topology_ids() for row in motifs]
        diversity = {key: len({row[key] for row in topology})
                     for key in ("directed_topology_id", "undirected_topology_id", "family_id")}
        diversity["semantic_motifs"] = len({row["identifiers"]["semantic_pattern_id"] for row in motifs})
        families = dict(Counter(row["family_id"] for row in topology))
    with stage("template_generation", costs):
        catalogue_templates = generate_template_catalogue(catalogue, config=ROLES, typing_kg=kg)
        selected_templates = choose_templates(catalogue_templates)
        docs = {key: Template.from_document(catalogue_templates.inspect(key)["template"]) for key in selected_templates}
    catalogue.export(output / "patterns.json.gz")
    catalogue_templates.export(output / "templates.json.gz")
    with stage("capacity_instantiation_and_exhaustive_Ga", costs):
        population = profile_catalogue(kg, catalogue_templates, selected_templates, PROFILE, DISCOVERY,
                                       REFERENCE, negative_policy=NEGATIVE, measure=True)
        profiles = profile_summary(population)
    write(output / "capacity.json", population)
    with stage("public_lexicon", costs):
        lexicon = Lexicon(kg.graph)
        context = label_cache(lexicon)

    experiments = {}
    for key, configuration in objectives().items():
        with stage(key + "/controlled_composition", costs):
            composition = compose_verified([population], configuration)
        picked = composition["selected"]
        report = {name: composition[name] for name in ("allocation_status", "feasibility", "within_verified_pool",
                                                       "solver_states", "population_complete", "available_instances",
                                                       "distributions", "selected_ids")}
        if not picked:
            report["downstream_status"] = "not_run_quota_unfilled"
            experiments[key] = report
            continue
        with stage(key + "/verbalisation", costs):
            items, linguistic = release(kg, picked, docs, lexicon, context)
        with stage(key + "/Gq_and_export", costs):
            records, exclusions = build_records(kg, items, CONTEXT, REFERENCE)
            files, _ = bundle(records, exclusions, configuration={"contexts": asdict(CONTEXT), "arm": key})
            destination = output / key
            destination.mkdir(exist_ok=True)
            for filename, payload in files.items():
                (destination / filename).write_bytes(payload)
        report.update(linguistic=linguistic, exported_records=len(records), export_bytes=sum(map(len, files.values())),
                      downstream_status="exported" if records else "no_linguistic_survivor",
                      accepted_distribution=accepted_distribution(composition["distributions"], picked, records),
                      accepted_ga_histogram=dict(Counter(str(len(row["Ga"])) for row in {
                          r["metadata"]["instance_id"]: r for r in records}.values())))
        experiments[key] = report

    # A separate, predeclared integration check exercises the stages even if all quotas are infeasible.
    pool = {entry["instance"]["instance_id"]: entry for p in population["profiles"] for entry in p["records"]}
    witness = [{"instance": pool[key]["instance"]} for key in sorted(pool)[:6]]
    with stage("integration_control/verbalisation", costs):
        items, linguistic = release(kg, witness, docs, lexicon, context)
    with stage("integration_control/Gq_and_export", costs):
        records, exclusions = build_records(kg, items, CONTEXT, REFERENCE)
        files, _ = bundle(records, exclusions, configuration={"contexts": asdict(CONTEXT), "arm": "integration_only"})
        destination = output / "integration-only"
        destination.mkdir(exist_ok=True)
        for filename, payload in files.items():
            (destination / filename).write_bytes(payload)
    return {"label": label, "source": str(source), "source_sha256": sha256(source.read_bytes()).hexdigest(),
            "snapshot": kg.metadata["graph_sha256"], "inventory": structure, "diversity": diversity, "families": families,
            "extraction_statistics": catalogue.document["statistics"],
            "templates": len(catalogue_templates.document["templates"]), "profiled_templates": len(selected_templates),
            "capacity": profiles, "experiments": experiments, "costs": costs,
            "integration_control": {"linguistic": linguistic, "exported_records": len(records)},
            "human": {"individual_edits": 0, "human_annotations": 0, "minutes_logged": None}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "exports")
    args = parser.parse_args()
    logging.getLogger("rdflib.term").setLevel(logging.ERROR)
    result = run(args.source, args.output / args.label, args.label)
    write(args.output / args.label / "result.json", result)
    print(json.dumps({key: result[key] for key in ("label", "inventory", "templates", "integration_control")}, indent=2))


if __name__ == "__main__":
    main()
