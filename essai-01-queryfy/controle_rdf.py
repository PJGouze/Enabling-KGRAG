"""Contrôle RDF et rejeu d'une requête publiée, sans modèle."""
import json
from pathlib import Path

import rdflib
from rdflib import Graph, Namespace

ROOT = Path(__file__).resolve().parent
GRAPH_PATH = ROOT.parent / "essai-02-queryfy-local" / "upstream" / "org.ttl"
DATASET_PATH = ROOT / "sources" / "full_dataset.json"
ORG = Namespace("http://www.w3.org/ns/org#")
EX = Namespace("https://abc.def/ghi/")

graph = Graph().parse(GRAPH_PATH, format="turtle")
print(f"RDFLib {rdflib.__version__} — {len(graph)} triplets")
examples = set()
for subject in (EX.charles, EX.researchDep):
    examples.update(graph.triples((subject, None, None)))
for membership in graph.subjects(ORG.member, EX.charles):
    examples.update(graph.triples((membership, ORG.role, None)))
    examples.update(graph.triples((membership, ORG.organization, None)))
for triple in sorted(examples):
    print(" ".join(term.n3(graph.namespace_manager) for term in triple))

query = """PREFIX : <https://abc.def/ghi/>
PREFIX foaf: <http://xmlns.com/foaf/0.1/>
SELECT ?prenom WHERE {
  :charles foaf:firstName ?prenom .
}"""
print(f"\nContrôle SPARQL écrit pour l’essai\n{query}")
rows = list(graph.query(query))
for (term,) in rows:
    print(f"{term.n3()} — {type(term).__name__}, datatype explicite={term.datatype}, langue={term.language}")
assert [row[0] for row in rows] == [rdflib.Literal("Charles")]

dataset = json.loads(DATASET_PATH.read_text())
entry = next(item for item in dataset["data"] if item["index"] == 11)
model = "openchat/openchat-3.6-8b-20240522"
published = entry["sparql_result_sets"][model]
replay = list(graph.query(published["cleaned_query"]))
values = [[str(term) for term in row] for row in replay]
record = {
    "mode": "rejeu",
    "index": entry["index"],
    "question": entry["question"],
    "modele_question": entry["generated_by"],
    "modele_requete": model,
    "reponse_textuelle_du_modele": entry["generated_answers"].get(model),
    "requete_brute": entry["generated_queries"][model],
    "requete_executee": published["cleaned_query"],
    "resultat_publie": published["result"],
    "resultat_local": values,
    "termes_rdf": [[{"terme": term.n3(), "type": type(term).__name__} for term in row] for row in replay],
}
print("\nRejeu de paper/full_dataset.json")
print(json.dumps(record, ensure_ascii=False, indent=2))
assert values == published["result"] == [["Charles Turner"]]
