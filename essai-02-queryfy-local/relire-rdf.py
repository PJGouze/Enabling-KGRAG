"""Réexécute les requêtes déjà générées, avec l’extracteur local."""
import json
import sys
from pathlib import Path

from rdflib import Graph

from requete_locale import extract_query

run = Path(sys.argv[1])
graph = Graph().parse(run / "org.ttl")
data = json.loads((run / "05-sparql_queries_executed/merged.json").read_text())["data"]
for item in data:
    model = item["generated_by"]
    query = extract_query(item["generated_queries"][model])
    try:
        rows = [[term.n3() if term is not None else None for term in row] for row in graph.query(query)]
        item["relecture_locale"] = {"requete": query, "rdf_terms": rows}
    except Exception as exc:
        item["relecture_locale"] = {"requete": query, "error": str(exc)}
print(json.dumps(data, indent=2, ensure_ascii=False))
