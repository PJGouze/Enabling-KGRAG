"""Publish compact tables, paired target contrasts and a verifiable manifest."""

from collections import Counter, defaultdict
import csv
import gzip
import json
import platform
from statistics import mean, stdev

from comparer import ENDPOINTS
from population import HERE, ROOT, digest, dump, read


def describe_results(population, runs, summary):
    n = next(row["size"] for row in runs if row["graph"] == "nobel" and row["scale"] == "common")
    graph_sizes = ", ".join(f"{graph} {sum(meta['eligible_families'].values())}"
                            for graph, meta in population.items())
    lines = [
        "## Résultats",
        "",
        f"Les populations admissibles figées contiennent {graph_sizes}.",
        f"Nobel complet est évalué à 1 000 et {n} instances. "
        "Les familles direct et triangle du catalogue n’ont aucun candidat admissible dans cette population.",
        "",
        "| Cible Nobel | N | TV B0 → B1/B2 | Réalisation B0 → B1/B2 | Couverture B0 → B1/B2 | D₁ B0 → B1/B2 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for scale, size in (("common", n), ("protocol", 1000)):
        for target in ("A", "B", "C"):
            metrics = summary[f"nobel/{scale}/{target}"]
            values = " | ".join(f"{metrics['B0'][m]['mean']:.3f} → {metrics['B1'][m]['mean']:.3f}"
                                for m in ("tv", "fulfilment", "coverage", "D1_template"))
            lines.append(f"| {target} | {size} | {values} |")
    examples = [row for row in runs if row["graph"] == "nobel" and row["scale"] == "protocol"
                and row["strategy"] == "B2" and row["seed"] == 12]
    deficit_text = ", ".join(f"{r['target']} {sum(r['confirmed_within_pool'].values())}" for r in examples)
    equal_pairs = sum(r["strategy"] == "B2" for r in runs)
    lines.extend([
        "",
        f"À 1 000 instances, les déficits de capacité confirmés par somme des strates sont {deficit_text}.",
        "",
        f"B1 et B2 ont sélectionné les mêmes identifiants dans les {equal_pairs} comparaisons appariées. "
        "Le gain d’adéquation se lit avec la couverture des templates et leur diversité effective. "
        "M16 mesure séparément l’écart au catalogue de motifs et à la population admissible figée. "
        "Le catalogue et la population d’instances décrivent des distributions de référence différentes.",
        "",
        "[Tableau complet](TABLEAU.md) · [Figure Nobel](figures/nobel-compromis.pdf) · [Différences appariées](resultats.json)",
        "",
    ])
    path = HERE / "COMPTE-RENDU.md"
    if path.is_file():
        content = path.read_text(encoding="utf-8").split("## Résultats", 1)[0]
        path.write_text(content + "\n".join(lines), encoding="utf-8")
    note = [
        "# Note ESWC",
        "",
        f"Le plan P06 compare 1 000 et {n} instances formelles sur Nobel complet. "
        f"L’allocation familiale et la stratification a posteriori coïncident dans les {equal_pairs} comparaisons "
        "appariées sur populations figées. La sélection par quotas améliore l’adéquation quand le support le permet. "
        "Les familles sans support et les capacités limitées imposent des déficits même à taille totale égale.",
        "",
        "La couverture est relative à la liste de templates de la population admissible figée. "
        "M16 rapporte séparément l’écart au catalogue et l’écart à cette population. "
        "Nobel-small et Nobel complet sont deux instantanés d’un même domaine. "
        "Les cinq graines mesurent la variabilité de sélection.",
        "",
        "[Résultats](TABLEAU.md) · [Protocole et limites](COMPTE-RENDU.md)",
        "",
    ]
    (HERE / "NOTE-ESWC.md").write_text("\n".join(note), encoding="utf-8")

def main():
    results = read(HERE / "resultats.json")
    population = read(HERE / "population-manifest.json")["snapshots"]
    runs = results["runs"]
    observed = {}
    for graph in population:
        path = HERE / f"populations/{graph}-capacites.json.gz"
        by_family = defaultdict(Counter)
        for row in json.loads(gzip.decompress(path.read_bytes())):
            counts = by_family[row["family"]]
            counts["templates"] += 1
            counts["templates_nonexhaustive"] += not row["discovery"]["exhaustive"]
            counts["observed_raw_tuples"] += row["tuples_observed"]
            counts["retained_at_export"] += row["instances_emitted"]
            counts["not_exported_instance_limit"] += row["excluded_by_instance_limit"]
            counts["not_exported_byte_limit"] += row["excluded_by_byte_limit"]
            counts.update({f"admission_{k}": v for k, v in row["admission"].items()})
        observed[graph] = dict(by_family)
    results["population_traversal_by_family"] = observed
    summary = results["summary"]
    contrasts = defaultdict(dict)
    for row in runs:
        contrasts[row["graph"], row["scale"], row["strategy"]][row["target"], row["seed"]] = row
    paired = {}
    for label, group in sorted(contrasts.items()):
        seeds = sorted(seed for target, seed in group if target == "A")
        paired["/".join(label)] = {}
        for target in ("B", "C"):
            metrics = {}
            for metric in ENDPOINTS:
                changes = {seed: group[target, seed][metric] - group["A", seed][metric] for seed in seeds}
                metrics[metric] = {"by_seed": changes, "mean": mean(changes.values()),
                                   "sample_sd": stdev(changes.values())}
            paired["/".join(label)][f"{target}-A"] = metrics
    results["target_paired_differences"] = paired
    dump(HERE / "resultats.json", results)
    with (HERE / "TABLEAU.md").open("w", encoding="utf-8") as out:
        print("# Comparaison à taille identique au sein de chaque cellule", file=out)
        print("\n| Graphe | Échelle | Cible | Stratégie | N demandé / obtenu | TV | Réalisation | Couverture | D₁ templates | TV catalogue | TV éligibles |", file=out)
        print("|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|", file=out)
        example = {(r["graph"], r["scale"], r["target"]): r for r in runs}
        for key, schemes in summary.items():
            graph, scale, target = key.split("/")
            sample = example[graph, scale, target]
            for strategy in ("B0", "B1", "B2"):
                metrics = schemes[strategy]
                cells = " | ".join(f"{metrics[m]['mean']:.3f} ± {metrics[m]['sample_sd']:.3f}" for m in
                                   ("tv", "fulfilment", "coverage", "D1_template", "tv_catalogue", "tv_eligible"))
                print(f"| {graph} | {scale} | {target} | {strategy} | {sample['requested']} / {sample['size']} | {cells} |", file=out)
        print("\nMoyenne ± écart-type empirique sur cinq graines appariées. Les différences graine par graine figurent dans [resultats.json](resultats.json).", file=out)
    with (HERE / "figures/nobel-paired.csv").open("w", newline="", encoding="utf-8") as stream:
        fields = ["scale", "target", "strategy", "seed", "tv", "fulfilment", "coverage", "D1_template"]
        writer = csv.DictWriter(stream, fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(row for row in runs if row["graph"] == "nobel")
    describe_results(population, runs, summary)
    snapshot_hashes = {name: meta["population_sha256"] for name, meta in population.items()}
    paths = [p for p in HERE.rglob("*") if p.is_file() and p.name != "manifest.json" and "__pycache__" not in p.parts]
    dump(HERE / "manifest.json", {
        "schema_version": "0.1.0", "environment": {"python": platform.python_version(), "system": platform.platform()},
        "candidate_pool_hashes": snapshot_hashes,
        "specification": {p.name: digest(p) for p in sorted((ROOT / "docs/benchmark-evaluation").glob("*.md"))},
        "artifacts": {str(p.relative_to(HERE)): digest(p) for p in sorted(paths)},
    })


if __name__ == "__main__":
    main()
