"""Reproduce the 12-C portfolios with isolated timing and RSS."""
from collections import Counter, defaultdict
from dataclasses import replace
from importlib.resources import files
import json
from pathlib import Path
from random import Random
import resource
import subprocess
import sys
from time import perf_counter

from jsonschema import Draft202012Validator
from rdflib import Variable
from rdflib.plugins.sparql import prepareQuery
from rdflib.plugins.sparql.evaluate import evalBGP
from rdflib.plugins.sparql.sparql import QueryContext

from enabling_kgrag import Catalogue, load_kg
from enabling_kgrag.configuration import ValidationBudget
from enabling_kgrag.patterns.model import decode_term
from enabling_kgrag.templates import Template, compile_template
from enabling_kgrag.templates.catalogue import TemplateCatalogue, generate_template_catalogue
from enabling_kgrag.templates.instance_model import json_bytes
from enabling_kgrag.templates.instantiation import InstantiationConfig, instantiate_parameter, instantiate_template
from enabling_kgrag.templates.role_assignment import POLICIES, RoleConfig
from enabling_kgrag.validation import Matcher

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
EXP = HERE.parent
A = EXP / "12-A-template-model"
B = EXP / "12-B-role-assignment"
CAT = ROOT / "essai-09-pattern-extraction/integration/catalogues"
GRAPH_PATHS = {
    "org": "essai-02-queryfy-local/upstream/org.ttl",
    "org-negatif": "essai-05-q2forge/org-jointure-negative.ttl",
    "nobel-small": "essai-08-macos-nobel/nobel/extraits/nobel-small.nt",
    "nobel": "essai-08-macos-nobel/nobel/sources/nobel.nt",
}
REFS = {name: (("ORG-personne", "ORG-role", "ORG-departement") if name.startswith("org")
               else ("N01", "N02", "N03", "N04", "year-category")) for name in GRAPH_PATHS}


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    path.write_text(json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + "\n")


def config(mode):
    protocol = read(HERE / "configurations/protocole.json")
    values = protocol["common"] | protocol[mode]
    for key in ("discovery", "evidence"):
        values[key] = ValidationBudget(**values[key])
    return InstantiationConfig(**values, seed=protocol["seed"])


def named(label, relation_only=False):
    template = Template.from_document(read(A / "templates" / f"{label}.json"))
    if relation_only:
        return replace(template, pattern=replace(template.pattern, types=()), type_provenance=())
    return template


def strata(entry, document):
    template = entry["template"]
    source = document["sources"][entry["source"]]
    return (source["family"], len(template["parameter_variables"]),
            tuple(source["profiles"][template["answer_variables"][0]]["observed_kinds"]))


def choose_stratified(pairs, size, rng):
    buckets = defaultdict(list)
    for key, item in pairs:
        buckets[key].append(item)
    keys = sorted(buckets)
    rng.shuffle(keys)
    for key in keys:
        rng.shuffle(buckets[key])
    result = []
    used = set()
    while keys and len(result) < size:
        remaining = []
        for key in keys:
            if len(result) == size:
                break
            item = buckets[key].pop()
            identifier = item["template"]["template_id"]
            if identifier not in used:
                result.append(item)
                used.add(identifier)
            if buckets[key]:
                remaining.append(key)
        keys = remaining
    return result


def portfolio(graph, label):
    protocol = read(HERE / "configurations/protocole.json")
    rng = Random(protocol["seed"])
    if label == "A":
        catalogue = TemplateCatalogue.load(B / "controles" / f"{graph}-exhaustive_bounded-references.json.gz")
        entries = [catalogue.inspect(named(name, relation_only=True).template_id) for name in REFS[graph]]
        return [(name, entry, strata(entry, catalogue.document)) for name, entry in zip(REFS[graph], entries)]
    if label == "D-typed":
        return [(name, {"template": template.to_document()}, ("explicit_types", len(template.parameter_variables), ()))
                for name in REFS[graph] if (template := named(name)).pattern.types]
    if label == "B":
        catalogue = Catalogue.load(CAT / f"{graph}.json.gz")
        by_family = defaultdict(list)
        for record in catalogue.document["patterns"]:
            by_family[record["topology"]["family"]].append(record["identifiers"]["structural_pattern_id"])
        chosen = [identifier for family in sorted(by_family)
                  for identifier in rng.sample(sorted(by_family[family]), min(4, len(by_family[family])))]
        generated = generate_template_catalogue(catalogue, chosen,
                                                 RoleConfig(max_assignments=6000, max_per_pattern=24, max_templates=640))
        document, size = generated.document, protocol["stratified_size"]
    else:
        policy = label[2:]
        document = TemplateCatalogue.load(B / "catalogues" / f"{graph}-{policy}-main.json.gz").document
        size = protocol["policy_size"]
    selected = choose_stratified(((strata(entry, document), entry) for entry in document["templates"]), size, rng)
    return [(entry["template"]["template_id"], entry, strata(entry, document)) for entry in selected]


def independent_capacity(kg, template):
    projected = sorted(template.parameter_variables)
    query = compile_template(template).evidence_query
    if len(template.pattern.types) > 1:
        # RDFLib's SELECT evaluator prioritizes every constant-bearing type
        # triple, which can visit Cartesian intermediates before shared joins.
        # Use its exact BGP evaluator on the same parsed triples in join order.
        triples = prepareQuery(query).algebra.p.p.triples
        rows = list(evalBGP(QueryContext(kg.graph), triples))
        tuples = {tuple(row[v] for v in projected) for row in rows}
        return len(tuples), len(rows), "RDFLib evalBGP on parsed connected join order"
    rows = list(kg.graph.query(query))
    tuples = {tuple(row.asdict()[str(v)] for v in projected) for row in rows}
    return len(tuples), len(rows), "RDFLib SELECT"


def worker(graph, label):
    started = perf_counter()
    kg = load_kg(ROOT / GRAPH_PATHS[graph])
    assignments = portfolio(graph, label)
    matcher = Matcher(kg.graph)
    settings = config("reference" if label in {"A", "D-typed"} else "bounded")
    schema = json.loads(files("enabling_kgrag.templates").joinpath("instance.schema.json").read_text())
    validator = Draft202012Validator(schema)
    Draft202012Validator.check_schema(schema)
    capacities = []
    filename = f"{graph}-{label}"
    with (HERE / "instances" / f"{filename}.jsonl").open("wb") as stream:
        left, bytes_left = settings.max_instances, settings.max_artifact_bytes
        for name, entry, stratum in assignments[:settings.max_templates]:
            template = Template.from_document(entry["template"])
            result = instantiate_template(kg, template, settings, matcher=matcher, emit_limit=left, byte_limit=bytes_left)
            docs = result.pop("instances")
            left -= len(docs)
            bytes_left -= result["instance_payload_bytes"]
            if label in {"A", "D-typed"}:
                possible, rows, method = independent_capacity(kg, template)
                assert result["tuples_observed"] <= possible
                if result["formal"]["status"] == "exact":
                    assert result["formal"]["value"] == possible
                if result["discovery"]["exhaustive"]:
                    assert result["discovery"]["bindings_observed"] == rows
                result["independent_rdflib"] = {"tuples": possible, "bindings": rows, "method": method}
            for doc in docs:
                validator.validate(doc)
                assert doc["validation_status"] != "error", doc["error"]
                stream.write(json_bytes(doc))
            result.update({"label": name, "stratum": stratum, "instances_emitted": len(docs),
                           "fully_verified": sum(doc["validation_status"] == "verified" and
                                                 doc["completeness_status"]["evidence_export"] == "exact" for doc in docs),
                           "portable_complete_instances": sum(doc["portability_status"]["profile"] == "eligible" and
                                                 doc["completeness_status"]["evidence_export"] == "exact" for doc in docs),
                           "answers": sum(doc["answer_cardinality"] for doc in docs),
                           "bindings": sum(doc["evidence_binding_count"] for doc in docs),
                           "proofs": sum(doc["distinct_evidence_count"] for doc in docs),
                           "sizes": dict(sum((Counter(doc["proof_size_histogram"]) for doc in docs), Counter())),
                           "instance_ids": sorted({doc["instance_id"] for doc in docs}),
                           "instance_exclusions": dict(Counter(doc["portability_status"]["profile"] for doc in docs))})
            capacities.append(result)
    save(HERE / "capacites" / f"{filename}.json", capacities)
    return {"graph": graph, "portfolio": label, "selected": len(assignments), "examined": len(capacities),
            "graph_sha256": kg.metadata["graph_sha256"], "elapsed_seconds": perf_counter() - started,
            "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "capacity_file": f"capacites/{filename}.json", "instances_file": f"instances/{filename}.jsonl"}


def frozen_controls():
    archived = read(A / "resultats.json")["executions"]
    graphs = {name: load_kg(ROOT / path) for name, path in GRAPH_PATHS.items()}
    complete = InstantiationConfig(evidence=ValidationBudget(bindings=512, states=32000), max_evidence_bindings=512)
    outputs = []
    for record in archived:
        label, name = record["case"], record["graph"]
        t = named(label)
        params = {Variable(k): decode_term(v) for k, v in record["parameters"].items()}
        doc = instantiate_parameter(graphs[name], t, params, complete)
        assert sorted(doc["answers"], key=lambda row: json.dumps(row, sort_keys=True)) == sorted(
            (row[0] for row in record["answers"]), key=lambda row: json.dumps(row, sort_keys=True))
        assert doc["validation_status"] == ("verified" if record["answers"] else "no_solution")
        canonical_rows = lambda rows: frozenset(json.dumps(row, sort_keys=True) for row in rows)
        reference_proofs = {canonical_rows(p["triples"]) for p in record["proofs"]}
        observed = {canonical_rows(proof) for group in doc["evidence_by_answer"] for proof in group["proofs"]}
        assert reference_proofs == observed
        if t.pattern.types and label in REFS[name]:
            relational = instantiate_parameter(graphs[name], named(label, True), params, complete)
            assert relational["validation_status"] == "verified"
            assert {len(proof) for group in relational["evidence_by_answer"] for proof in group["proofs"]} == {len(t.pattern.triples)}
            outputs.append({"case": label, "graph": name, "kind": "relational_control", "instance": relational})
        outputs.append({"case": label, "graph": name, "kind": "frozen_reference", "instance": doc})
    aliases = [r["instance"] for r in outputs if r["case"].startswith("C-N-alias")]
    assert len(aliases) == 2 and aliases[0]["instance_id"] != aliases[1]["instance_id"]
    assert {item["answers"][0]["value"] for item in aliases} == {"Cornforth", "Hopfield"}
    yr = next(r["instance"] for r in outputs if r["case"] == "year-category")
    assert any(v["value"].endswith("resource/category/Chemistry") for v in yr["parameters"].values())
    n04 = next(r["instance"] for r in outputs if r["case"] == "N04" and r["kind"] == "frozen_reference")
    assert any(term["value"].endswith("terms/Chemistry") for group in n04["evidence_by_answer"]
               for bind in group["bindings"] for term in bind["values"].values())
    external = (A / "requetes/C-ORG-jointure.externe.rq").read_text()
    assert len(list(graphs["org-negatif"].graph.query(external))) == 1
    from enabling_kgrag.evidence.reconstruction import FragmentNonPrisEnCharge, reconstruire
    try:
        reconstruire(graphs["org-negatif"].graph, external)
    except FragmentNonPrisEnCharge:
        pass
    else:
        raise AssertionError("FILTER should remain out of scope")
    for label in ("ORG-personne", "N04", "C-N-alias-247"):
        doc = next(r["instance"] for r in outputs if r["case"] == label and r["kind"] == "frozen_reference")
        for projection in ("answer", "evidence"):
            (HERE / "requetes" / f"{label}-{projection}.rq").write_text(doc[f"{projection}_query"])
        save(HERE / "preuves" / f"{label}.json", doc["evidence_by_answer"])
    save(HERE / "controles/references-12a-09d.json", outputs)
    return len(outputs)


def sampling_comparison():
    kg = load_kg(ROOT / GRAPH_PATHS["org"])
    settings = replace(config("reference"), max_instances_per_template=2)
    documents = {}
    for label in REFS["org"]:
        t = named(label, True)
        for strategy in ("deterministic", "sample_distinct"):
            result = instantiate_template(kg, t, replace(settings, strategy=strategy))
            assert result["selection_population"] == "exact"
            documents[f"{label}:{strategy}"] = {
                "formal": result["formal"], "parameters": [doc["parameters"] for doc in result["instances"]]}
    save(HERE / "controles/echantillonnage.json", documents)


def summarize(records):
    results = {}
    for scope, subset in (
        ("global", [r for r in records if not r["parameter_variables"]]),
        ("parameterized", [r for r in records if r["parameter_variables"]]),
    ):
        if not subset:
            continue
        result = {key: sum(row[key] for row in subset) for key in (
            "tuples_observed", "instances_emitted", "fully_verified", "portable_complete_instances",
            "answers", "bindings", "proofs", "excluded_by_instance_limit", "excluded_by_byte_limit",
        )}
        result.update(templates=len(subset),
                      formal_statuses=dict(Counter(row["formal"]["status"] for row in subset)),
                      portable_statuses=dict(Counter(row["portable"]["status"] for row in subset)),
                      confirmed_portable_tuples=sum(row["portable"]["observed_lower_bound"] for row in subset),
                      distinct_emitted_ids=len({identifier for row in subset for identifier in row["instance_ids"]}),
                      proof_sizes=dict(sum((Counter(row["sizes"]) for row in subset), Counter())),
                      portability_reasons=dict(sum((Counter(row["portability_reasons"]) for row in subset), Counter())),
                      discovery_stops=dict(Counter(row["discovery"]["stop_reason"] or "exhausted" for row in subset)))
        results[scope] = result
    return results


def main():
    all_runs = []
    for graph in GRAPH_PATHS:
        for label in ("A", "B", *("C-" + policy for policy in POLICIES), "D-typed"):
            process = subprocess.run([sys.executable, __file__, graph, label], check=True,
                                     capture_output=True, text=True, timeout=90)
            info = json.loads(process.stdout)
            print(graph, label, info["examined"], flush=True)
            info["by_parameter_scope"] = summarize(read(HERE / info["capacity_file"]))
            all_runs.append(info)
    for name in GRAPH_PATHS:
        generated = [json.loads(line) for line in (HERE / "instances" / f"{name}-A.jsonl").read_text().splitlines()]
        example = next(doc for doc in generated if doc["validation_status"] == "verified"
                       and doc["completeness_status"]["evidence_export"] == "exact")
        save(HERE / "instances" / f"{name}-exemple-automatique.json", example)
        save(HERE / "preuves" / f"{name}-exemple-automatique.json", example["evidence_by_answer"])
        for projection in ("answer", "evidence"):
            (HERE / "requetes" / f"{name}-exemple-automatique-{projection}.rq").write_text(example[f"{projection}_query"])
    controls = frozen_controls()
    sampling_comparison()
    save(HERE / "resultats.json", {"runs": all_runs, "frozen_and_relational_controls": controls,
                                    "external_filter_on_org_negative": "one RDFLib solution, unsupported historically"})


if __name__ == "__main__":
    if len(sys.argv) == 3:
        print(json.dumps(worker(*sys.argv[1:])))
    else:
        main()
