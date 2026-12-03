"""Measure agreement and person-time from actual paired reviewer worksheets."""
from collections import Counter
import csv
import json
from math import isfinite
from pathlib import Path
import sys

ORDINAL = ("naturalness_1_5", "fluency_1_5", "semantic_fidelity_1_5")
FLAGS = ("ambiguity", "unjustified_presupposition", "suspected_answer_disclosure")
TIMES = ("phase_1_seconds", "phase_2_seconds")


def rows(path):
    with path.open(newline="", encoding="utf-8") as file:
        data = list(csv.DictReader(file))
    by_id = {row["item_id"]: row for row in data}
    if len(by_id) != 24 or len(data) != 24:
        raise ValueError("Expected 24 unique pilot identifiers")
    return by_id


def estimate(pairs, ordinal):
    n = len(pairs)
    if not n:
        return {"paired": 0, "observed_exact": None, "kappa": None}
    left = Counter(a for a, _ in pairs)
    right = Counter(b for _, b in pairs)

    def cost(a, b):
        return abs(a-b)/4 if ordinal else int(a != b)

    observed = sum(cost(a, b) for a, b in pairs)/n
    expected = sum(cost(a,b)*i*j for a,i in left.items() for b,j in right.items())/n**2
    return {"paired": n, "observed_exact": sum(a==b for a,b in pairs)/n,
            "kappa": 1-observed/expected if expected else None}


def value(raw, ordinal):
    if ordinal:
        score = int(raw)
        if score not in range(1,6):
            raise ValueError("Ordinal data must be between 1 and 5")
        return score
    if raw not in ("yes", "no", "unclear"):
        raise ValueError("Expected yes, no or unclear")
    return raw


def aggregate(left, right):
    if left.keys() != right.keys() or any(left[k]["question"] != right[k]["question"] for k in left):
        raise ValueError("The two worksheets must cover the same items")
    reviewers = [{r["annotator"] for r in sheet.values() if r["annotator"]} for sheet in (left,right)]
    if not all(len(s)==1 for s in reviewers) or reviewers[0] == reviewers[1]:
        raise ValueError("Each sheet needs one distinct reviewer code")
    metrics = {}
    for field in ORDINAL + FLAGS:
        ordinal = field in ORDINAL
        pairs = [(value(left[k][field], ordinal), value(right[k][field], ordinal)) for k in left
                 if left[k][field] and right[k][field]]
        metrics[field] = estimate(pairs, ordinal)
    phases = {}
    for field in TIMES:
        values = [float(r[field]) for sheet in (left,right) for r in sheet.values() if r[field]]
        if any(not isfinite(s) or s<0 for s in values):
            raise ValueError("Timing values must be finite nonnegative numbers")
        phases[field] = {"observations": len(values), "person_seconds": sum(values) if values else None}
    return {"agreement": metrics, "timing": phases}


if __name__ == "__main__":
    print(json.dumps(aggregate(*(rows(Path(arg)) for arg in sys.argv[1:])), indent=2))
