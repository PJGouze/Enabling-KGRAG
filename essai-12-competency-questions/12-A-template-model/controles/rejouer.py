"""Build explicit D09/12-A fixtures and replay local reference BGPs."""
from collections import Counter
from dataclasses import replace
from pathlib import Path
import json

from jsonschema import Draft202012Validator
from rdflib import BNode, Literal, RDF, URIRef, Variable

from enabling_kgrag import Catalogue, Pattern, load_kg
from enabling_kgrag.evidence.reconstruction import FragmentNonPrisEnCharge, reconstruire
from enabling_kgrag.patterns.canonicalization import canonical
from enabling_kgrag.patterns.model import rdf_term
from enabling_kgrag.sampling import validate_plan
from enabling_kgrag.templates import (
    Template, compile_template, reconstruct_template, semantic_obligations, validate_template,
)

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
INTEGRATION = ROOT / "essai-09-pattern-extraction/integration"
NOBEL = ROOT / "essai-08-macos-nobel/reconstruction-nobel"
ORG = ROOT / "essai-05-q2forge"
D09 = ROOT / "essai-09-pattern-extraction/revont/entrees/cas.json"
CATALOGUES = INTEGRATION / "catalogues"
EX = "https://abc.def/ghi/"
N = "http://data.nobelprize.org/terms/"
CHEMISTRY_AWARD = URIRef("http://data.nobelprize.org/resource/category/Chemistry")
CHEMISTRY_PRIZE = URIRef(N + "Chemistry")
GRAPH_FILES = {
    "org": "essai-02-queryfy-local/upstream/org.ttl",
    "org-negatif": "essai-05-q2forge/org-jointure-negative.ttl",
    "nobel-small": "essai-08-macos-nobel/nobel/extraits/nobel-small.nt",
    "nobel": "essai-08-macos-nobel/nobel/sources/nobel.nt",
}


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n")


def historical_term(term):
    kind, value = term["type"], term["value"]
    if kind == "literal":
        return Literal(value, datatype=term.get("datatype"), lang=term.get("xml:lang"), normalize=False)
    return {"uri": URIRef, "bnode": BNode, "variable": Variable}[kind](value)


def binding_doc(binding):
    return {str(k): rdf_term(v) for k, v in sorted(binding.items())}


def rows_doc(rows):
    return sorted([[rdf_term(t) for t in row] for row in rows], key=lambda row: json.dumps(row, sort_keys=True))


def proof_doc(solutions):
    docs = [{"binding": binding_doc(binding), "triples": rows_doc(proof)} for binding, proof in solutions]
    return sorted(docs, key=lambda row: json.dumps(row, sort_keys=True))


def relative(path):
    return path.relative_to(ROOT).as_posix()


def make_template(pattern, answer, parameters, existentials, reference, graph_key=None, source_id=None):
    return Template(
        pattern, (Variable(answer),), tuple(map(Variable, parameters)), tuple(map(Variable, existentials)),
        type_provenance=tuple(relative(reference) for _ in pattern.types),
        provenance={"assignment": "manual_fixture", "reference": relative(reference),
                    "catalogue": graph_key, "catalogue_structural_id": source_id},
    )


def align_catalogue_pattern(source, reference):
    """Use the real catalogued arcs in the archived query variable namespace."""
    left, source_names = canonical(source.triples, with_mapping=True)
    right, reference_names = canonical(reference.triples, with_mapping=True)
    assert left == right and not source.types and not source.guards
    reference_variables = {c: variable for variable, c in reference_names.items()}
    renames = {variable: reference_variables[c] for variable, c in source_names.items()}
    return Pattern(tuple(tuple(renames.get(term, term) for term in row) for row in source.triples))


def main():
    graphs = {key: load_kg(ROOT / source) for key, source in GRAPH_FILES.items()}
    catalogues = {key: Catalogue.load(CATALOGUES / f"{key}.json.gz") for key in graphs}
    archived = read(INTEGRATION / "resultats.json")["graphs"]
    schema = read(ROOT / "src/enabling_kgrag/templates/schema.json")
    Draft202012Validator.check_schema(schema)
    schema_validator = Draft202012Validator(schema)
    records = []
    templates = {}

    def test_case(label, graph_key, template, params, source=None, reference=None, frozen=None):
        identifier = template.template_id
        first = label not in templates
        current = templates.setdefault(label, template)
        assert current.template_id == identifier
        if source is not None:
            assert validate_template(template, source)["source_pattern"] == "compatible"
        if first:
            document = template.to_document()
            schema_validator.validate(document)
            assert Template.from_document(document).to_document() == document
            save(HERE / "templates" / f"{label}.json", document)
        graph = graphs[graph_key].graph
        compiled = compile_template(template, params)
        answer_rows = [tuple(row) for row in graph.query(compiled.answer_query)]
        proof_rows = Counter(tuple(row) for row in graph.query(compiled.evidence_query))
        result = reconstruct_template(graph, template, params)
        assert set(answer_rows) == set(result["answers"])
        evidence_projection = sorted(template.answer_variables + template.parameter_variables + template.existential_variables)
        assert proof_rows == Counter(tuple(bind[v] for v in evidence_projection) for bind, _ in result["solutions"])
        proof_set = {frozenset(proof) for _, proof in result["solutions"]}
        comparisons = {"rdflib_answer_projection": True, "rdflib_evidence_projection": True}
        if reference:
            historical = reconstruire(graph, reference.read_text())
            expected = {frozenset(proof) for _, proof in historical["solutions"]}
            historical_answers = {tuple(row[v] for v in template.answer_variables)
                                  for row, _ in historical["solutions"]}
            assert proof_set == expected and set(result["answers"]) == historical_answers
            comparisons["historical_rq"] = relative(reference)
        if frozen:
            assert proof_set == {frozenset(tuple(map(historical_term, row)) for row in case["preuve_attendue"])
                                 for case in frozen["cas"]}
            comparisons["historical_frozen_proofs"] = True
        for kind, query in (("reponse", compiled.answer_query), ("preuve", compiled.evidence_query)):
            (HERE / "requetes" / f"{label}.{kind}.rq").write_text(query)
        records.append({
            "case": label, "template_id": identifier, "graph": graph_key,
            "graph_sha256": graphs[graph_key].metadata["graph_sha256"], "parameters": binding_doc(params),
            "answers": rows_doc(result["answers"]), "answer_binding_status": result["answer_binding_status"],
            "answer_rows_before_deduplication": len(answer_rows), "evidence_bindings": len(result["solutions"]),
            "proof_sizes": sorted(len(proof) for _, proof in result["solutions"]),
            "witness_status": "verified" if result["solutions"] else "no_solution",
            "proofs": proof_doc(result["solutions"]), "comparisons": comparisons,
        })
        return result

    org_rq = ORG / "requetes/reference.rq"
    org_reference = reconstruire(graphs["org"].graph, org_rq.read_text())
    assert len(org_reference["solutions"]) == 1
    assignment, proofs = org_reference["solutions"][0]
    assert len(proofs) == 4
    org_rows = tuple(org_reference["motifs"])
    org_pattern = Pattern(tuple(t for t in org_rows if t[1] != RDF.type),
                          tuple(t for t in org_rows if t[1] == RDF.type))
    org_id = archived["org"]["references"]["ORG"]["id"]
    assert org_pattern.ids()["structural_pattern_id"] == org_id
    org_catalogue = catalogues["org"].pattern(org_id)
    org_source = align_catalogue_pattern(org_catalogue, org_pattern)
    org_pattern = replace(org_source, types=org_pattern.types)
    org_templates = {}
    for answer in ("personne", "role", "departement"):
        params = tuple(v for v in ("personne", "role", "departement") if v != answer)
        template = make_template(org_pattern, answer, params, ("affectation",), org_rq, "org", org_id)
        org_templates[answer] = template
        binding = {Variable(v): assignment[Variable(v)] for v in params}
        result = test_case("ORG-" + answer, "org", template, binding, org_source,
                           org_rq if answer == "personne" else None)
        assert result["answers"] == [(assignment[Variable(answer)],)]
        assert {frozenset(p) for _, p in result["solutions"]} == {frozenset(proofs)}
    assert len({t.template_id for t in org_templates.values()}) == 3

    nobel_fixtures = (
        ("N01", "directe", "laureat", ("prix",), ()),
        ("N02", "chaine", "laureat", ("prix",), ("attribution",)),
        ("N03", "etoile", "annee", ("prix",), ("attribution", "categorie")),
        ("N04", "conjonction", "laureat", ("prix",), ("annee", "attribution", "categorie")),
        ("year-category", "contraintes", "laureat", ("annee", "categorie"), ("attribution",)),
    )
    for label, stem, answer, params, exists in nobel_fixtures:
        reference = NOBEL / "requetes" / f"{stem}.rq"
        frozen = read(NOBEL / "references" / f"{stem}.json")
        rows = tuple(tuple(map(historical_term, row)) for row in frozen["motif"])
        selected = Pattern(tuple(t for t in rows if t[1] != RDF.type), tuple(t for t in rows if t[1] == RDF.type))
        archived_binding = {Variable(v): historical_term(frozen["cas"][0]["liaisons"][v]) for v in params}
        structural_id = selected.ids()["structural_pattern_id"]
        for graph_key in ("nobel-small", "nobel"):
            assert archived[graph_key]["references"][label]["id"] == structural_id
            actual = catalogues[graph_key].pattern(structural_id)
            source = align_catalogue_pattern(actual, selected)
            template = make_template(replace(source, types=selected.types), answer, params, exists, reference, "nobel-small", structural_id)
            result = test_case(label, graph_key, template, archived_binding, source, reference, frozen)
            if label == "N03":
                assert result["answers"] == [(Literal(2014),)] and len(result["solutions"]) == 3
            if label in {"N01", "N02", "N04", "year-category"}:
                assert len(result["answers"]) == 3
            if label in {"N03", "N04", "year-category"}:
                categories = {row[Variable("categorie")] for row, _ in result["solutions"]}
                assert categories == {CHEMISTRY_AWARD if label == "year-category" else CHEMISTRY_PRIZE}

    controls = discrimination(test_case, templates, graphs, assignment)
    for label, template in templates.items():
        save(HERE / "controles" / f"{label}.obligations.json", semantic_obligations(template))
    plan_paths = sorted((ROOT / "essai-11-dataset-composer/plans").glob("*.json"))
    plan_schema = Draft202012Validator(read(ROOT / "src/enabling_kgrag/sampling/schema.json"))
    checked = []
    for path in plan_paths:
        graph_key = next(key for key in sorted(graphs, key=len, reverse=True) if path.name.startswith(key + "-"))
        plan = read(path)
        assert plan["templates"] == []
        plan_schema.validate(plan)
        validate_plan(catalogues[graph_key], plan)
        mutated = {**plan, "templates": [{"template_id": templates["ORG-personne"].template_id}]}
        assert not plan_schema.is_valid(mutated)
        try:
            validate_plan(catalogues[graph_key], mutated)
        except ValueError:
            pass
        else:
            raise AssertionError("Plans 0.1 must reserve templates as an empty array")
        checked.append(path.name)
    assert len(checked) == 16
    save(HERE / "resultats.json", {
        "graphes": {key: {"path": GRAPH_FILES[key], "sha256": kg.metadata["graph_sha256"],
                        "file_sha256": kg.metadata["file_sha256"]}
                    for key, kg in graphs.items()},
        "executions": records, "discrimination_09-D": controls, "plans_historiques_valides": checked,
        "plan_template_field": "reserved-empty-array",
        "linguistic_feasibility": "not_evaluated",
    })


def discrimination(test_case, templates, graphs, assignment):
    from rdflib.util import from_n3

    cases = {item["id"]: item for item in read(D09)}
    org_template = templates["ORG-personne"]
    yc = templates["year-category"]
    cases_09d = relative(D09)
    department = Variable("departement")
    role = Variable("role")

    def reduced(template, case_id, removed, graph_key, params):
        pred = URIRef(removed)
        pattern = replace(template.pattern, triples=tuple(row for row in template.pattern.triples if row[1] != pred))
        doc = cases[case_id]
        assert pred not in {from_n3(row[1]) for row in doc["triplets_motif"]}
        variant = replace(template, pattern=pattern, parameter_variables=tuple(params),
                          provenance={"reference": cases_09d, "case": case_id})
        assert variant.template_id != template.template_id
        test_case(case_id, graph_key, variant, params)
        return variant.template_id

    branch = reduced(org_template, "C-ORG-branche", "http://www.w3.org/ns/org#role",
                     "org", {department: assignment[department]})
    year_params = {Variable("annee"): Literal(2014)}
    cat_params = {Variable("categorie"): CHEMISTRY_AWARD}
    no_cat = reduced(yc, "C-N-categorie", N + "category", "nobel-small", year_params)
    no_year = reduced(yc, "C-N-annee", N + "year", "nobel-small", cat_params)
    same_binding = {v: assignment[v] for v in (role, department)}
    common = test_case("C-ORG-commun-negatif", "org-negatif", org_template, same_binding)
    assert not common["answers"]

    doc = cases["C-ORG-jointure"]
    split_rows = [tuple(Variable(t[1:]) if t.startswith("?") else from_n3(t) for t in row)
                  for row in doc["triplets_motif"]]
    assert {str(t) for row in split_rows for t in row if isinstance(t, Variable)} == {"m", "m2", "x", "unit", "role"}
    split = Pattern(tuple(t for t in split_rows if t[1] != RDF.type),
                    tuple(t for t in split_rows if t[1] == RDF.type))
    split_bgp = make_template(split, "x", ("unit", "role"), ("m", "m2"), D09)
    assert split_bgp.template_id != org_template.template_id
    split_result = test_case("C-ORG-separe-bgp", "org-negatif", split_bgp,
                             {Variable("unit"): assignment[department], role: assignment[role]})
    assert split_result["answers"] == [(URIRef(EX + "charles"),)]
    external = doc["requete_verification"]
    (HERE / "requetes/C-ORG-jointure.externe.rq").write_text(external)
    graph = graphs["org-negatif"].graph
    external_rows = [row.asdict() for row in graph.query(external)]
    assert len(external_rows) == 1 and external_rows[0]["m"] != external_rows[0]["m2"]
    try:
        reconstruire(graph, external)
    except FragmentNonPrisEnCharge as exc:
        assert str(exc) == "Filter"
    else:
        raise AssertionError("FILTER must remain outside historical reconstruction")

    alias_results = []
    template = None
    for key in ("C-N-alias-1037", "C-N-alias-247"):
        doc = cases[key]
        rows = tuple(tuple(Variable(t[1:]) if t.startswith("?") else from_n3(t) for t in row)
                     for row in doc["triplets_motif"])
        candidate = make_template(Pattern(rows), "surname", ("person",), ("label",), D09)
        assert template is None or template.template_id == candidate.template_id
        template = candidate
        iri = from_n3(doc["liaisons"]["person"])
        result = test_case(key, "nobel-small", template, {Variable("person"): iri})
        assert result["answers"] == [(from_n3(doc["reponse_designee"]["rdf"]),)]
        labels = {row[Variable("label")] for row, _ in result["solutions"]}
        assert labels == {Literal("John")}
        alias_results.append({"iri": str(iri), "template_id": template.template_id,
                              "answer": str(result["answers"][0][0])})
    assert len({row["iri"] for row in alias_results}) == len({row["answer"] for row in alias_results}) == 2
    return {
        "ORG_branch": {"complete": org_template.template_id, "without_role": branch},
        "ORG_join": {"shared": org_template.template_id, "split_bgp": split_bgp.template_id,
                     "shared_solutions": 0, "external_operator": "FILTER (?m != ?m2)",
                     "external_contract_status": "outside-v0.1-no-template-id",
                     "external_solutions": len(external_rows), "historical_engine": "Filter rejected"},
        "ORG_response_role": {v: templates["ORG-" + v].template_id for v in ("personne", "role", "departement")},
        "Nobel_year_category": {"complete": yc.template_id, "without_category": no_cat, "without_year": no_year},
        "Nobel_alias": alias_results,
    }


if __name__ == "__main__":
    main()
