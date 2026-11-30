"""Export all scientific metric cards with the local implementation status."""

import json
import re

from enabling_kgrag.evaluation.registry import DEFERRED, IMPLEMENTED, SYSTEM
from inventorier import HERE, ROOT

UNITS = [
    "formal query", "grounded instance", "rooted query graph", "grounded instance",
    "grounded parent", "formal query", "gold mention", "labelled item",
    "test item", "partition distribution", "audited item", "observed rating or paired item",
    "grounded query", "independent universe key", "grounded instance or declared plan unit",
    "item in common partition", "joint input tuple per template and snapshot", "binding or witness per answer",
    "test item", "stage entrant", "scored prediction", "retrieved triple or required witness",
    "item under pinned reader", "answer-correct prediction", "matched question",
    "declared question, entity or seed", "eligible item", "prediction–gold comparison",
]
DENOMINATORS = [
    "Supported queries for operator frequencies.", "Distinct labels; report sample size.",
    "Items with a compatible rooted class in the declared population.", "Grounded instances.",
    "Grounded parents for the mean.", "None for a per-query log score.", "Eligible gold references for gap.",
    "Items in the mutually exclusive alphabet.", "Test items.", "Normalized train and test weights.",
    "Audited items, with stratum weights if applicable.", "Observed ratings or paired rated items.",
    "Grounded queries with a completed search, for any aggregate.", "Unique declared reference keys.",
    "Output count for TV; sum of allocated quotas for fulfilment.", "Normalized observed and reference masses.",
    "None for counts per template.", "Decidable annotated witnesses for the pass rate.",
    "Test items.", "Stage entrants in the same unit and stratum.", "Eligible examples or score-specific totals.",
    "Retrieved/relevant evidence size, or decidable examples for witness rates.",
    "Eligible items for the named reader.", "Answer-correct predictions with decidable evidence.",
    "Distinct POS sequences; retain matched question count.", "Count of declared units.",
    "Eligible records.", "Chosen answer scoring denominator.",
]
PARTIAL = {
    "M01": "Simple local SELECT/BGP/VALUES. Unsupported operators are outside the comparable denominator.",
    "M02": "Domain labels are optional. Historical topology labels are joined from the graph catalogue.",
    "M03": "Requires GrailQA++ compatible class annotations. EKA-M03 is a separate local rooted profile.",
    "M04": "RDF term-kind scheme. Cardinality is censored on incomplete answer sets.",
    "M08": "Template, topology and RDF answer type. Missing topology labels remain unknown.",
    "M14": "Historical reference contracts form a targeted universe, with positive ORG reused on ORG-negative.",
    "M15": "Validated on protocol fixtures. Historical instances lack linked quotas in compatible units.",
    "M16": "Validated on labelled fixtures. Historical portfolios lack an independent reference distribution.",
    "M17": "Uses frozen 12-C traversal records, retaining raw and quotient counts separately.",
    "M18": "Checks exported local witnesses. Internal unsupported guards require a compatible contract.",
    "M20": "Historical result covers raw-tuple retention per traversal and portfolio.",
}


def main():
    source = ROOT / "docs/benchmark-evaluation/METRICS.md"
    cards = re.split(r"^## (M\d+) · (.+)$", source.read_text(), flags=re.MULTILINE)
    entries = []
    for index, (metric, name, body) in enumerate(zip(cards[1::3], cards[2::3], cards[3::3])):
        heading = r"^\*\*([^\n]+?)\.\*\*\s+([^\n]+)"
        sections = dict(re.findall(heading, body, re.MULTILINE))
        definition = sections["Definition and calculation"]
        entries.append({
            "id": metric, "name": name,
            "definition": definition, "formula": definition,
            "references": body.strip().splitlines()[0],
            "nature": "system_conditional" if metric in SYSTEM else
            "process" if metric in ("M15", "M17", "M20") else "intrinsic",
            "unit": UNITS[index], "denominator": DENOMINATORS[index],
            "inputs_and_method": sections["Required data and procedure"],
            "limits": sections["Interpretation and limits"],
            "parameters": re.findall(r"P\d\d", sections["Associated controls"]),
            "implementation_status": "implemented_with_annotations" if metric in IMPLEMENTED else
            "incompatible" if metric == "M10" else "deferred",
            "local_scope_or_reason": PARTIAL.get(metric, DEFERRED.get(metric)),
        })
    assert len(entries) == 28
    path = HERE / "metric-registry.json"
    path.write_text(json.dumps({"schema_version": "0.1.0", "scientific_version": "2026-11-30",
                                "metrics": entries}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
