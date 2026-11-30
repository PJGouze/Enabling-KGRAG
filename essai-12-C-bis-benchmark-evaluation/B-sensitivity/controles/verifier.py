"""Check reports, population integrity and selection replay independently of timing."""

import gzip
from importlib.resources import files
import json
from random import Random

from jsonschema import Draft202012Validator

from enabling_kgrag import load_kg
from enabling_kgrag.evaluation import evaluate

from comparer import select
from population import GRAPHS, HERE, ROOT, digest, disposition, read


def zipped(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def main():
    evaluation_schema = json.loads(files("enabling_kgrag.evaluation").joinpath("schema.json").read_text())
    instance_schema = json.loads(files("enabling_kgrag.templates").joinpath("instance.schema.json").read_text())
    for schema in (evaluation_schema, instance_schema):
        Draft202012Validator.check_schema(schema)
    report_validator = Draft202012Validator(evaluation_schema)
    instance_validator = Draft202012Validator(instance_schema)
    data = read(HERE / "resultats.json")
    metadata = read(HERE / "population-manifest.json")["snapshots"]
    pools = {}
    for graph, description in metadata.items():
        source = HERE / f"populations/{graph}.json.gz"
        assert digest(source) == description["population_sha256"]
        assert digest(HERE / f"populations/{graph}-capacites.json.gz") == description["capacity_sha256"]
        pool = zipped(source)
        pools[graph] = pool
        assert len(pool) == len({row["instance_id"] for row in pool})
        for row in pool:
            assert disposition(row) == "pass" and row["graph_fingerprint"] == description["graph_sha256"]
            instance_validator.validate({k: v for k, v in row.items() if k not in {"family", "eligible", "topology_id"}})
    for run in data["runs"]:
        key = run["key"]
        report = zipped(HERE / f"evaluations/{key}.json.gz")
        report_validator.validate(report)
        pool = pools[run["graph"]].copy()
        Random(run["seed"]).shuffle(pool)
        selected, allocation = select(pool, run["quotas"], run["size"], run["strategy"])
        assert allocation == run["allocated"]
        assert sorted(row["instance_id"] for row in selected) == zipped(HERE / f"selections/{key}.json.gz")
        joint = report["metrics"]["M18"]["value"]
        assert not joint["unassessed"]
        assert joint["assessed_witnesses"] > 0
        assert joint["joint_pass_rate_on_exported_witnesses"]["value"] == 1.0
    for graph in pools:
        row = next(run for run in data["runs"] if run["graph"] == graph)
        saved = zipped(HERE / f"evaluations/{row['key']}.json.gz")
        ids = set(zipped(HERE / f"selections/{row['key']}.json.gz"))
        capacities = zipped(HERE / f"populations/{graph}-capacites.json.gz")
        kg = load_kg(ROOT / GRAPHS[graph])
        replay = evaluate(kg, [item for item in pools[graph] if item["instance_id"] in ids],
                          annotations=saved["parameters"], capacities=capacities)
        saved.pop("reference_comparison")
        assert json.loads(json.dumps(replay)) == saved
    print(f"{len(pools)} rapports représentatifs reproduits par le moteur.")
    print(f"{sum(map(len, pools.values()))} instances conformes au schéma 12-C.")
    print(f"{len(data['runs'])} sélections reproduites, rapports conformes et témoins valides.")


if __name__ == "__main__":
    main()
