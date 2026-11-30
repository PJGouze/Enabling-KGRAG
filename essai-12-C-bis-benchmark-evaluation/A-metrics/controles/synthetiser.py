"""Build the human-readable tables from the registry and replay report."""

import json

from inventorier import HERE

DIRECT = {"M04", "M08", "M17", "M20"}
COMPLEMENTARY = {"M01", "M02", "M03", "M06", "M09", "M10", "M13", "M14", "M15", "M16", "M18", "M26"}
LANGUAGE = {"M05", "M07", "M11", "M12", "M19", "M25", "M27"}
SYNTHETIC_ONLY = {"M03", "M15", "M16"}
PARTIAL_ARCHIVE = {"M01", "M02", "M04", "M08", "M18", "M20"}


def main():
    registry = json.loads((HERE / "metric-registry.json").read_text())["metrics"]
    reports = json.loads((HERE / "resultats.json").read_text())["graphs"]
    with (HERE / "feasibility-matrix.md").open("w", encoding="utf-8") as out:
        print("# Faisabilité des 28 métriques\n\n| ID | Mesure | Entrées | État 12-C bis-A | Portée ou raison |", file=out)
        print("|---|---|---|---|---|", file=out)
        for card in registry:
            metric = card["id"]
            inputs = ("Directes" if metric in DIRECT else "Calcul ou entrée complémentaire" if metric in COMPLEMENTARY
                      else "Questions naturelles" if metric in LANGUAGE else "Système externe")
            status = ("Partielle dans les archives" if metric in PARTIAL_ARCHIVE else
                      "Validée sur fixtures annotées" if metric in SYNTHETIC_ONLY else
                      "Implémentée et validée" if card["implementation_status"] == "implemented_with_annotations" else
                      "Incompatible avec les archives" if card["implementation_status"] == "incompatible" else
                      "Contrôle ORG uniquement" if metric == "M13" else "Reportée")
            print(f"| {metric} | {card['name']} | {inputs} | {status} | {card['local_scope_or_reason']} |", file=out)
        print("""\n## Provenance des entrées

L’extracteur produit les motifs et leurs signatures. Le catalogue fixe la topologie,
les identifiants, la provenance et les profils de types. Le Composer sépare les
parts cibles et les quotas planifiés. Le moteur de templates fixe les rôles et
les contraintes. L’instanciation fournit les tuples, les réponses, les bornes et
les décisions de portabilité. La reconstruction associe les liaisons et graphes
témoins aux réponses et distingue recherche et export.
""", file=out)
        print("\n[Référentiel scientifique](../../docs/benchmark-evaluation/METRICS.md) · [Registre](metric-registry.json)", file=out)
    with (HERE / "TABLEAU.md").open("w", encoding="utf-8") as out:
        print("# Résultats des unions dédupliquées\n\n| Graphe | Lignes | Instances | M08 D₁ templates | M14 contrats | M18 témoins validés / examinés | Témoins indécidables |", file=out)
        print("|---|---:|---:|---:|---:|---:|---:|", file=out)
        for name in ("org", "org-negatif", "nobel-small", "nobel"):
            report = reports[name]["union"]
            d, m = report["dataset"], report["metrics"]
            coverage = m["M14"]["value"]
            evidence = m["M18"]["value"]
            valid = sum(n for key, n in evidence["witness_outcomes"].items() if key.startswith("pass"))
            print(f"| {name} | {d['archived_or_supplied_records']} | {d['distinct_instances']} | "
                  f"{m['M08']['value']['template']['value']['D1']:.2f} | "
                  f"{len(coverage['covered'])}/{m['M14']['denominator']} | {valid}/{evidence['assessed_witnesses']} | "
                  f"{sum(evidence['unassessed'].values())} |", file=out)
        print("\nM14 porte sur les contrats de l’oracle ciblé. M18 dénombre les témoins exportés par réponse, "
              "les deux dernières colonnes indiquent la portée du contrôle. Les rapports JSON détaillent les "
              "28 cartes, les distributions par étape, les capacités brutes et quotientées et les statuts par portefeuille. "
              "[Rapports](resultats.json) · [Matrice](feasibility-matrix.md)", file=out)


if __name__ == "__main__":
    main()
