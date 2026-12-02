"""Summarize language, validation and review controls and verify prior archives."""
from collections import Counter
import csv
import gzip
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import zipfile

from enabling_kgrag import load_kg
from enabling_kgrag.templates.instance_model import json_bytes
from enabling_kgrag.verbalisation import Lexicon
from enabling_kgrag.verbalisation.pipeline import _reference_checks, prepare, validate
from enabling_kgrag.verbalisation.semantic import label_cache

from experiment import GRAPHS, PREV_A, PREV_C, study_inputs
from replay import ROOT, HERE, OUT
from test_pipeline import adversarial

def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")

def model_metrics(older, model):
    templates, groups = study_inputs()
    validation = {}
    privacy = {}
    rechecked = {}
    for fixture, keys in model["population"].items():
        kg = load_kg(GRAPHS[fixture])
        lexical_engine = Lexicon(kg.graph)
        context = label_cache(lexical_engine)
        for key in keys:
            reference, _ = groups[fixture][key]
            template = templates[reference["template_id"]]
            frame, lexical, native, _ = prepare(template, reference, lexical_engine, context)
            baseline = model["canonical"][key]["canonical"]["question"]
            if baseline:
                validation[key] = validate(baseline, frame, lexical, native, context, reference, lexical_engine)
            for label, study in (("initial_prompt_v1", older), ("final_prompt_v2", model)):
                for arm, runs in study["arms"].items():
                    row = next(item for item in runs if item["lineage"]["instance_id"] == key)
                    for attempt in row["attempts"]:
                        emission = attempt["generation"]
                        if not emission.get("prompt") or emission["status"] == "unsupported":
                            continue
                        report = privacy.setdefault(label, Counter())
                        report["attempts"] += 1
                        if "answer_disclosure" in _reference_checks(
                            " ".join(entry["label"] for entry in row["lexical_context"]),
                            row["lexical_context"], reference, lexical_engine):
                            report["answer_alias_in_authorized_label"] += 1
                        if label == "final_prompt_v2" and emission.get("text"):
                            fresh = validate(emission["text"], frame, lexical, native, context, reference, lexical_engine)
                            if fresh != attempt.get("validation"):
                                rechecked[f"{arm}:{key}:{attempt['attempt']}"] = fresh
    assert not privacy.get("final_prompt_v2", {}).get("answer_alias_in_authorized_label")
    assert not rechecked, rechecked
    return validation, {name: dict(count) for name, count in privacy.items()}

def diversity(rows):
    texts = [c["text"] for r in rows for c in r["candidates"]]
    total, distinct = 0, set()
    for text in texts:
        words = re.findall(r"\w+", text.casefold())
        bigrams = list(zip(words, words[1:]))
        total += len(bigrams)
        distinct.update(bigrams)
    return {"unique_texts": len(set(texts)), "distinct_bigrams": len(distinct),
            "total_bigrams": total, "distinct_bigram_ratio": len(distinct) / total if total else None}

def controls():
    rows = adversarial()
    write(OUT/"adversarial.json", rows)
    measurements = {}
    for label in ("textual_entailment", "semantic_parse", "fusion"):
        table = Counter()
        for row in rows:
            outcome = row["validation"]
            if label == "fusion":
                decision = outcome["decision"]
            elif label == "textual_entailment":
                decision = outcome[label]["status"]
            else:
                status = outcome[label]["status"]
                decision = ("accept" if status in ("canonical_identity", "demonstrated_equivalence") else
                            "reject" if status == "semantic_difference" else "undetermined")
            table["accept_valid" if decision == "accept" and row["valid"] else
                  "accept_invalid" if decision == "accept" else
                  "reject_valid" if decision == "reject" and row["valid"] else
                  "reject_invalid" if decision == "reject" else
                  "undetermined_valid" if row["valid"] else "undetermined_invalid"] += 1
        positives, negatives = (sum(row["valid"] for row in rows), sum(not row["valid"] for row in rows))
        measurements[label] = {"counts": dict(table), "valid": positives, "invalid": negatives,
                               "false_accept_fraction": table["accept_invalid"]/negatives,
                               "false_reject_fraction": table["reject_valid"]/positives}
    return measurements

def matrix_v5():
    rows = read(PREV_C/"IMPLEMENTATION-MATRIX-v4.json")
    frame = "src/enabling_kgrag/verbalisation/semantic.py"
    validation = "src/enabling_kgrag/verbalisation/pipeline.py"
    parser = "src/enabling_kgrag/verbalisation/controlled_language.py"
    review = "src/enabling_kgrag/verbalisation/review.py"
    edits = {
        "F8.09": ("IMPLEMENTED_VERIFIED", validation, "Distinct formulation IDs remain separate from formal IDs."),
        "F8.10": ("PARTIALLY_IMPLEMENTED", validation, "Formal and generated/accepted stage distributions implemented. Real human acceptance pending."),
        "F9.01": ("IMPLEMENTED_VERIFIED", frame, "Native frame independently reconstructed and compared."),
        "F9.02": ("IMPLEMENTED_VERIFIED", frame, "Ordered multivariable slots preserved."),
        "F9.03": ("IMPLEMENTED_VERIFIED", frame, "Parameters and existential roles reconstructed."),
        "F9.04": ("IMPLEMENTED_VERIFIED", frame, "Relations, direction and shared variable occurrences independently audited."),
        "F9.05": ("IMPLEMENTED_VERIFIED", frame, "Explicit types and effective guards retained."),
        "F9.06": ("IMPLEMENTED_VERIFIED", frame, "Authorized label provenance, ambiguity and risk abstention."),
        "F9.07": ("PARTIALLY_IMPLEMENTED", validation, "Strict frame-only interface and screened lexical data. General detection of implicit leakage is open."),
        "F10.02": ("PARTIALLY_IMPLEMENTED", "src/enabling_kgrag/verbalisation/backends.py", "Local model adapter and multiple slots provided. Pilot model outputs still need robust realization."),
        "F10.03": ("PARTIALLY_IMPLEMENTED", parser, "Controlled grammar entailment checks. No calibrated free-text NLI."),
        "F10.04": ("PARTIALLY_IMPLEMENTED", parser, "Independent parser in a declared English grammar; unresolved free text abstains."),
        "F10.05": ("IMPLEMENTED_VERIFIED", frame, "Role-sensitive identity and bounded guard-free conjunctive equivalence."),
        "F10.06": ("PARTIALLY_IMPLEMENTED", validation, "Reference-informed leak and presupposition diagnostics remain heuristic."),
        "F10.07": ("IMPLEMENTED_VERIFIED", validation, "Bounded retries and contract-only diagnostic allowlist."),
        "F10.08": ("IMPLEMENTED_VERIFIED", validation, "Automatic mode requires both validation mechanisms and reference check."),
        "F10.09": ("IMPLEMENTED_VERIFIED", review, "Semi-automatic review queues uncertain or rejected generated text."),
        "F10.10": ("PARTIALLY_IMPLEMENTED", review, "Systematic dual annotation and adjudication workflow verified; real human labels pending."),
        "F10.11": ("PARTIALLY_IMPLEMENTED", review, "Review, correction, adjudication, agreement and person-time fields; real costs pending."),
        "F10.12": ("IMPLEMENTED_VERIFIED", validation, "Generated attempts and disposition-specific archives retained."),
    }
    for row in rows:
        edit = edits.get(row["Requirement ID"])
        if edit:
            row["Status"], row["Source location"], row["Gap"] = edit
            row["Test evidence"] = "14-D synthetic controls and local model study; see resultats.json."
    write(HERE/"IMPLEMENTATION-MATRIX-v5.json", rows)
    path = HERE/"IMPLEMENTATION-MATRIX-v5.csv"
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with path.open(newline="") as stream:
        assert list(csv.DictReader(stream)) == rows
    return len(rows)

def archive_questions(studies):
    pending = []
    bins = {state: [] for state in ("accept", "reject", "undetermined", "pending")}
    for label, study in studies.items():
        for arm, reports in study["arms"].items():
            for report in reports:
                for candidate in report["candidates"]:
                    row = {"study": label, "arm": arm, "lineage": report["lineage"], "candidate": candidate}
                    bins[candidate["status"]].append(row)
                    if candidate["status"] == "pending" and arm == "systematic":
                        for reviewer in ("A", "B"):
                            pending.append([report["lineage"]["instance_id"], candidate["id"], reviewer,
                                            candidate["text"], "", "", "pending", "", "", "", ""])
    for status, rows in bins.items():
        (OUT/f"{status}.jsonl").write_bytes(b"".join(json_bytes(row) for row in rows))
    with (HERE/"HUMAN-ANNOTATION.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["instance_id","variant_id","reviewer_slot","question","naturalness_1_to_5",
                         "semantic_fidelity_1_to_5","status","active_review_seconds","active_correction_seconds",
                         "active_adjudication_seconds","notes"])
        writer.writerows(pending)
    return {key: len(rows) for key,rows in bins.items()}, len(pending)

def main(scratch):
    for folder in (ROOT/"essai-13-implementation-gap-analysis", PREV_A,
                   next(PREV_A.parent.glob("14-B-*")), PREV_C):
        metadata = read(folder/"manifest.json")
        hashes = metadata.get("artifact_sha256", metadata.get("artifact_hashes_relative_to_audit"))
        assert all(digest(folder/path)==value for path,value in hashes.items())
    deterministic = read(OUT/"study.json.gz")
    model = read(OUT/"study-ollama.json.gz")
    older = read(OUT/"study-ollama-prompt-v1.json.gz")
    assert model["population"] == older["population"]
    assert deterministic["metrics"]["automatic"]["selected_instances"] == 109
    assert digest(OUT/"study.json.gz")==digest(OUT/"study-seed191.json.gz")
    baseline, privacy = model_metrics(older, model)
    archive_counts, pending = archive_questions({"controlled": deterministic, "local_model": model})
    rows = {"controlled": deterministic["metrics"], "local_model": model["metrics"]}
    for study in (deterministic, model):
        for arm, report in study["arms"].items():
            study["metrics"][arm]["linguistic_diversity"] = diversity(report)
    canonical_full = sum(r["canonical"]["status"]=="generated" for r in deterministic["canonical"].values())
    canonical_common = sum(r["canonical"]["status"]=="generated" for r in model["canonical"].values())
    output = {"studies": rows, "canonical_baseline": {"full": [canonical_full,109],
              "common": [canonical_common, len(model["canonical"])], "common_validation": baseline},
              "adversarial": controls(), "reference_label_audit": privacy,
              "archive_counts": archive_counts, "pending_annotation_rows": pending,
              "model_compatibility": read(OUT/"ollama-smoke.json")}
    commands = read(OUT/"replay-commands.json")+read(OUT/"new-commands.json")
    assert all(item["returncode"] == 0 for item in commands)
    groups = {}
    for item in commands:
        log = (HERE/item["log"]).read_text()
        n = sum(map(int,re.findall(r"^Ran (\d+) tests?",log,re.M)))
        if n:
            assert not re.search(r"^FAILED|\.\.\. skipped",log,re.M)
            groups[item["name"]]=n
    assert sum(v for k,v in groups.items() if k != "synthetic") == 161 and groups["synthetic"] == 9
    output.update(test_groups=groups, replay={"passed":161,"failed":0,"skipped":0,"blocked":0,
                  "historical_archive":13,"current_package":148},
                  new_tests={"passed":9,"failed":0,"skipped":0,"blocked":0}, commands=commands)
    write(HERE/"resultats.json", output)
    tab = ["# Résultats de 14-D", "", "| Bras | Instances | Avec formulation | Formulations distinctes | Instances acceptées |",
           "|---|---:|---:|---:|---:|"]
    tab.append(f"| Canonique, population complète | 109 | {canonical_full} | {canonical_full} | validation nouvelle limitée au sous-ensemble commun |")
    tab.append(f"| Canonique, sous-ensemble commun | {len(model['canonical'])} | {canonical_common} | {canonical_common} | {sum(r['decision']=='accept' for r in baseline.values())} |")
    for group, metrics in rows.items():
        for arm, r in metrics.items():
            tab.append(f"| {group} / {arm} | {r['selected_instances']} | {r['verbalized_instances']} | "
                       f"{r['generated_formulations']} | {r['accepted_instances']} |")
    (HERE/"TABLEAU.md").write_text("\n".join(tab)+"\n")
    depth = matrix_v5()
    state = read(OUT/"baseline.json")
    assert subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==state["head"]
    assert all(digest(ROOT/path)==expected for path,expected in state["references"].items())
    paths = sorted(set(subprocess.check_output(
        ["git","ls-files","-m","-o","--exclude-standard","--","src","docs"],text=True).splitlines()))
    changed = {p:digest(ROOT/p) for p in paths if state["preexisting"].get(p)!=digest(ROOT/p)}
    wheel = next((scratch/"dist").glob("*.whl"))
    with zipfile.ZipFile(wheel) as package:
        for path in changed:
            if path.startswith("src/"):
                assert package.read(path.removeprefix("src/")) == (ROOT/path).read_bytes(), path
    files = {str(p.relative_to(HERE)):digest(p) for p in HERE.rglob("*")
             if p.is_file() and p.name != "manifest.json" and "__pycache__" not in p.parts}
    write(HERE/"manifest.json", {"date":"2026-12-02", "baseline":state,
          "environment":{"platform":platform.platform(),"python":platform.python_version(),
                         "poetry":subprocess.check_output(["poetry","--version"],text=True).strip(),
                         **{p:version(p) for p in ("rdflib","streamlit","enabling-kgrag")}},
          "graphs":{k:{"path":v,"sha256":digest(ROOT/v)} for k,v in GRAPHS.items()},
          "population": {str(PREV_C/"outputs/study.json.gz"): digest(PREV_C/"outputs/study.json.gz")},
          "commands": commands,
          "local_model_replay": {"launcher": "controles/with_ollama.sh", "program":"controles/experiment.py",
                                 "endpoint":"http://127.0.0.1:11439", "model":"gemma3:1b",
                                 "temperature":0,"max_tokens":192,"seed":14,
                                 "attempt_limits":{"llm_first":1,"llm_retry":2}},
          "updated_source_sha256":changed,"artifact_sha256":files,
          "build_sha256":{p.name:digest(p) for p in (scratch/"dist").iterdir() if p.is_file()}})
    assert all(digest(HERE/path)==h for path,h in files.items())
    print(f"Verified 161 replay tests, 9 new tests, {depth} matrix rows and {len(files)} artifacts.")
    print("Lexical audit:",privacy)

if __name__ == "__main__":
    main(Path(sys.argv[1]))
