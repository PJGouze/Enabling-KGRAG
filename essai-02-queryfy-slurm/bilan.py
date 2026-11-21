"""Compte les étapes persistées et produit le tableau à relire."""
import argparse
import html
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("run", type=Path)
args = parser.parse_args()
model = "microsoft/Phi-3-mini-128k-instruct"
stages = (
    "01-questions_only", "02-answered_questions",
    "03-answers_and_queries", "05-sparql_queries_executed",
)
records = {}
snapshots = []
for stage in stages:
    data = None
    for name in ("merged.json", "partial.json"):
        path = args.run / stage / name
        if path.is_file():
            try:
                data = json.loads(path.read_text())["data"]
            except (ValueError, KeyError) as exc:
                print(f"Journal illisible {path}: {exc}")
                continue
            break
    snapshots.append(data)
    for item in data or []:
        records.setdefault(item["index"], {}).update(item)

def count(stage, predicate):
    data = snapshots[stage]
    return "non exécutée ou aucune sortie persistée" if data is None else sum(map(predicate, data))

def execution(item):
    return item.get("sparql_result_sets", {}).get(model, {})

def result(item):
    return execution(item).get("result")

def cell(value):
    if value is None:
        return "—"
    return html.escape(str(value)).replace("|", "&#124;").replace("\n", "<br>")

print("Questions demandées — 3")
print("Questions produites —", count(0, lambda item: bool(item.get("question"))))
print("Requêtes obtenues —", count(2, lambda item: bool(item.get("generated_queries", {}).get(model, "").strip())))
print("Requêtes exécutées avec succès —", count(3, lambda item: result(item) is not None))
print("Résultats vides parmi les succès —", count(3, lambda item: result(item) == []))
print()
print("| Question | Réponse du modèle | Requête brute | Requête exécutée | Résultat RDF ou erreur | Fidélité |")
print("| --- | --- | --- | --- | --- | --- |")
for index, item in sorted(records.items()):
    executed = execution(item)
    value = result(item)
    outcome = json.dumps(executed.get("rdf_terms", value), ensure_ascii=False) if value is not None else executed.get("error")
    columns = (
        item.get("question"), item.get("generated_answers", {}).get(model),
        item.get("generated_queries", {}).get(model), executed.get("cleaned_query"),
        outcome, "À évaluer" if executed.get("cleaned_query") else "—",
    )
    print("| " + " | ".join(map(cell, columns)) + " |")
