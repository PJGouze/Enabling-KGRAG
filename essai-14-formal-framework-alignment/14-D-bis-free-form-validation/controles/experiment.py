"""Reproduce the 14-D bis controlled and optional loopback-model arms."""
import argparse
from collections import Counter, defaultdict
from csv import DictWriter
import gzip
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import re
import sys
import unicodedata
from urllib.error import URLError

from rdflib import Variable

from enabling_kgrag import load_kg
from enabling_kgrag.patterns.model import decode_term
from enabling_kgrag.sampling.capacity_composer import fingerprint
from enabling_kgrag.verbalisation.backends import ControlledBackend
from enabling_kgrag.verbalisation.free_form import LocalFreeForm, assess, public_frame
from enabling_kgrag.verbalisation.lexicon import Lexicon, NOBEL_CATEGORY_POLICY
from enabling_kgrag.verbalisation.pipeline import PipelineConfig, prepare, run_instance, summarize
from enabling_kgrag.verbalisation.semantic import contract_of, label_cache, signature

from validation_cases import evaluate

HERE = Path(__file__).resolve().parents[1]
PREVIOUS = next(HERE.parent.glob("14-D-verbalisation-*"))
sys.path.insert(0, str(PREVIOUS / "controles"))
from experiment import GRAPHS, study_inputs  # Loaded from the frozen 14-D driver.

MODELS = ("gemma3:1b", "gemma3:4b", "llama3.2:latest")
SEED = 14


def archive(name):
    with gzip.open(PREVIOUS / "outputs" / name, "rt") as file:
        return json.load(file)


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def measure(rows, contracts=None):
    records = [(row["lineage"]["instance_id"], c) for row in rows for c in row["candidates"]]
    accepted = [(i, c) for i, c in records if c["status"] == "accept"]
    groups = defaultdict(set)
    for i, candidate in accepted:
        groups[normalize(candidate["text"])].add(i)
    collisions = [sorted(ids) for ids in groups.values() if len(ids) > 1]
    distinct_contracts = sum(len({contracts[i] for i in ids}) > 1 for ids in collisions) if contracts else None
    tokens = [re.findall(r"\w+", normalize(c["text"])) for _, c in accepted]
    bigrams = [pair for row in tokens for pair in zip(row, row[1:])]
    return {
        **summarize(rows), "generated_unique_texts": len({c["text"] for _, c in records}),
        "accepted_unique_texts": len({c["text"] for _, c in accepted}),
        "cross_instance_collision_groups": len(collisions), "cross_contract_collision_groups": distinct_contracts,
        "distinct_bigrams_ratio": len(set(bigrams)) / len(bigrams) if bigrams else None,
        "generation_reasons": dict(Counter(a["generation"].get("reason", a["generation"]["status"])
                                           for row in rows for a in row["attempts"])),
        "instance_seconds": sum(row.get("costs", {}).get("seconds", 0) for row in rows),
        "peak_process_rss_bytes": max((row.get("costs", {}).get("process_peak_rss_bytes", 0)
                                       for row in rows), default=0),
    }


def diagnose(rows, gemma):
    missing = [{"fixture": row["fixture"], **row["lineage"],
                "codes": sorted({a["generation"]["reason"] for a in row["attempts"]}),
                "ambiguous_terms": [item["term"] for item in row["lexical_context"] if item["ambiguous"]]}
               for row in rows if not row["candidates"]]
    gemma_arms = {}
    for arm, reports in gemma["arms"].items():
        attempts = []
        for row in reports:
            for a in row["attempts"]:
                validation = a.get("validation", {})
                text = a["generation"].get("text") or ""
                attempts.append({
                    "instance": row["lineage"]["instance_id"], "variant_id": a.get("variant_id"),
                    "decision": validation.get("decision"), "parser": validation.get("semantic_parse"),
                    "entailment": validation.get("textual_entailment"),
                    "reference_checks": validation.get("reference_checks"),
                    "scaffold_artifact": bool(re.search(
                        r"diagnostics|existential_variables|answer_variables|obligations|"
                        r"unsupported_surface|<answer item|<clauses", text, re.I)),
                })
        gemma_arms[arm] = {"metrics": measure(reports), "attempts": attempts}
    return {"missing": missing, "gemma_archive": gemma_arms}


def write_annotation(destination, rows, archive_rows, model_attempts):
    prompts, sources = {}, defaultdict(set)
    for group, reports in (("14-D-bis", rows), ("14-D archive", archive_rows)):
        for row in reports:
            for candidate in row["candidates"]:
                prompts[candidate["id"]] = (candidate["text"], candidate["automatic"], row["lineage"])
                sources[candidate["id"]].update(f"{group} / {a['generator']}" for a in row["attempts"])
    for row in model_attempts:
        if row.get("variant_id"):
            prompts[row["variant_id"]] = (row["generation"]["text"], row["validation"]["decision"], row["lineage"])
            sources[row["variant_id"]].add(f"{row['model']} / {row['mode']}")
    shuffled = sorted(prompts)
    Random(SEED).shuffle(shuffled)
    key, worksheet = {}, []
    for index, variant in enumerate(shuffled, start=1):
        text, decision, lineage = prompts[variant]
        identifier = f"B{index:04d}"
        key[identifier] = {"variant_id": variant, "decision": decision,
                           "lineage": lineage, "sources": sorted(sources[variant])}
        worksheet.append({"item_id": identifier, "question": text})
    fields = ("item_id", "question", "annotator", "naturalness_1_to_5", "ambiguity", "semantic_fidelity", "comments")
    with (destination / "HUMAN-ANNOTATION.csv").open("w", newline="") as file:
        writer = DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(worksheet)
    write(destination / "outputs/annotation-key.json", key)


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n")


def register_models(endpoint):
    statuses, models = {}, {}
    if endpoint is None:
        return {tag: {"status": "blocked", "reason": "Ollama not reachable on loopback during this run"}
                for tag in MODELS}, {}
    for tag in MODELS:
        model = LocalFreeForm(tag, endpoint=endpoint, timeout=100, temperature=0, max_tokens=192)
        try:
            inventory = model.verify_local()
        except (URLError, OSError, ValueError) as error:
            statuses[tag] = {"status": "blocked", "reason": str(error)}
        else:
            models[tag] = model
            statuses[tag] = {"status": "available", "inventory": inventory}
    return statuses, models


def model_arms(models, report, prepared, reference, lexicon, validator):
    frame, lexical, expected, context = prepared
    controlled = next((c["text"] for c in report["candidates"] if c["status"] == "accept"), None)
    if any(a["generation"].get("reason") == "lexical_context_withheld" for a in report["attempts"]):
        return []
    if any(entry["ambiguous"] or entry["source"] == "formal_fallback" and entry["term"]["kind"] != "literal"
           for entry in lexical):
        return []
    meaning = public_frame(frame, lexical)
    attempts = []
    for tag, generator in models.items():
        modes = {"direct": {"frame": meaning}}
        if controlled:
            modes["reformulate"] = {"frame": meaning, "controlled_question": controlled}
        for mode, payload in modes.items():
            emission = generator.generate(payload, seed=SEED, variant=0)
            row = {"model": tag, "mode": mode, "lineage": report["lineage"], "generation": emission,
                   "prompt_input_sha256": fingerprint(payload)}
            if emission["text"]:
                row["variant_id"] = "q-" + fingerprint([reference["instance_id"], emission["text"].strip()])[:24]
                row["validation"] = assess(emission["text"], frame, lexical, expected, context,
                                           reference, lexicon, validator, seed=SEED)
            attempts.append(row)
    return attempts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--nobel-full", type=Path, default=Path(GRAPHS["nobel-full"]))
    parser.add_argument("--ollama", help="Existing local HTTP origin, for example http://127.0.0.1:11434")
    parser.add_argument("--validator", choices=MODELS, default="gemma3:4b")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "outputs").mkdir(exist_ok=True)
    templates, groups = study_inputs()
    prior = archive("study.json.gz")["arms"]["automatic"]
    gemma = archive("study-ollama.json.gz")
    model_statuses, models = register_models(args.ollama)
    if models and args.validator not in models:
        parser.error("The configured common validator must be present in the local inventory")

    results, model_attempts, configs, contracts = [], [], {}, {}
    historical_digests = {row["lineage"]["instance_id"]: row["lineage"]["reference_sha256"] for row in prior}
    for fixture, group in groups.items():
        source = args.nobel_full if fixture == "nobel-full" else Path(GRAPHS[fixture])
        configs[fixture] = {"instances": len(group), "path": str(source), "status": "blocked"}
        for instance, (reference, _) in group.items():
            if fingerprint(reference) != historical_digests[instance]:
                raise ValueError(f"{instance} reference differs from 14-D")
            template = templates[reference["template_id"]]
            parameters = {Variable(v): decode_term(t) for v, t in reference["parameters"].items()}
            contracts[instance] = signature(contract_of(template, parameters), grounded=True)
        if not source.is_file():
            configs[fixture]["reason"] = "missing_snapshot"
            continue
        kg = load_kg(source)
        lexicon = Lexicon(kg.graph, alias_policy=NOBEL_CATEGORY_POLICY)
        context = label_cache(lexicon)
        for instance, (reference, _) in sorted(group.items()):
            snapshot = kg.metadata["graph_sha256"]
            if snapshot != reference["graph_fingerprint"]:
                raise ValueError(f"{fixture} snapshot mismatch")
            template = templates[reference["template_id"]]
            before = fingerprint(reference)
            report = run_instance(template, reference, lexicon, ControlledBackend(),
                                  PipelineConfig(seed=SEED), context=context, measure=True)
            if fingerprint(reference) != before:
                raise ValueError(f"{instance} reference changed during generation")
            report["fixture"] = fixture
            if models and instance in gemma["population"][fixture]:
                prepared = prepare(template, reference, lexicon, context)
                model_attempts.extend(model_arms(models, report,
                                                 prepared, reference, lexicon, models[args.validator]))
            results.append(report)
        configs[fixture].update(status="replayed", snapshot=snapshot, sha256=sha256(source.read_bytes()).hexdigest())

    replayed = {row["lineage"]["instance_id"] for row in results}
    archived_models = [r for arm in gemma["arms"].values() for r in arm]
    paired = {instance for instances in gemma["population"].values() for instance in instances}
    local_diagnostics = diagnose(prior, gemma)
    write(args.output / "outputs/failure-audit.json", local_diagnostics)
    write(args.output / "outputs/model-attempts.json", model_attempts)
    write(args.output / "outputs/controlled-replay.json", results)
    write_annotation(args.output, results, prior + archived_models, model_attempts)
    adversarial = evaluate(models.get(args.validator), seed=SEED)
    write(args.output / "outputs/validator-cases.json", adversarial)
    model_metrics = {}
    for tag in models:
        model_metrics[tag] = {}
        for mode in ("direct", "reformulate"):
            attempts = [a for a in model_attempts if a["model"] == tag and a["mode"] == mode]
            model_metrics[tag][mode] = {
                "attempts": len(attempts), "generation": dict(Counter(a["generation"]["status"] for a in attempts)),
                "unique_texts": len({a["generation"]["text"] for a in attempts if a["generation"]["text"]}),
                "experimental": dict(Counter(a["validation"]["experimental_decision"]
                                             for a in attempts if "validation" in a)),
                "release": dict(Counter(a["validation"]["decision"] for a in attempts if "validation" in a)),
                "generation_seconds": sum(a["generation"]["seconds"] for a in attempts),
            }
    write(args.output / "resultats.json", {
        "fixtures": configs, "model_statuses": model_statuses,
        "model_metrics": model_metrics,
        "configuration": {"seed": SEED, "alias_policy": NOBEL_CATEGORY_POLICY, "model_validator": args.validator,
                          "model_max_tokens": 192, "model_temperature": 0, "model_timeout_seconds": 100},
        "paired_population": gemma["population"],
        "controlled_baseline_all": measure(prior, contracts),
        "controlled_baseline_common": measure([r for r in prior if r["lineage"]["instance_id"] in replayed], contracts),
        "controlled_replay": measure(results, contracts),
        "controlled_paired": measure([r for r in results if r["lineage"]["instance_id"] in paired], contracts),
        "validator_cases": {
            split: {check: dict(Counter(r["baseline"][check]["status"] for r in rows))
                    for check in ("textual_entailment", "semantic_parse")} for split, rows in adversarial.items()
        },
        "human_annotations": 0,
    })


if __name__ == "__main__":
    main()
