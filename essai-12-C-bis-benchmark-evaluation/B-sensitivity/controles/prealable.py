"""Validate bis-A artefacts without writing to the historical experiment."""

from collections import Counter, defaultdict
from importlib.resources import files
import json
import sys

from jsonschema import Draft202012Validator

from population import HERE, dump, read

A = HERE.parent / "A-metrics"
sys.path.insert(0, str(A / "controles"))
import rejouer


def main():
    schema = json.loads(files("enabling_kgrag.evaluation").joinpath("schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    report = read(A / "resultats.json")
    archives = {}
    for name, group in report["graphs"].items():
        for item in [group["union"], *group["portfolios"].values()]:
            validator.validate(item)
        profiles = Counter()
        by_instance = defaultdict(set)
        for filename in sorted((rejouer.ARCHIVE / "instances").glob(f"{name}-*.jsonl")):
            if filename.name not in {f"{name}-{p}.jsonl" for p in rejouer.PORTFOLIOS}:
                continue
            for line in filename.read_bytes().splitlines():
                row = json.loads(line)
                by_instance[row["instance_id"]].add(row["portability_status"]["profile"])
                if row["portability_status"]["profile"] == "unknown":
                    profiles[row["portability_status"]["reason"]] += 1
        evidence = group["union"]["metrics"]["M18"]["value"]
        valid = sum(value for key, value in evidence["witness_outcomes"].items() if key.startswith("pass"))
        invalid = evidence["assessed_witnesses"] - valid
        archives[name] = {
            "unknown_portability_raw_occurrences_by_reason": dict(profiles),
            "portability_profiles_by_distinct_id_counts": dict(Counter(
                "|".join(sorted(flags)) for flags in by_instance.values()
            )),
            "reported_admissible_count": group["union"]["dataset"]["admissible_instances"],
            "M18": {"valid": valid, "invalid": invalid, "undecidable_witnesses": sum(evidence["unassessed"].values())},
        }

    checked = []
    def verify(path, result):
        if path.name != "resultats.json":
            return
        comparable = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        assert comparable.encode() == path.read_bytes(), path
        checked.append(path.name)

    rejouer.save = verify
    rejouer.run()
    assert checked == ["resultats.json"]
    dump(HERE / "controles/prealable.json", {"historical_reports_schema_valid": 28,
                                           "bis_a_byte_identical": True, "archives": archives})


if __name__ == "__main__":
    main()
