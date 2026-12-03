"""Freeze the original Linux reports and audit the extension before partitioning."""
from collections import Counter, defaultdict
from copy import deepcopy
from math import sqrt
import json
from pathlib import Path
import sys

from rdflib import Variable

from enabling_kgrag.dataset.partition import normalize
from enabling_kgrag.patterns.model import decode_term
from enabling_kgrag.sampling.capacity_composer import fingerprint
from enabling_kgrag.verbalisation.semantic import contract_of, signature

HERE = Path(__file__).resolve().parents[1]
FRAMEWORK = HERE.parents[1]
HISTORICAL = next(FRAMEWORK.glob("14-D-verbalisation-*"))
LINUX = next(FRAMEWORK.glob("14-D-bis-*"))
sys.path.insert(0, str(HISTORICAL / "controles"))
from experiment import study_inputs


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def identity(report):
    return report["lineage"]["instance_id"]


def without_costs(report):
    result = deepcopy(report)
    result.pop("costs", None)
    for attempt in result["attempts"]:
        attempt.pop("seconds", None)
    return result


def association(rows):
    a = sum(alias and negative for alias, negative in rows)
    b = sum(alias and not negative for alias, negative in rows)
    c = sum(not alias and negative for alias, negative in rows)
    d = sum(not alias and not negative for alias, negative in rows)
    denominator = sqrt((a + b) * (a + c) * (b + d) * (c + d))
    return {"has_alias": {"verified_negative": a, "positive": b},
            "without_alias": {"verified_negative": c, "positive": d},
            "phi": (a*d - b*c)/denominator if denominator else None}


def accepted(report):
    return [c for c in report["candidates"] if c["automatic"] == c["status"] == "accept"]


def audit(rows, signatures):
    instances = [r for r in rows if accepted(r)]
    strata = {"all": instances}
    strata.update({name: [r for r in instances if r["fixture"] == name]
                   for name in sorted({r["fixture"] for r in instances})})
    sources = ("nobel-category-v1", "opaque_award_alias")
    aliases = {}
    for scope, selected in strata.items():
        aliases[scope] = {}
        for source in sources:
            associations = []
            for report in selected:
                entries = report["lexical_context"]
                used = any(entry["source"] == source for entry in entries)
                negative = report["lineage"]["answerability"] == "verified_negative"
                associations.append((used, negative))
            aliases[scope][source] = association(associations)

    questions, exact_texts = defaultdict(list), set()
    for report in instances:
        for candidate in accepted(report):
            question = candidate["text"]
            exact_texts.add(question)
            questions[normalize(question)].append((identity(report), candidate["id"]))
    collisions = []
    for question, items in questions.items():
        identifiers = {i for i, _ in items}
        if len(identifiers) > 1:
            collisions.append({"normalized_text_sha256": fingerprint(question), "instance_ids": sorted(identifiers),
                               "formulation_ids": sorted({q for _, q in items}),
                               "distinct_grounded_contracts": len({signatures[i] for i in identifiers})})
    return {"selected_instances": len(rows), "accepted_instances": len(instances),
            "accepted_formulations": sum(len(accepted(r)) for r in instances),
            "exact_unique_questions": len(exact_texts), "normalized_unique_questions": len(questions),
            "answerability": dict(Counter(r["lineage"]["answerability"] for r in instances)),
            "lexical_withheld": dict(Counter(r["lineage"]["answerability"] for r in rows
                                            if any(a["generation"].get("reason") == "lexical_context_withheld"
                                                   for a in r["attempts"]))),
            "alias_association": aliases,
            "cross_instance_collisions": sorted(collisions, key=lambda group: group["normalized_text_sha256"]),
            "cross_contract_collision_count": sum(group["distinct_grounded_contracts"] > 1 for group in collisions)}


def main():
    frozen = read(LINUX / "outputs/controlled-replay.json")
    rerun = read(HERE / "rejeu-14d-bis/outputs/controlled-replay.json")
    previous = {identity(r): r for r in frozen}
    repeated = {identity(r): r for r in rerun if r["fixture"] != "nobel-full"}
    if (previous.keys() != repeated.keys()
            or any(without_costs(previous[i]) != without_costs(repeated[i]) for i in previous)):
        raise ValueError("Current code differs from frozen Linux reports on the common set")
    full = [r for r in rerun if r["fixture"] == "nobel-full"]
    combined = [*frozen, *full]
    templates, groups = study_inputs()
    signatures = {}
    for group in groups.values():
        for ident, (reference, _) in group.items():
            template = templates[reference["template_id"]]
            params = {Variable(k): decode_term(v) for k, v in reference["parameters"].items()}
            signatures[ident] = fingerprint(signature(contract_of(template, params), grounded=True))
    report = {"original_linux": audit(frozen, signatures), "extended_linux": audit(combined, signatures),
              "common_reports_identical_except_costs": len(previous),
              "new_nobel_full_reports": len(full),
              "excluded": [{"instance_id": identity(r), "fixture": r["fixture"],
                            "answerability": r["lineage"]["answerability"],
                            "decisions": sorted(c["status"] for c in r["candidates"])}
                           for r in combined if not accepted(r)]}
    if (report["original_linux"]["accepted_instances"], report["original_linux"]["accepted_formulations"]) != (78, 156):
        raise ValueError("Unexpected frozen Linux baseline")
    write(HERE / "outputs/prepartition-audit.json", report)
    write(HERE / "rejeu-14d-bis/merged-controlled-replay.json", combined)


if __name__ == "__main__":
    main()
