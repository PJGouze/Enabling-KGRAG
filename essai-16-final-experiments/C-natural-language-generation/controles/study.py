"""Audit the immutable C.0 index, run authored controls and prepare blinded worksheets."""
from collections import Counter, defaultdict
from csv import DictWriter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import re
from time import perf_counter

from controls import evaluate, new_cases
from enabling_kgrag.verbalisation.free_form import public_frame
from enabling_kgrag.templates.reference import _rss_bytes

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
FRAMEWORK = ROOT / "essai-14-formal-framework-alignment"
PREP = HERE / "preparation"
D = next(FRAMEWORK.glob("14-D-verbal*"))
B = next(FRAMEWORK.glob("14-D-bis-*"))
SEED = 16


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


@lru_cache(maxsize=None)
def read(path):
    return json.loads(path.read_bytes())


def resolve(ref):
    path = (ROOT / ref["path"]).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError("Artifact outside repository")
    value = read(path)
    for step in ref["pointer"].split("/")[1:]:
        key = step.replace("~1", "/").replace("~0", "~")
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def walk(document):
    if isinstance(document, dict):
        if {"path", "pointer"} <= document.keys():
            resolve(document)
            yield document["path"]
        for value in document.values():
            yield from walk(value)
    elif isinstance(document, list):
        for value in document:
            yield from walk(value)


def population():
    inv = read(PREP / "CORPUS-INVENTORY.json")
    for path, checksum in inv["source_file_sha256"].items():
        if digest(ROOT / path) != checksum:
            raise ValueError(f"Frozen file mismatch: {path}")
    visited = list(walk(inv))
    items = []
    for snapshot, group in inv["l2_by_snapshot"].items():
        for item in group["instances"]:
            ref = resolve(item["reference"])
            frozen = {k: v for k, v in ref.items() if k != "costs"}
            digest_ref = sha256(json.dumps(frozen, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            digest_gold = sha256(json.dumps([ref["answers"], ref["answer_graph"]], sort_keys=True,
                                            separators=(",", ":")).encode()).hexdigest()
            if (digest_ref, digest_gold) != (item["reference_sha256"], item["ea_ga_sha256"]):
                raise ValueError("Ea, Ga or reference checksum mismatch")
            if ref["graph_fingerprint"] != group["snapshot_sha256"] or ref["instance_id"] != item["instance_id"]:
                raise ValueError("Reference identity or snapshot mismatch")
            item = {**item, "snapshot_fixture": snapshot,
                    "lineage": {"instance_id": item["instance_id"], "answer_arity": item["answer_arity"],
                                "family_id": item["family_id"], "answerability": ref["answerability"],
                                "ga_size": ref["answer_graph"]["triple_count"]}}
            items.append(item)
    items.extend({**row, "status": "verbalisable", "pilot": True,
                  "instance_id": row["lineage"]["instance_id"], "generation_attempt_reasons": ["generated"]}
                 for row in inv["multivariable_pilot"])
    if len({r["instance_id"] for r in items}) != 67 or [r["status"] for r in items].count("blocked") != 11:
        raise ValueError("Unexpected frozen population")
    return inv, items, visited


def verdict_table(cases, decision):
    counts = defaultdict(Counter)
    labels = {"canonical_identity": "accept", "demonstrated_equivalence": "accept",
              "semantic_difference": "reject"}
    for row in cases:
        target = row["expected_valid"]
        stratum = "ambiguous" if target is None else "valid" if target else "invalid"
        actual = decision(row["baseline"])
        counts[stratum][labels.get(actual, actual)] += 1
    return {key: dict(row) for key, row in counts.items()}


def profiles(items):
    counts = defaultdict(Counter)
    texts = set()
    seen = set()
    reasons = Counter()
    for item in items:
        line = item["lineage"]
        ready = item["status"] == "verbalisable"
        forms = item["accepted_controlled_formulations"]
        for field in ("snapshot_fixture", "family_id", "answer_arity", "ga_size", "answerability", "cohort"):
            label = (item["snapshot_fixture"] if field == "snapshot_fixture" else
                     ("pilot" if item.get("pilot") else "16A-bis") if field == "cohort" else line[field])
            bucket = counts[(field, str(label))]
            bucket.update({"instances": 1, "verbalisable": int(ready), "blocked": int(not ready), "formulations": len(forms)})
        for candidate in forms:
            seen.add(candidate["id"])
            texts.add(resolve(candidate["text_pointer"]))
        if not ready:
            reasons.update(item["generation_attempt_reasons"])
    tokens = [re.findall(r"\w+", question.casefold()) for question in sorted(texts)]
    bigrams = [pair for row in tokens for pair in zip(row, row[1:])]
    return {"instances": len(items), "formulations": len(seen), "exact_unique_questions": len(texts),
            "distinct_bigrams_ratio": len(set(bigrams))/len(bigrams) if bigrams else None,
            "blocked_reasons": dict(reasons),
            "strata": [{"dimension": k, "value": v, **counts[k, v]} for k, v in sorted(counts)]}


def human_pilot(items):
    candidates = []
    selected = [r for r in items if r.get("pilot")]
    for kg in ("nobel", "wikidata", "opencitations"):
        matching = [r for r in items if r["snapshot_fixture"] == kg and r["status"] == "verbalisable"]
        # Ensure diversity in answerability when a verified negative is present.
        by_status = {}
        for row in matching:
            by_status.setdefault(row["lineage"]["answerability"], row)
        selected.extend(list(by_status.values())[:2] if len(by_status) >= 2 else matching[:2])
    for row in selected:
        candidate = row["accepted_controlled_formulations"][0]
        candidates.append({"text": resolve(candidate["text_pointer"]), "origin": "archived_controlled",
                           "status": "accept", "meaning": public_frame(resolve(row["semantic_frame"]),
                                                                         resolve(row["lexical_context"])),
                           "source": candidate["text_pointer"]})
    history = next(FRAMEWORK.glob("14-E-*/suivi-linux/rejeu-14d-bis/merged-controlled-replay.json"))
    archive_reports = {r["lineage"]["instance_id"]: r for r in read(history)}
    for status, limit in (("reject", 1), ("undetermined", 8)):
        path = D / "outputs" / f"{status}.jsonl"
        pool = [(line, json.loads(text)) for line, text in enumerate(path.read_text().splitlines(), 1)]
        pool = [(line, row) for line, row in pool if row["study"] == "local_model"]
        noise = re.compile(r"diagnostics|existential_variables|answer_variables|obligations|<answer item", re.I)
        pool.sort(key=lambda pair: (bool(noise.search(pair[1]["candidate"]["text"])), pair[0]))
        existing = {c["text"] for c in candidates}
        count = 0
        for line, row in pool:
            text = row["candidate"]["text"]
            ref = archive_reports[row["lineage"]["instance_id"]]
            if text in existing or not ref["lexical_context"]:
                continue
            candidates.append({"text": text, "origin": "archived_free", "status": status,
                               "meaning": public_frame(ref["frame"], ref["lexical_context"]),
                               "source": {"path": str(path.relative_to(ROOT)), "line": line}})
            existing.add(text)
            count += 1
            if count == limit:
                break
        if count != limit:
            raise ValueError(f"Insufficient archived {status} texts")
    for name, text, _, inputs in new_cases():
        if name in {"free_valid", "free_ambiguous_attachment", "parameter_to_answer"}:
            candidates.append({"text": text, "origin": "authored_control", "status": "reject" if name == "parameter_to_answer" else "undetermined",
                               "meaning": public_frame(*inputs[:2]), "source": {"case": name}})
    assert len(candidates) == 24 and len({c["text"] for c in candidates}) == 24
    Random(SEED).shuffle(candidates)
    private = HERE / "outputs/private"
    private.mkdir(parents=True, exist_ok=True)
    metadata = {}
    packets = {}
    with (HERE / "HUMAN-ANNOTATION.csv").open("w", newline="", encoding="utf-8") as file:
        fields = ("item_id", "question", "annotator", "naturalness_1_5", "fluency_1_5", "ambiguity",
                  "semantic_fidelity_1_5", "unjustified_presupposition", "suspected_answer_disclosure",
                  "phase_1_seconds", "phase_2_seconds", "comments")
        writer = DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for index, row in enumerate(candidates, 1):
            ident = f"C{index:02d}"
            writer.writerow({"item_id": ident, "question": row["text"]})
            metadata[ident] = {k: row[k] for k in ("origin", "status", "source")}
            packets[ident] = row["meaning"]
    write(private / "annotation-key.json", metadata)
    write(private / "phase-2-obligations.json", packets)
    return {"items": len(candidates), "planned_annotators": 2, "labels_collected": 0, "agreement": None,
            "annotation_seconds": None, "composition": dict(Counter(c["origin"] for c in candidates))}


def main():
    started = perf_counter()
    inv, items, visited = population()
    archive = [{"case": row["id"], "expected_valid": row["expected_valid"],
                "baseline": resolve(row["source"])["baseline"]} for row in inv["historical_controls"]]
    authored = evaluate()
    measured = {}
    for name, cases in (("historical", archive), ("authored", authored)):
        measured[name] = {
            "cases": len(cases),
            "controlled_entailment": verdict_table(cases, lambda r:r["textual_entailment"]["status"]),
            "controlled_parser": verdict_table(cases, lambda r:r["semantic_parse"]["status"]),
            "combined": verdict_table(cases, lambda r:r["decision"]),
        }
    write(HERE / "outputs/authored-controls.json", authored)
    ollama = read(HERE / "outputs/ollama.json")
    cohort = profiles(items)
    archive_path = HERE / "outputs/M0-index.json"
    write(archive_path, {"records": [{"instance_id": r["instance_id"], "cohort": "pilot" if r.get("pilot") else "16A-bis",
                                     "status": r["status"], "formulations": r["accepted_controlled_formulations"],
                                     "failure_reasons": r["generation_attempt_reasons"]} for r in items]})
    result = {"population": cohort, "M0": {"status": "archived_reuse", "generated_instances": 56,
                                          "accepted_instances": 56, "blocked_instances": 11,
                                          "accepted_formulations": cohort["formulations"], "new_attempts": 0},
              "ollama": ollama,
              "free_form": {arm: {"status": "not_run", "reason": "local_model_unavailable" if not ollama["models"]
                                  else "run_model_driver_separately",
                                  "full_population": 67, "eligible": 56, "lexically_blocked": 11,
                                  "generation_rate": None, "acceptance_rate": None, "attempts": 0}
                            for arm in ("M1", "M2", "M3")},
              "model_entailment": None, "free_form_semantic_parser": None, "retry_effect": None,
              "controls": measured, "human": human_pilot(items), "validated_json_pointers": len(visited),
              "seconds_local": perf_counter()-started, "peak_rss_bytes": _rss_bytes()}
    write(HERE / "resultats.json", result)


if __name__ == "__main__":
    main()
