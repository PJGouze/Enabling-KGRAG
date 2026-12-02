"""14-A local RDFLib comparison on ORG and both Nobel snapshots."""
from dataclasses import replace
import json
from pathlib import Path
import sys

from rdflib import URIRef, Variable

from enabling_kgrag import load_kg, ValidationBudget
from enabling_kgrag.templates import Template
from enabling_kgrag.templates.instance_model import answer_terms
from enabling_kgrag.templates.instantiation import InstantiationConfig, instantiate_parameter

ARCHIVE = Path("essai-12-competency-questions/12-A-template-model")
GRAPHS = {
    "org": "essai-02-queryfy-local/upstream/org.ttl",
    "org-negative": "essai-05-q2forge/org-jointure-negative.ttl",
    "nobel-small": "essai-08-macos-nobel/nobel/extraits/nobel-small.nt",
    "nobel-full": "essai-08-macos-nobel/nobel/sources/nobel.nt",
}
CONFIG = InstantiationConfig(evidence=ValidationBudget(bindings=512, states=12000), max_evidence_bindings=64)

def load_template(name):
    return Template.from_document(json.loads((ARCHIVE / "templates" / f"{name}.json").read_bytes()))

def variant(template, columns, inputs):
    roles = set(template.answer_variables + template.parameter_variables + template.existential_variables)
    answers = tuple(map(Variable, columns.split()))
    parameters = tuple(map(Variable, inputs.split()))
    return replace(template, answer_variables=answers, parameter_variables=parameters,
                   existential_variables=tuple(sorted(roles - set(answers) - set(parameters))))

def rows():
    for label, src in GRAPHS.items():
        kg = load_kg(src)
        if label.startswith("org"):
            base = load_template("ORG-personne")
            specs = [
                ("personne", "role departement"), ("personne role", "departement"),
                ("role departement", "personne"), ("personne role departement", ""),
            ]
        else:
            specs = [
                ("N01", "laureat", "prix"), ("N02", "attribution laureat", "prix"),
                ("N03", "annee categorie", "prix"), ("N04", "laureat annee categorie", "prix"),
                ("year-category", "laureat annee", "categorie"),
            ]
        for spec in specs:
            if len(spec) == 2:
                name, (columns, inputs) = "ORG-personne", spec
                legacy = base
            else:
                name, columns, inputs = spec
                legacy = load_template(name)
            template = variant(legacy, columns, inputs)
            if label.startswith("org"):
                namespace = "https://abc.def/ghi/"
                actual = {"role": "chiefResearchOfficer", "departement": "researchDep", "personne": "charles"}
                parameters = {v: URIRef(namespace + actual[str(v)]) for v in template.parameter_variables}
            else:
                value = ("resource/category/Chemistry" if name == "year-category"
                         else "resource/nobelprize/Chemistry/2014")
                parameters = {v: URIRef("http://data.nobelprize.org/" + value)
                              for v in template.parameter_variables}
            row = instantiate_parameter(kg, template, parameters, CONFIG)
            query = row["answer_query"]
            assert query
            oracle = {tuple(item) for item in kg.graph.query(query)}
            observed = set(map(answer_terms, row["answers"]))
            complete = row["completeness_status"]["answers"] == "exact"
            if complete:
                assert row["validation_status"] in ("verified", "no_solution"), row
                assert observed == oracle, (label, name, columns)
            else:
                assert observed <= oracle
            if label == "org-negative" and columns == "personne":
                assert complete and not oracle
            yield {"fixture": label, "case": name, "template": template.to_document(),
                   "topology": template.pattern.topology_ids(), "instance": row,
                   "oracle_tuples": len(oracle), "complete": complete,
                   "oracle_relation": "equal" if observed == oracle else "strict_subset"}

if __name__ == "__main__":
    output = Path(sys.argv[1])
    with output.open("w") as stream:
        for record in rows():
            print(record["fixture"], record["case"], record["instance"]["answer_cardinality"],
                  record["oracle_tuples"], record["complete"], flush=True)
            stream.write(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")
