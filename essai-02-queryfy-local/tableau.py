"""Affiche la provenance des réponses et les résultats d'une exécution."""
import html
import json
import sys
from pathlib import Path

run = Path(sys.argv[1])
replay = run / "relecture-rdf.json"
if replay.is_file():
    items = json.loads(replay.read_text())
else:
    for folder in ("05-sparql_queries_executed", "03-answers_and_queries",
                   "02-answered_questions", "01-questions_only"):
        for name in ("merged.json", "partial.json"):
            path = run / folder / name
            if path.is_file():
                break
        else:
            continue
        break
    else:
        raise SystemExit("Aucune sortie disponible")
    items = json.loads(path.read_text())["data"]

def cell(value):
    if value is None:
        return "—"
    return html.escape(str(value)).replace("|", "&#124;").replace("\n", "<br>")

print("| Nº | Question | Réponse proposée | SPARQL brut | SPARQL exécuté | Résultat RDF ou erreur |")
print("| --- | --- | --- | --- | --- | --- |")
for item in items:
    model = item["generated_by"]
    execution = item.get("sparql_result_sets", {}).get(model, {})
    local = item.get("relecture_locale", execution)
    result = local.get("rdf_terms", local.get("result"))
    data = [
        item["index"], item["question"], item.get("generated_answers", {}).get(model),
        item.get("generated_queries", {}).get(model),
        local.get("requete", local.get("cleaned_query")),
        json.dumps(result, ensure_ascii=False) if result is not None else local.get("error"),
    ]
    print("| " + " | ".join(map(cell, data)) + " |")
