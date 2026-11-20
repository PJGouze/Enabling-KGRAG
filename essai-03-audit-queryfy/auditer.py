"""Rejoue les requêtes conservées, puis les références écrites pour l’audit."""
import hashlib
import json
from pathlib import Path

import rdflib
from rdflib import BNode, Graph, Literal, XSD
from rdflib.compare import to_canonical_graph

root = Path(__file__).resolve().parent
ttl = root / "sources/org.ttl"
original = Graph().parse(ttl, format="turtle")
fingerprint = hashlib.sha256(ttl.read_bytes()).hexdigest()
assert len(original) == 71
assert fingerprint == "011030d318ee20e5b98be3c6c4a95f8ddd8219f91d6e6008f37d03cb2f936297"
graph = Graph()
for prefix, namespace in original.namespaces():
    graph.bind(prefix, namespace)
graph += to_canonical_graph(original)

def serialize(term):
    if term is None:
        return None
    value = {"type": type(term).__name__, "n3": term.n3()}
    if isinstance(term, Literal):
        value.update(
            lexical=str(term), langue=term.language,
            datatype_explicite=str(term.datatype) if term.datatype else None,
            datatype_rdf=str(term.datatype or (rdflib.RDF.langString if term.language else XSD.string)),
        )
    if isinstance(term, BNode):
        value["portee"] = "graphe de l’audit"
    return value

def run(query):
    try:
        result = graph.query(query)
        return {
            "variables": [str(v) for v in result.vars],
            "lignes": [[serialize(term) for term in row] for row in result],
        }
    except Exception as exc:
        return {"exception": type(exc).__name__, "erreur": str(exc)}

def read(name):
    return json.loads((root / "sources" / name).read_text())

replay = {row["index"]: row["relecture_locale"] for row in read("tinyllama-relecture.json")}
audit = {}
for prefix, name in (("TL", "tinyllama.json"), ("QW", "qwen.json")):
    for item in read(name)["data"]:
        n, model = item["index"], item["generated_by"]
        identifier = f"{prefix}-{n:02}"
        sent = item["sparql_result_sets"][model]
        entry = {
            "question": item["question"],
            "modèle": model,
            "réponse_proposée": item["generated_answers"][model],
            "sortie_brute": item["generated_queries"][model],
            "effectivement_transmis_essai_02": sent,
            "rejeu_du_texte_transmis": run(sent["cleaned_query"]),
        }
        if prefix == "TL":
            extracted = replay[n]["requete"]
            entry["rejeu_après_extraction"] = {"requête": extracted, **run(extracted)}
        audit[identifier] = entry

references = {}
for file in sorted((root / "references").glob("*.rq")):
    query = file.read_text()
    references[file.stem] = {"requête": query, **run(query)}
    assert "lignes" in references[file.stem], references[file.stem]

assert len(audit) == 6
print(json.dumps({"rdflib": rdflib.__version__, "triplets": len(graph),
                  "sha256": fingerprint, "sorties": audit, "références": references},
                 ensure_ascii=False, indent=2))
