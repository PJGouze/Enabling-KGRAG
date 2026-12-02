"""14-D paired local study on the frozen 14-C pool and its Nobel negatives."""
from collections import Counter
import gzip
import json
from pathlib import Path
import sys

from enabling_kgrag import load_kg
from enabling_kgrag.templates import Template
from enabling_kgrag.templates.instance_model import json_bytes
from enabling_kgrag.verbalisation import Lexicon
from enabling_kgrag.verbalisation.backends import ControlledBackend, OllamaBackend
from enabling_kgrag.verbalisation.pipeline import PipelineConfig, canonical_baseline, run_instance, summarize
from enabling_kgrag.verbalisation.review import human_metrics
from enabling_kgrag.verbalisation.semantic import label_cache

ROOT = Path("essai-14-formal-framework-alignment")
PREV_A = next(ROOT.glob("14-A-*"))
PREV_C = next(ROOT.glob("14-C-*"))
GRAPHS = {
    "org": "essai-02-queryfy-local/upstream/org.ttl",
    "org-negative": "essai-05-q2forge/org-jointure-negative.ttl",
    "nobel-small": "essai-08-macos-nobel/nobel/extraits/nobel-small.nt",
    "nobel-full": "essai-08-macos-nobel/nobel/sources/nobel.nt",
}
GUIDE = Path("essai-12-competency-questions/12-A-template-model/templates/year-category.json")


def study_inputs():
    raw = json.loads(gzip.decompress((PREV_C/"outputs/study.json.gz").read_bytes()))
    templates = {}
    archived = PREV_A/"outputs/instances.jsonl"
    for line in archived.read_text().splitlines():
        template = Template.from_document(json.loads(line)["template"])
        templates.setdefault(template.template_id, template)
    template = Template.from_document(json.loads(GUIDE.read_bytes()))
    templates[template.template_id] = template
    grouped = {name: {} for name in GRAPHS}
    for scope in raw["populations"]:
        name = scope["fixture"]
        for profile in scope["profiles"]:
            for entry in profile["records"]:
                row = entry["instance"]
                grouped[name][row["instance_id"]] = row, [["14-C", "profile"]]
    for name, result in raw["negative_comparison"].items():
        for arm in result["rows"]:
            for candidate in arm["report"]["candidates"]:
                if candidate["status"] == "verified_negative":
                    row = candidate["instance"]
                    _, origins = grouped[name].setdefault(row["instance_id"], (row, []))
                    origins.append(["14-C", arm["strategy"], arm["seed"]])
    return templates, grouped


def common_slice(group):
    strata = {}
    for key, (row, _) in sorted(group.items()):
        strata.setdefault((row["answerability"], len(row["answer_variables"])), key)
    # A bounded, reproducible representative from each major status, with a second arity where available.
    positive = [key for (status, _), key in sorted(strata.items()) if status == "positive"]
    negative = [key for (status, _), key in sorted(strata.items()) if status == "verified_negative"]
    return sorted(set(positive[-2:] + negative[:1]))


def report_metrics(reports):
    attempts = [attempt for row in reports for attempt in row["attempts"]]
    decisions = Counter(a["validation"]["decision"] for a in attempts if "validation" in a)
    generation = Counter(a["generation"]["status"] for a in attempts)
    recovered = sum(any(a["attempt"] and a["validation"]["decision"] == "accept"
                        for a in row["attempts"] if "validation" in a) for row in reports)
    recovered = int(recovered)
    return {**summarize(reports), "attempts": len(attempts), "generation_statuses": dict(generation),
            "automatic_decisions": dict(decisions), "instances_recovered_after_retry": recovered,
            "textual_entailment": dict(Counter(a["validation"]["textual_entailment"]["status"]
                                              for a in attempts if "validation" in a)),
            "independent_parse": dict(Counter(a["validation"]["semantic_parse"]["status"]
                                              for a in attempts if "validation" in a)),
            "human": human_metrics(reports)}


def main(destination, endpoint=None):
    templates, groups = study_inputs()
    runs, originals, selected = {}, {}, {}
    config_modes = ("automatic", "semi_automatic", "systematic")
    for fixture, group in groups.items():
        kg = load_kg(GRAPHS[fixture])
        lexicon = Lexicon(kg.graph)
        context = label_cache(lexicon)
        keys = common_slice(group) if endpoint else sorted(group)
        selected[fixture] = keys
        backend = (OllamaBackend("gemma3:1b", endpoint=endpoint, max_tokens=192, temperature=0, timeout=100)
                   if endpoint else ControlledBackend())
        for key in keys:
            reference, lineage = group[key]
            assert reference["graph_fingerprint"] == kg.metadata["graph_sha256"]
            template = templates[reference["template_id"]]
            originals[key] = {"fixture": fixture, "origins": lineage,
                              "canonical": canonical_baseline(template, reference, lexicon)}
            arms = (("llm_first", PipelineConfig("automatic", 1, 1, 14)),
                    ("llm_retry", PipelineConfig("automatic", 1, 2, 14))) if endpoint else (
                        (mode, PipelineConfig(mode, 2, 2, 14)) for mode in config_modes)
            for name, config in arms:
                result = run_instance(template, reference, lexicon, backend, config, context=context,
                                      measure=bool(endpoint))
                result["fixture"] = fixture
                result["origins"] = lineage
                runs.setdefault(name, []).append(result)
                if endpoint:
                    print(fixture, key, name, [a["generation"]["status"] for a in result["attempts"]], flush=True)
        print(fixture, len(keys), "references", flush=True)
    metrics = {arm: report_metrics(rows) for arm, rows in runs.items()}
    document = {"population": selected, "canonical": originals, "arms": runs, "metrics": metrics,
                "configuration": {"backend": "gemma3:1b" if endpoint else "controlled-english-v1",
                                  "seed": 14, "local_endpoint": endpoint}}
    destination.write_bytes(gzip.compress(json_bytes(document), mtime=0))

if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else None)
