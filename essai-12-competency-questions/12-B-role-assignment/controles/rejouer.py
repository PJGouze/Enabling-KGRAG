"""Reproduce the bounded experiment. Workers isolate peak RSS per run."""
from collections import Counter, defaultdict
from dataclasses import replace
from importlib.resources import files
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from time import perf_counter

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from rdflib import URIRef, Variable

from enabling_kgrag import Catalogue, Pattern, load_kg
from enabling_kgrag.patterns.model import decode_term, rdf_term
from enabling_kgrag.templates import (
    Template, compile_template, reconstruct_template,
)
from enabling_kgrag.templates.compilation import UnsupportedCompilation
from enabling_kgrag.templates.catalogue import generate_template_catalogue
from enabling_kgrag.templates.role_assignment import POLICIES, RoleConfig, enumerate_orientations

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
A = HERE.parent / "12-A-template-model"
PATTERNS = ROOT / "essai-09-pattern-extraction/integration/catalogues"
GRAPHS = {
    "org": "essai-02-queryfy-local/upstream/org.ttl",
    "org-negatif": "essai-05-q2forge/org-jointure-negative.ttl",
    "nobel-small": "essai-08-macos-nobel/nobel/extraits/nobel-small.nt",
    "nobel": "essai-08-macos-nobel/nobel/sources/nobel.nt",
}
REFERENCES = {"org": ("ORG-personne", "ORG-role", "ORG-departement"),
              "org-negatif": ("ORG-personne", "ORG-role", "ORG-departement"),
              "nobel": ("N01", "N02", "N03", "N04", "year-category"),
              "nobel-small": ("N01", "N02", "N03", "N04", "year-category")}


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def schema_validator():
    schemas = files("enabling_kgrag.templates")
    schema = json.loads(schemas.joinpath("catalogue.schema.json").read_text())
    template = json.loads(schemas.joinpath("schema.json").read_text())
    registry = Registry().with_resource("https://enabling-kgrag.invalid/schemas/schema.json", Resource.from_contents(template))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, registry=registry)


def worker(graph, policy, mode, destination):
    protocol = read(HERE / "configurations/protocole.json")
    catalogue = Catalogue.load(PATTERNS / f"{graph}.json.gz")
    selection = None
    if mode == "references":
        selection = [read(A / "templates" / f"{name}.json")["structural_pattern_id"] for name in REFERENCES[graph]]
    config = RoleConfig(policy=policy, **protocol[mode])
    start = perf_counter()
    output = generate_template_catalogue(catalogue, selection, config, raw=mode == "references")
    output.export(destination)
    elapsed = perf_counter() - start
    print(json.dumps({"elapsed_seconds": elapsed, "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}))


def role_target(name):
    typed = Template.from_document(read(A / "templates" / f"{name}.json"))
    relational = replace(typed, pattern=replace(typed.pattern, types=()), type_provenance=())
    return typed, relational


def reference_coverage(document, catalogue, names):
    entries = {row["template"]["template_id"] for row in document["templates"]}
    config = RoleConfig(**document["configuration"])
    output = {}
    for name in names:
        typed, expected = role_target(name)
        identifier = expected.template_id
        sources = [s for s in document["sources"].values()
                   if s["identifiers"]["structural_pattern_id"] == expected.pattern.ids()["structural_pattern_id"]]
        decisions = [candidate["decision"] for s in sources for candidate in s.get("candidates", [])
                     if candidate["template_id"] == identifier]
        if identifier not in entries and not decisions:
            for source in sources:
                if "candidates" in source or source["error"]:
                    continue
                semantic_id = source["identifiers"]["semantic_pattern_id"]
                record = catalogue.inspect(semantic_id)
                pattern = catalogue.pattern(semantic_id)
                candidates = enumerate_orientations(
                    pattern, config, evidence=record["evidence"], observed=record["observed_profiles"],
                    support_status=record["validation"]["support_status"],
                    type_provenance=(f"source:{semantic_id}",) * len(pattern.types),
                    guard_provenance=(f"source:{semantic_id}",) * len(pattern.guards),
                    assignment_budget=source["statistics"]["examined"],
                )
                decisions.extend(c.decision for c in candidates["candidates"] if c.identifier == identifier)
        if identifier in entries:
            reason = "retained"
        elif decisions:
            reason = "catalogue_limit" if "selected" in decisions else decisions[0]
        elif not sources:
            reason = "source_outside_budget"
        elif (len(expected.parameter_variables) > config.max_parameters or
              not expected.parameter_variables and not config.include_global):
            reason = "parameter_policy"
        elif any(s["statistics"]["unexamined"] for s in sources):
            reason = "assignment_budget"
        else:
            reason = "source_constraints_or_invalid"
        output[name] = {
            "expected_exact": typed.template_id, "expected_relational": identifier,
            "exact_retained": typed.template_id in entries, "relational_retained": identifier in entries,
            "missing_selected_type_count": len(typed.pattern.types), "reason": reason,
        }
    return output


def distributions(document):
    per_source = Counter({key: 0 for key in document["sources"]})
    dimensions = defaultdict(Counter)
    for entry in document["templates"]:
        t = entry["template"]
        source = document["sources"][entry["source"]]
        profile = source["profiles"][t["answer_variables"][0]]
        dimensions["family"][source["family"]] += 1
        dimensions["parameter_count"][str(len(t["parameter_variables"]))] += 1
        dimensions["answer_position"][profile["position"]] += 1
        dimensions["answer_rdf_kinds"]["+".join(profile["observed_kinds"]) or "unknown"] += 1
        dimensions["answer_portability"][entry["portability"]["answer"]] += 1
        dimensions["compilation"][t["compilation_status"]] += 1
        for value in entry["portability"]["parameters"].values():
            dimensions["parameter_portability"][value] += 1
        for route in entry["routes"]:
            per_source[route["source"]] += 1
    return {name: dict(counts) for name, counts in dimensions.items()} | {
        "retained_by_source": dict(per_source), "retained_per_source_histogram": dict(Counter(per_source.values()))
    }


def feasibility(document, catalogue, kg, limit):
    if kg.metadata["graph_sha256"] != document["graph_sha256"]:
        raise ValueError("Graph fingerprint mismatch")
    records = {r["identifiers"]["semantic_pattern_id"]: r for r in catalogue.document["patterns"]}
    checks, skipped = [], Counter()
    # Prefer different motif sources to cover more than alternate roles of one motif.
    used = set()
    for entry in document["templates"]:
        if len(checks) == limit:
            break
        source = entry["source"]
        if source in used:
            continue
        template = Template.from_document(entry["template"])
        if not template.parameter_variables:
            skipped["global"] += 1
            continue
        witness = records[source]["evidence"]
        if not witness:
            skipped["no_archived_witness"] += 1
            continue
        bound = witness[0]["binding"]
        if any(str(v) not in bound or bound[str(v)]["kind"] == "bnode" for v in template.parameter_variables):
            skipped["graph_local_or_missing_parameter"] += 1
            continue
        params = {v: decode_term(bound[str(v)]) for v in template.parameter_variables}
        try:
            compiled = compile_template(template, params)
        except UnsupportedCompilation as exc:
            skipped[str(exc)] += 1
            continue
        result = reconstruct_template(kg.graph, template, params)
        direct = {tuple(row) for row in kg.graph.query(compiled.answer_query)}
        parsed = Counter(tuple(row) for row in kg.graph.query(compiled.evidence_query))
        variables = sorted(template.answer_variables + template.parameter_variables + template.existential_variables)
        expanded = Counter(tuple(row[v] for v in variables) for row, _ in result["solutions"])
        assert direct == set(result["answers"]) and parsed == expanded and result["solutions"]
        binding, proof = result["solutions"][0]
        checks.append({
            "template_id": template.template_id, "source": source,
            "parameters": {str(v): rdf_term(t) for v, t in params.items()},
            "answer_query": compiled.answer_query, "proof_query": compiled.evidence_query,
            "distinct_answers": len(direct), "proof_bindings": len(result["solutions"]),
            "example_answer": rdf_term(binding[template.answer_variables[0]]),
            "example_proof": [[rdf_term(t) for t in row] for row in proof],
            "verified": True,
        })
        used.add(source)
    return {"target": limit, "successful": len(checks), "checks": checks, "skipped_before_target": dict(skipped)}


def typed_controls(graph, catalogue):
    output = {}
    for name in REFERENCES[graph]:
        typed, _ = role_target(name)
        if not typed.pattern.types:
            continue
        catalogue.inspect(typed.pattern.ids()["structural_pattern_id"])
        result = enumerate_orientations(
            typed.pattern, RoleConfig(max_parameters=7, max_per_pattern=1024),
            type_provenance=typed.type_provenance, raw=True,
        )
        exact = any(c.identifier == typed.template_id for c in result["selected"])
        assert exact
        output[name] = {"exact_found": exact, "fixture_provenance": list(typed.type_provenance),
                        "statistics": result["statistics"], "raw": result["raw"]}
    return output


def synthetic_controls():
    x, y, z, w = map(Variable, "xyzw")
    p, q = map(URIRef, ("urn:predicate:p", "urn:predicate:q"))
    cases = {
        "symmetric": Pattern(((x, p, y), (x, p, z))),
        "asymmetric": Pattern(((x, p, y), (x, q, z))),
        "loop": Pattern(((x, p, x),)),
        "parallel": Pattern(((x, p, y), (x, q, y))),
        "multi_center": Pattern(((x, p, y), (x, q, z), (y, q, z), (z, q, w))),
    }
    resource = {"kind": "iri", "value": "urn:resource"}
    rows = [{"binding": {"x": resource, "y": {"kind": "bnode", "value": "fixture"},
                         "z": {"kind": "literal", "datatype": "http://www.w3.org/2001/XMLSchema#integer", "value": "7"}}},
            {"binding": {"x": resource, "y": resource,
                         "z": {"kind": "literal", "language": "fr", "value": "sept"}}}]
    observed = {"x": {"term": resource, "labels": [], "observed_types": ["urn:type:a", "urn:type:b"]}}
    result = {}
    for name, pattern in cases.items():
        observations = rows if name in ("symmetric", "asymmetric") else ()
        for policy in POLICIES:
            data = enumerate_orientations(pattern, RoleConfig(policy=policy, max_parameters=7),
                                          evidence=observations, observed=observed, raw=True)
            result[f"{name}:{policy}"] = {key: data[key] for key in ("statistics", "profiles", "raw")}
    return result


def main():
    protocol = read(HERE / "configurations/protocole.json")
    validator = schema_validator()
    output = {"runs": [], "graphs": {}, "explicit_type_controls": {}, "reproducibility": {}}
    save(HERE / "controles/synthetiques.json", synthetic_controls())
    examples = {}
    this = Path(__file__).resolve()
    for graph, graph_path in GRAPHS.items():
        kg = load_kg(ROOT / graph_path)
        catalogue = Catalogue.load(PATTERNS / f"{graph}.json.gz")
        output["explicit_type_controls"][graph] = typed_controls(graph, catalogue)
        output["graphs"][graph] = {"triples": kg.metadata["triples"], "sha256": kg.metadata["graph_sha256"],
                                    "pattern_records": len(catalogue.document["patterns"])}
        for policy in POLICIES:
            for mode in ("references", "main", "tight"):
                stem = f"{graph}-{policy}-{mode}"
                destination = HERE / ("controles" if mode == "references" else "catalogues") / (stem + ".json.gz")
                env = dict(os.environ, PYTHONHASHSEED=protocol["hash_seeds"][0])
                process = subprocess.run([sys.executable, str(this), graph, policy, mode, str(destination)],
                                         check=True, capture_output=True, text=True, env=env)
                import gzip
                document = json.loads(gzip.decompress(destination.read_bytes()))
                validator.validate(document)
                if (graph, policy, mode) == ("nobel-small", "exhaustive_bounded", "references"):
                    by_id = {entry["template"]["template_id"]: entry for entry in document["templates"]}
                    for name in ("N01", "N02", "N03", "N04"):
                        _, expected = role_target(name)
                        entry = by_id[expected.template_id]
                        examples[name] = {"catalogue": destination.name,
                                          "family": document["sources"][entry["source"]]["family"],
                                          **entry}
                record = {"graph": graph, "policy": policy, "mode": mode, "artifact": str(destination.relative_to(HERE)),
                          "statistics": document["statistics"], "truncation": document["truncation"],
                          "distributions": distributions(document),
                          "coverage": reference_coverage(document, catalogue, REFERENCES[graph]),
                          **json.loads(process.stdout)}
                if mode == "main":
                    record["feasibility"] = feasibility(document, catalogue, kg, protocol["feasibility_checks_per_main_run"])
                output["runs"].append(record)
                print(stem, record["statistics"]["examined"], record["statistics"]["selected"], flush=True)
        # Recheck one fully bounded output per graph with a different process seed.
        baseline = HERE / "catalogues" / f"{graph}-ranked-main.json.gz"
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            alternative = Path(temp) / "catalogue.json.gz"
            subprocess.run([sys.executable, str(this), graph, "ranked", "main", str(alternative)], check=True,
                           capture_output=True, text=True, env=dict(os.environ, PYTHONHASHSEED=protocol["hash_seeds"][1]))
            assert alternative.read_bytes() == baseline.read_bytes()
        output["reproducibility"][graph] = protocol["hash_seeds"]
    save(HERE / "resultats.json", output)
    save(HERE / "controles/exemples-automatiques.json", examples)


if __name__ == "__main__":
    if len(sys.argv) == 5:
        worker(*sys.argv[1:])
    else:
        main()
