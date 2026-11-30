"""Evaluate the complete archived pool on the same declared coverage keys."""

from enabling_kgrag import load_kg
from enabling_kgrag.evaluation import evaluate

from rejouer import B, HERE, KG, read, write


if __name__ == "__main__":
    kg = load_kg(KG)
    pool = read(B / "populations/nobel.json.gz")
    result = evaluate(kg, pool, annotations={
        "oracle": read(HERE / "configurations/univers.json"),
        "eligibility_field": "eligible",
        "distribution": {"field": "family", "reference": read(HERE / "configurations/reference.json")},
    }, capacities=read(B / "populations/nobel-capacites.json.gz"))
    write(HERE / "evaluations/historical-pool.json.gz", result)
