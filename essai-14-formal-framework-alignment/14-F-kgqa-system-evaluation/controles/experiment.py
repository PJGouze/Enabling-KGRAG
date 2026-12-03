"""Run paired F13 conditions on the verified 14-E dataset, with local-only exports."""
import argparse
from collections import Counter, defaultdict
from csv import DictWriter
from dataclasses import replace
from hashlib import sha256
import json
import logging
from pathlib import Path
from random import Random
import re
from statistics import mean
from time import perf_counter
from urllib.error import URLError

from enabling_kgrag import load_kg
from enabling_kgrag.dataset import evaluation_inputs
from enabling_kgrag.dataset.contexts import decode_rows
from enabling_kgrag.dataset.partition import _components
from enabling_kgrag.evaluation.kgqa import EvaluationInput, linking, model_input, prediction, score
from enabling_kgrag.evaluation.kgqa_baselines import LocalSparqlBaseline, NeighborhoodBaseline, PublicLinker
from enabling_kgrag.templates.reference import _rss_bytes
from enabling_kgrag.verbalisation.semantic import ParseIssue

HERE = Path(__file__).resolve().parents[1]
PRIOR = next(HERE.parent.glob("14-E-*/suivi-linux/rejeu-14e"))
SOURCES = {
    "org": "essai-02-queryfy-local/upstream/org.ttl",
    "org-negative": "essai-05-q2forge/org-jointure-negative.ttl",
    "nobel-small": "essai-08-macos-nobel/nobel/extraits/nobel-small.nt",
    "nobel-full": "essai-08-macos-nobel/nobel/sources/nobel.nt",
}
ALIASES = re.compile(r"award reference [0-9a-f]{10}|Nobel (?:category resource|vocabulary term)", re.I)
METRICS = (
    "exact_match", "answerability_correct", "cardinality_error", "tuples.precision", "tuples.recall", "tuples.f1",
    "triples.precision", "triples.recall", "triples.f1", "source_validity", "sufficient", "exhaustive",
    "joint_evidence_recall", "grounded_answer_precision", "correct_grounded_precision", "negative_false_answer",
    "invalid_triples",
    "prediction_seconds", "scoring_seconds",
)


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n")


def alias_feature(question):
    aliases = [match.group().lower() for match in ALIASES.finditer(question)]
    return "+".join(sorted({"opaque-award" if a.startswith("award") else a for a in aliases})) or "none"


def features(row, snapshot, condition, graph_size):
    meta = row["metadata"]
    context = meta.get("context", {})
    return {
        **{key: meta[key] for key in ("family_id", "directed_topology_id", "undirected_topology_id",
                                     "semantic_pattern_id", "template_id", "answer_arity", "answerability")},
        "snapshot": snapshot, "context": condition, "ga_size": len(row["Ga"]), "answer_cardinality": len(row["Ea"]),
        "context_size": graph_size, "alias": alias_feature(row["q"]),
        "distractor_fraction_bin": ("full_or_absent" if condition == "full" or not context else
                                    str(min(9, int(10 * (context["distractor_fraction"] or 0))))),
        "context_strategies": ("full" if condition == "full" else
                               "+".join(sorted({p["strategy"] for p in context.get("provenance", [])}))),
    }


def _values(row, name):
    value = row["score"]
    if name == "prediction_seconds":
        return row.get("prediction", {}).get("seconds")
    if name == "scoring_seconds":
        return value.get("seconds")
    if name.startswith("triples.") and not value["positive_reference"]:
        return None
    for field in name.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(field)
    return value


def summarize(rows, *, metrics=METRICS):
    instances = defaultdict(list)
    for row in rows:
        instances[row["instance_id"]].append(row)
    report = {"records": len(rows), "instances": len(instances),
              "statuses": dict(Counter(r["score"]["status"] for r in rows)),
              "positive_quadrants": dict(Counter(r["score"]["quadrant"] for r in rows if r["score"].get("quadrant"))),
              "status_rates": {status: mean(mean(row["score"]["status"] == status for row in variants)
                                           for variants in instances.values()) if instances else None
                               for status in ("answered", "abstained", "timeout", "error", "blocked")},
              "support_statuses": dict(Counter(r["score"].get("support_status", "not_run") for r in rows))}
    for metric in metrics:
        per_instance = []
        defined_rows = 0
        for variants in instances.values():
            values = [value for row in variants if (value := _values(row, metric)) is not None]
            defined_rows += len(values)
            if values:
                per_instance.append(mean(values))
        report[metric] = {"value": mean(per_instance) if per_instance else None,
                          "instances_defined": len(per_instance), "records_defined": defined_rows}
    for domain in ("tuples", "triples"):
        eligible = [r["score"][domain] for r in rows if domain in r["score"]
                    and (domain != "triples" or r["score"]["positive_reference"])]
        counts = {k: sum(rr[k] for rr in eligible) for k in ("overlap", "predicted", "reference")}
        m, p, a = counts.values()
        report[domain + "_micro"] = {**counts, "eligible_records": len(eligible),
                                     "precision": m/p if p else None, "recall": m/a if a else None,
                                     "f1": 2*m/(p+a) if p+a else None}
    return report


def discrepancies(rows, field, left, right, restricted=None):
    matched = defaultdict(dict)
    for row in rows:
        key = (row["instance_id"], row["formulation_id"], row["mode"] if field == "context" else row["features"]["context"])
        design = row["features"]["context"] if field == "context" else row["mode"]
        if restricted is None or restricted == row["mode"]:
            matched[key][design] = row["score"]["exact_match"]
    deltas = defaultdict(list)
    for (instance, _, _), arms in matched.items():
        if left in arms and right in arms:
            deltas[instance].append(int(arms[right]) - int(arms[left]))
    values = [mean(v) for _, v in sorted(deltas.items())]
    rng = Random(14)
    sampled = sorted(mean(rng.choices(values, k=len(values))) for _ in range(1000)) if values else []
    return {"direction": [left, right], "instances": len(values),
            "mean_delta_exact_match": mean(values) if values else None,
            "bootstrap_95": [sampled[25], sampled[974]] if sampled else None,
            "improved": sum(v > 0 for v in values), "degraded": sum(v < 0 for v in values)}


def bias_audit(references, results):
    """Leave a whole lineage component out when fitting each cue's majority rule."""
    groups = {}
    for component in _components(references, {"instance", "lineage", "question"}):
        label = min(r["id"] for r in component)
        groups.update((r["metadata"]["instance_id"], label) for r in component)
    data = {}
    for row in results:
        if row["mode"] == "oracle" and row["features"]["context"] != "full":
            key = row["instance_id"], row["features"]["context"]
            data[key] = row
    aggregates = defaultdict(Counter)
    evaluation = []
    for row in data.values():
        f = row["features"]
        group = groups[row["instance_id"]]
        label = f["answerability"] == "positive"
        cues = {"majority": "*", "alias": f["alias"], "size": f["context_size"]}
        for kind, cue in cues.items():
            aggregates[(f["snapshot"], f["context"], kind, cue)][(group, label)] += 1
        evaluation.append((row, group, label, cues))
    outcomes = defaultdict(Counter)
    for row, group, label, cues in evaluation:
        f = row["features"]
        for kind, cue in cues.items():
            observed = aggregates[(f["snapshot"], f["context"], kind, cue)]
            training = Counter()
            for (g, y), n in observed.items():
                if g != group:
                    training[y] += n
            if not training:
                for (g, y), n in aggregates[(f["snapshot"], f["context"], "majority", "*")].items():
                    if g != group:
                        training[y] += n
            predicted = training[True] >= training[False] if training else None
            outcomes[(f["snapshot"], f["context"], kind)][label, predicted] += 1
        score_doc = row["score"]
        observed = ((label == score_doc["answerability_correct"])
                    if score_doc["answerability_correct"] is not None else None)
        outcomes[(f["snapshot"], f["context"], "kgqa")][label, observed] += 1
    output = []
    for (snapshot, context, method), counts in sorted(outcomes.items()):
        n = sum(counts.values())
        recalls = []
        for label in (True, False):
            support = sum(v for (truth, _), v in counts.items() if truth == label)
            recalls.append(counts[label, label] / support if support else None)
        output.append({"snapshot": snapshot, "context": context, "method": method, "instances": n,
                       "accuracy": (counts[True, True] + counts[False, False])/n,
                       "balanced_accuracy": mean(recalls) if None not in recalls else None,
                       "positive_recall": recalls[0], "negative_recall": recalls[1],
                       "abstentions": counts[True, None] + counts[False, None]})
    return {"group_count": len(set(groups.values())), "snapshots": output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=PRIOR / "dataset")
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--ollama", default=None, help="Local loopback endpoint for optional SPARQL model")
    parser.add_argument("--model", default="gemma3:4b")
    parser.add_argument("--skip-full", action="store_true")
    args = parser.parse_args()
    logging.getLogger("rdflib.term").setLevel(logging.ERROR)
    started = perf_counter()
    for folder in ("predictions", "outputs"):
        (args.output / folder).mkdir(parents=True, exist_ok=True)
    names = ("supervision.jsonl", "evaluation.jsonl")
    frozen = {name: (args.dataset / name).read_bytes() for name in names}
    digests = {name: sha256(value).hexdigest() for name, value in frozen.items()}
    manifest = json.loads((args.dataset / "manifest.json").read_text())
    for name in names:
        if manifest["files"][name]["sha256"] != digests[name]:
            raise ValueError(f"Dataset manifest mismatch: {name}")
    references, public = ([json.loads(line) for line in frozen[n].splitlines()] for n in names)
    if evaluation_inputs(references) != public:
        raise ValueError("Evaluation projection differs from frozen public inputs")
    graphs = {}
    for name, path in SOURCES.items():
        kg = load_kg(path)
        graphs[kg.metadata["graph_sha256"]] = name, kg.graph
    if {r["snapshot"] for r in references} - graphs.keys():
        raise ValueError("A frozen snapshot is unavailable or has changed")
    model_state = {"status": "not_configured"}
    llm = None
    if args.ollama is not None:
        llm = LocalSparqlBaseline(args.model, endpoint=args.ollama)
        try:
            inventory = llm.model.verify_local()
        except (URLError, OSError, ValueError) as error:
            model_state["reason"] = str(error)
            llm = None
        else:
            model_state = {"status": "available", "inventory": inventory}

    all_results, all_links = [], []
    full_seen = set()
    for snapshot, (name, graph) in graphs.items():
        linker = PublicLinker(graph)
        system = NeighborhoodBaseline()
        full_system = NeighborhoodBaseline()
        full_graph = model_input({"q": "", "Eq": {}}, graph, full=True).graph
        for ref, blind in zip(references, public, strict=True):
            if blind["snapshot"] != snapshot:
                continue
            meta = ref["metadata"]
            condition = f"context-{meta['context_index']}" if "Gq" in blind else "full"
            conditions = [condition]
            key = meta["formulation_id"]
            if not args.skip_full and key not in full_seen and condition != "full":
                conditions.append("full")
                full_seen.add(key)
            try:
                linked, _ = linker.link(blind["q"])
                el_error = None
            except ParseIssue as error:
                linked, el_error = {}, str(error)
            all_links.append({"id": ref["id"], "instance_id": meta["instance_id"], "snapshot": name,
                              "error": el_error, **linking(linked, blind["Eq"])})
            for condition in conditions:
                full = condition == "full"
                search = graph if full else decode_rows(blind["Gq"])
                public_item = (EvaluationInput(blind["q"], blind["Eq"].copy(), full_graph) if full
                               else model_input(blind, graph))
                for mode in ("oracle", "end_to_end"):
                    item = replace(public_item, parameters=linked) if mode == "end_to_end" else public_item
                    deterministic = full_system if full else system
                    for predictor in (deterministic, llm) if llm else (deterministic,):
                        pred = (prediction("abstained", reason=el_error) if mode == "end_to_end" and el_error
                                else predictor.predict(item))
                        result = score(ref, pred, search)
                        all_results.append({"record_id": ref["id"], "instance_id": meta["instance_id"],
                                            "formulation_id": meta["formulation_id"], "mode": mode,
                                            "system": predictor.name, "features": features(ref, name, condition, len(search)),
                                            "prediction": pred, "score": result})
        print(name, len(all_results), flush=True)
    if any((args.dataset / name).read_bytes() != frozen[name] for name in names):
        raise ValueError("Dataset changed during evaluation")
    for filename, rows in (("predictions/runs.jsonl", all_results), ("predictions/entity-linking.jsonl", all_links)):
        (args.output / filename).write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows))

    groups = defaultdict(list)
    for row in all_results:
        prefix = row["system"], row["mode"]
        groups[(*prefix, "all", "all")].append(row)
        f = row["features"]
        for dimension, value in f.items():
            groups[(*prefix, dimension, str(value))].append(row)
        groups[(*prefix, "snapshot_alias", f"{f['snapshot']} / {f['alias']}")].append(row)
        groups[(*prefix, "snapshot_context", f"{f['snapshot']} / {f['context']}")].append(row)
    summaries, csv_rows = [], []
    for (method, mode, dimension, value), rows in sorted(groups.items()):
        identity = {"system": method, "mode": mode, "dimension": dimension, "value": value}
        report = summarize(rows)
        summaries.append({**identity, **report})
        for metric in METRICS:
            csv_rows.append({**identity, "metric": metric, "estimate": report[metric]["value"],
                             "records": report["records"], "instances": report["instances"],
                             "instances_defined": report[metric]["instances_defined"],
                             "records_defined": report[metric]["records_defined"]})
    with (args.output / "outputs/metrics.csv").open("w", newline="") as stream:
        writer = DictWriter(stream, fieldnames=list(csv_rows[0]))
        writer.writeheader()
        writer.writerows(csv_rows)
    write(args.output / "outputs/metrics.json", summaries)
    system_rows = [r for r in all_results if r["system"] == NeighborhoodBaseline.name]
    bias = bias_audit(references, system_rows)
    write(args.output / "outputs/bias.json", bias)
    partitions = json.loads((args.dataset / "partitions.json").read_text())
    write(args.output / "outputs/frozen-partition-audit.json", {
        "strategy": partitions["strategy"], "audit": partitions["audit"],
        "training": "none", "approval": "no approved partition selected for training or held-out claims",
    })
    links = [{"instance_id": r["instance_id"], "score": {"status": "answered",
              "positive_reference": False, "terms": r["terms"], "roles": r["roles"], "exact": r["exact"]}}
             for r in all_links]
    link_metrics = summarize(links, metrics=("terms.precision", "terms.recall", "terms.f1", "roles.precision",
                                             "roles.recall", "roles.f1", "exact"))
    link_metrics["wrong_role_rows"] = sum(bool(r["wrong_roles"]) for r in all_links)
    link_metrics["missing_role_rows"] = sum(bool(r["missing_roles"]) for r in all_links)
    link_metrics["extra_role_rows"] = sum(bool(r["extra_roles"]) for r in all_links)
    result = {
        "dataset_sha256": digests, "reference_records": len(references),
        "instances": len({r["metadata"]["instance_id"] for r in references}), "runs": len(all_results),
        "ollama": model_state, "el": link_metrics,
        "overall": [r for r in summaries if r["dimension"] in ("all", "context")],
        "paired": {
            "EL": discrepancies(system_rows, "mode", "oracle", "end_to_end"),
            "progressive": discrepancies(system_rows, "context", "context-0", "context-1", "oracle"),
            "full": discrepancies(system_rows, "context", "context-1", "full", "oracle"),
        },
        "process_peak_rss_bytes": _rss_bytes(), "seconds": perf_counter() - started,
        "configuration": {"depth": 3, "max_join_steps": 100000, "budget_seconds": 3, "bootstrap_seed": 14,
                          "full_contexts": not args.skip_full, "ollama_model": args.model},
    }
    write(args.output / "resultats.json", result)


if __name__ == "__main__":
    main()
