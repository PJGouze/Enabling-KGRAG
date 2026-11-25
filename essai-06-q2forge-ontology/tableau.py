"""Construit le tableau comparatif à partir des verdicts archivés."""
import json
from collections import Counter

from experimenter import ROOT


def main():
    data = json.loads((ROOT / "resultats.json").read_text())
    lines = [
        "# Tableau comparatif de l’essai 06",
        "",
        "| Variante | Langue | Triplets d’instances | Classes instanciées | Classes décrites | Propriétés décrites¹ | Documents FAISS | Exécutions | Génération atteinte | Verdicts | Temps (s) |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for case in "ABCD":
        item = data[case]
        counts = item["comptages"]
        for language in ("fr", "en"):
            runs = [run["synthese"] for run in item["executions"].get(language, [])]
            reached = sum("generate_query" in run["trace_noeuds"] for run in runs)
            outcomes = Counter(run["motif_arret"] for run in runs)
            verdict = ", ".join(f"{name} × {n}" for name, n in outcomes.items()) or item.get("motif_arret", "—")
            elapsed = ", ".join(f"{run['secondes']:.1f}" for run in runs) or "—"
            lines.append(
                f"| {case} | {language} | {item['triplets']} | "
                f"{counts.get('org_classes_with_instances.txt', '—')} | "
                f"{counts.get('classes_description.txt', '—')} | "
                f"{counts.get('properties_description.txt', '—')} | "
                f"{counts.get('documents_indexes', '—')} | {len(runs)} | {reached} | {verdict} | {elapsed} |"
            )
    lines.extend(["", "¹ Nombre de tuples retournés par le prétraitement amont. Plusieurs tuples peuvent concerner une même propriété.", ""])
    (ROOT / "TABLEAU.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
