"""Produit le tableau séparant propositions, exécutions et résultats natifs."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    data = json.loads((ROOT / "resultats.json").read_text())
    table = [
        "# Tableau de l’essai 07", "", "## Propositions de l’essai 06", "",
        "| Exécution | Propositions | Finales natives | Valides après correction | Exécutables | Liaisons | Cibles exactes | Preuves complètes |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for identifier, run in sorted(data["essai_06"].items()):
        items = [p for a in run["tentatives"] for p in a["propositions"]]
        reports = [
            json.loads((ROOT / p["evaluation_diagnostique"]).read_text()) for p in items
        ]
        table.append(
            f"| {identifier} | {len(items)} | {int(run['requete_finale_native'] is not None)} | "
            f"{sum(r['syntaxe'] for r in reports)} | {sum(r['executable'] for r in reports)} | "
            f"{sum(r.get('nombre_liaisons', 0) for r in reports)} | "
            f"{sum(r.get('entite_exacte') is True for r in reports)} | "
            f"{sum(r['preuve_complete'] for r in reports)} |"
        )
    table.extend([
        "", "## Comparaison native sur D en anglais", "",
        "| Modèle | Origine | Temps (s) | Fin | Propositions natives | Propositions valides / exécutables | Finale | Syntaxe / exécution de la finale | Entité exacte | Sémantique correcte | Référence couverte | Preuve stricte équivalente |",
        "| --- | --- | ---: | --- | ---: | --- | --- | --- | --- | --- | --- | --- |",
    ])
    for model, record in data["comparaison_modeles"].items():
        origin = record.get("origine", "essai 07")
        run = data["essai_06"][record["execution"]] if origin == "essai 06" else record
        final = run["requete_finale_native"]
        reports = [p["evaluation_brute"] for a in run["tentatives"] for p in a["propositions"]]
        code = run["code"]
        finish = "délai de 200 s" if code == 124 else "fin du scénario" if code == 0 else f"code {code}"
        syntax = target = semantic = coverage = proof = "—"
        if final:
            verdict = json.loads((ROOT / final["evaluation"]).read_text())
            syntax = f"{verdict['syntaxe']} / {verdict['executable']}"
            target = str(verdict.get("entite_exacte", "—"))
            semantic = str(verdict["semantiquement_correcte"])
            coverage = str(verdict.get("couverture_reference", {}).get("reference_couverte", "—"))
            proof = str(verdict["preuve_complete"])
        table.append(
            f"| {model} | {origin} | {run['secondes']:.1f} | {finish} | {len(reports)} | "
            f"{sum(r['syntaxe'] for r in reports)} / {sum(r['executable'] for r in reports)} | "
            f"{'oui' if final else 'aucune'} | {syntax} | {target} | {semantic} | {coverage} | {proof} |"
        )
    (ROOT / "TABLEAU.md").write_text("\n".join(table) + "\n")


if __name__ == "__main__":
    main()
