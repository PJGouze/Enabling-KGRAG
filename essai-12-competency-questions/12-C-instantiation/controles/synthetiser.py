"""Render the portfolio table and a separate exact-reference table."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((HERE / path).read_text())


def main():
    runs = read("resultats.json")["runs"]
    lines = [
        "# Capacités et preuves de 12-C", "",
        "## Portefeuilles et périmètres", "",
        "| Graphe | Portefeuille | Scope | Sélectionnés / traités¹ | K formel exact / borné / inconnu | Tuples observés | Portables confirmés | Instances / vérifiées complètes | Réponses² | Liaisons² | Preuves² | s¹ | Mio¹ |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for run in runs:
        for scope, row in run["by_parameter_scope"].items():
            status = "/".join(str(row["formal_statuses"].get(k, 0)) for k in ("exact", "lower_bound", "unknown"))
            values = [run["graph"], run["portfolio"], scope, f"{run['selected']}/{run['examined']}",
                      status, row["tuples_observed"], row["confirmed_portable_tuples"],
                      f"{row['instances_emitted']}/{row['fully_verified']}", row["answers"],
                      row["bindings"], row["proofs"], f"{run['elapsed_seconds']:.2f}",
                      round(run["peak_rss_bytes"] / 2**20)]
            lines.append("| " + " | ".join(map(str, values)) + " |")
    lines += [
        "", "¹ Ces colonnes concernent tout le processus du portefeuille et sont répétées lorsque deux scopes existent.",
        "² Sommes des compteurs observés des instances produites. Les histogrammes de taille, les exclusions et les nombres d’identifiants distincts figurent dans resultats.json.",
        "Les compteurs de lignes distinctes ne sont pas additionnés entre portefeuilles. Les mêmes instances peuvent avoir plusieurs provenances.",
        "", "## Contrôles exhaustifs de capacité", "",
        "| Graphe | Orientation | K formel relationnel | K portable relationnel | K formel typé |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for run in runs:
        if run["portfolio"] != "A":
            continue
        typed = {row["label"]: row for row in read(f"capacites/{run['graph']}-D-typed.json")}
        for row in read(run["capacity_file"]):
            def rendered(count):
                return str(count["value"]) if count["status"] == "exact" else f"≥ {count['observed_lower_bound']} ({count['status']})"
            values = [run["graph"], row["label"], rendered(row["formal"]), rendered(row["portable"]),
                      rendered(typed[row["label"]]["formal"]) if row["label"] in typed else "—"]
            lines.append("| " + " | ".join(values) + " |")
    (HERE / "TABLEAU.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
