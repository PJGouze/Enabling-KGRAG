"""Run the frozen technical pilot, then the remaining cohort if it passes."""
import argparse
import json
import logging
from pathlib import Path
import resource
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "controles"))

from model_run import (B, SEED, LocalFreeForm, assess, load_module, new_cases,
                       population, private_environment, resolve, run, summarize,
                       verdict_table, write)

METHODS = ("M1", "M2", "M3")


def measured(operation, *args, **kwargs):
    started = perf_counter()
    result = operation(*args, **kwargs)
    return {**result, "wall_seconds": perf_counter() - started,
            "python_process_peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}


def technical(assessment):
    checks = [
        assessment["model_parser"]["trace"],
        *(row["trace"] for row in assessment["model_entailment"].values()),
    ]
    return all(check["status"] == "generated" for check in checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, help="Exact locally installed model tag")
    parser.add_argument("--endpoint", default="http://127.0.0.1:11434")
    parser.add_argument("--output", type=Path, required=True, help="New directory for private traces")
    args = parser.parse_args()
    logging.getLogger("rdflib.term").setLevel(logging.ERROR)
    model = LocalFreeForm(args.model, endpoint=args.endpoint, max_tokens=192, temperature=0, timeout=100)
    metadata = model.verify_local()
    version = model._request("/api/version")
    inv, items, _ = population()
    plan = json.loads((HERE / "pilote.json").read_text())
    selected = {row["instance_id"] for row in plan["instances"]}
    cohort = {item["instance_id"]: item for item in items}
    if len(selected) != 6 or any(cohort[key]["status"] == "blocked" for key in selected):
        raise ValueError("Invalid pilot selection")
    inputs = private_environment()
    args.output.mkdir(mode=0o700, parents=True)
    write(args.output / "configuration.json", {"inventory": metadata, "ollama": version,
          "endpoint": model.endpoint, "seed": SEED, "num_predict": model.max_tokens,
          "temperature": model.temperature, "max_attempts": 2, "timeout": model.timeout})

    def execute(method, item):
        identity, lineage = item["instance_id"], item["lineage"]
        outcome = measured(run, method, model, item, inputs(item) if item["status"] != "blocked" else None)
        row = {**outcome, "instance_id": identity, "snapshot": item["snapshot_fixture"],
               "family": lineage["family_id"], "arity": lineage["answer_arity"],
               "ga_size": lineage["ga_size"], "answerability": lineage["answerability"]}
        write(args.output / f"{method}-{identity}.json", row)
        return row

    rows = {method: {key: execute(method, cohort[key]) for key in sorted(selected)} for method in METHODS}
    fixture = load_module("archived_synthetic_fixture", B / "controles/validation_cases.py").fixture()
    controls = [
        (r["suite"], r["id"], resolve(r["source"])["question"], r["expected_valid"], fixture)
        for r in inv["historical_controls"]
    ]
    controls.extend(("16-C", *row) for row in new_cases())
    judgments = []
    for suite, name, question, expected, case in controls:
        outcome = measured(assess, question, *case, model, seed=SEED)
        judgments.append({"suite": suite, "case": name, "expected_valid": expected, "baseline": outcome})
        write(args.output / "controls.json", judgments)

    assessed = [attempt["assessment"] for arm in rows.values() for row in arm.values()
                for attempt in row["attempts"] if "assessment" in attempt]
    generated_all = all(any("assessment" in attempt for attempt in row["attempts"])
                        for arm in rows.values() for row in arm.values())
    truncated_or_blocked = any(attempt["generation"]["status"] in {"truncated", "blocked"}
                               for arm in rows.values() for row in arm.values() for attempt in row["attempts"])
    passed = (generated_all and not truncated_or_blocked and
              all(technical(row) for row in assessed) and
              all(technical(row["baseline"]) for row in judgments) and
              any(row["model_parser"]["status"] != "undetermined" for row in assessed))
    control_tables = {}
    for suite in sorted({r["suite"] for r in judgments}):
        stratum = [row for row in judgments if row["suite"] == suite]
        control_tables[suite] = {"parser": verdict_table(stratum, lambda row: row["model_parser"]["status"])}
        for direction in ("frame_to_question", "question_to_frame"):
            control_tables[suite][direction] = verdict_table(
                stratum, lambda row: row["model_entailment"][direction]["verdict"])
    write(args.output / "pilot-summary.json", {
        "passed": passed, "control_tables": control_tables, "generated_all": generated_all,
        "truncated_or_blocked": truncated_or_blocked,
        "second_attempts": sum(len(row["attempts"]) == 2 for arm in rows.values() for row in arm.values()),
    })
    if not passed:
        sys.exit("Pilot failed; see private traces.")
    for method in METHODS:
        for key, item in cohort.items():
            if key not in selected:
                rows[method][key] = execute(method, item)
    write(args.output / "summary.json", {method: {
        "first_attempt": summarize(list(arm.values()), 0),
        "up_to_two": summarize(list(arm.values()), 1),
    } for method, arm in rows.items()})


if __name__ == "__main__":
    main()
