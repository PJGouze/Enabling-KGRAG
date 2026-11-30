"""Summarize the paired experiment and seal artifact checksums."""

from statistics import mean, stdev
import platform
from importlib.metadata import version

from rejouer import B, CAT, HERE, KG, ROOT, ROLE, digest, read, write


def endpoints(row):
    quota = row["quota"]
    def metric(key, part):
        result = row[key]["value"]
        return result.get(part) if result else None
    return {
        "selected": row["size"],
        "pool_coverage": metric("population_common_coverage", "coverage"),
        "selected_coverage": metric("common_coverage", "coverage"),
        "own_coverage": metric("own_coverage", "coverage"),
        "diversity": metric("diversity", "D1"),
        "tv": quota["tv"]["value"],
        "fulfilment": quota["fulfilment"]["value"],
        "tv_reference": row["reference"]["value"],
    }


def stats(values):
    values = [value for value in values if value is not None]
    return {"mean": mean(values) if values else None, "sd": stdev(values) if len(values) > 1 else None,
            "observations": len(values)}


def main():
    path = HERE / "resultats.json"
    results = read(path)
    runs = results["runs"]
    costs = read(HERE / "traces/costs.json")
    protocol = read(HERE / "configurations/protocole.json")
    seeds = protocol["paired_seeds"]
    summaries = {}
    for target in "ABC":
        arms = {}
        for policy in ("historical", "unguided", "deficit"):
            labels = [f"{target}-{seed}-{policy}" for seed in seeds]
            rows = [endpoints(runs[key]) for key in labels]
            arms[policy] = {metric: stats([row[metric] for row in rows]) for metric in rows[0]}
            if policy != "historical":
                arms[policy]["seconds"] = stats([costs[key]["seconds"] for key in labels])
        paired = {}
        for seed in seeds:
            guided = endpoints(runs[f"{target}-{seed}-deficit"])
            uniform = endpoints(runs[f"{target}-{seed}-unguided"])
            paired[str(seed)] = {metric: guided[metric] - uniform[metric]
                                 if guided[metric] is not None and uniform[metric] is not None else None
                                 for metric in guided}
        summaries[target] = {"arms": arms, "paired_differences": paired,
                             "paired_summary": {key: stats([row[key] for row in paired.values()])
                                                for key in next(iter(paired.values()))}}
    results["summary"] = summaries
    write(path, results)
    with (HERE / "TABLEAU.md").open("w", encoding="utf-8") as out:
        print("# Nobel complet · cinq graines appariées\n", file=out)
        print("| Cible | Bras | Instances | TV cible | Quotas réalisés | M08 D₁ templates | M14 univers commun | TV catalogue | Temps (s) |", file=out)
        print("|---|---|---:|---:|---:|---:|---:|---:|---:|", file=out)
        keys = ("selected", "tv", "fulfilment", "diversity", "selected_coverage", "tv_reference", "seconds")
        for target, summary in summaries.items():
            for arm, values in summary["arms"].items():
                cells = " | ".join(f"{values[k]['mean']:.3f}" if k in values and values[k]["mean"] is not None else "—" for k in keys)
                print(f"| {target} | {arm} | {cells} |", file=out)
        print("\nLes lignes donnent les moyennes des cinq graines. Le bras historique est un repère hors budget "
              "commun. Le JSON contient les écarts-types, différences appariées, capacités par famille et "
              "couvertures propre et commune. [Résultats](resultats.json) · [Coûts](traces/costs.json)", file=out)
    inputs = [KG, CAT, B / "populations/nobel.json.gz", B / "populations/nobel-capacites.json.gz",
              B / "resultats.json", B / "configurations/nobel-weights.json",
              *(ROLE / name for name in read(HERE / "controles/diagnostic.json")["catalogues"]),
              *(B / f"selections/nobel-protocol-{target}-B2-{seed}.json.gz"
                for target in "ABC" for seed in seeds),
              *sorted((ROOT / "docs/benchmark-evaluation").glob("*.md"))]
    files = [p for p in HERE.rglob("*") if p.is_file() and p.name != "manifest.json" and "__pycache__" not in p.parts]
    write(HERE / "manifest.json", {
        "schema_version": "0.1.0", "environment": {"python": platform.python_version(),
                                                   "rdflib": version("rdflib"), "streamlit": version("streamlit")},
        "inputs": {str(p.relative_to(ROOT)): digest(p) for p in inputs},
        "artifacts": {str(p.relative_to(HERE)): digest(p) for p in sorted(files)},
    })


if __name__ == "__main__":
    main()
