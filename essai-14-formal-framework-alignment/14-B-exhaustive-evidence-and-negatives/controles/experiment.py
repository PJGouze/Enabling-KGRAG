"""Re-run the frozen 14-A cases and archive finite negative-generation jobs."""
from dataclasses import asdict, replace
import json
from pathlib import Path
import sys

from rdflib import Variable

from enabling_kgrag import load_kg, ValidationBudget
from enabling_kgrag.patterns.model import decode_term
from enabling_kgrag.templates import Template
from enabling_kgrag.templates.instance_model import json_bytes
from enabling_kgrag.templates.negatives import NegativePolicy, generate_negatives
from enabling_kgrag.templates.reference import ReferenceBudget, instantiate_reference
from enabling_kgrag.validation import Matcher

PREVIOUS = next(Path("essai-14-formal-framework-alignment").glob("14-A-*"))
GRAPHS = {
    "org": "essai-02-queryfy-local/upstream/org.ttl",
    "org-negative": "essai-05-q2forge/org-jointure-negative.ttl",
    "nobel-small": "essai-08-macos-nobel/nobel/extraits/nobel-small.nt",
    "nobel-full": "essai-08-macos-nobel/nobel/sources/nobel.nt",
}
BUDGET = ReferenceBudget(search=ValidationBudget(bindings=512, states=12000), max_retained_bindings=64)
NEGATIVE = NegativePolicy(max_substitutions=1, max_candidates_per_parent=8, max_candidates=8, seed=14)

def main(out, measure):
    frozen = [json.loads(line) for line in (PREVIOUS / "outputs/instances.jsonl").read_text().splitlines()]
    references, negatives = [], {}
    for name, path in GRAPHS.items():
        kg = load_kg(path)
        matcher = Matcher(kg.graph)
        parent = None
        for row in (r for r in frozen if r["fixture"] == name):
            previous = row["instance"]
            template = Template.from_document(row["template"])
            params = {Variable(v): decode_term(t) for v, t in previous["parameters"].items()}
            record = instantiate_reference(kg, template, params, BUDGET, matcher=matcher, measure=measure)
            assert record["reference_complete"], (name, row["case"], record["stop_reasons"], record["verification"])
            assert record["instance_id"] == previous["instance_id"]
            assert record["answers"] == [a if isinstance(a, list) else [a] for a in previous["answers"]]
            assert record["counts"]["distinct_witnesses"] == previous["distinct_evidence_count"]
            references.append({"fixture": name, "case": row["case"], "instance": record})
            print(name, row["case"], record["answerability"], record["counts"],
                  "Ga", record["answer_graph"]["triple_count"], flush=True)
            if name == "nobel-full" and row["case"] == "year-category":
                assert record["counts"]["answer_tuples"] == record["counts"]["distinct_witnesses"] == 198
                assert record["counts"]["retained_bindings"] == 64
                assert record["completeness"]["witness_index"] == "lower_bound"
                no_retention = instantiate_reference(kg, template, params, replace(BUDGET, max_retained_bindings=0),
                                                     matcher=matcher, measure=measure)
                assert no_retention["answer_graph"] == record["answer_graph"]
                references.append({"fixture": name, "case": "year-category-retention-zero",
                                   "instance": no_retention})
            if (name == "org" and len(record["answer_variables"]) == 1) or (
                name.startswith("nobel") and row["case"] == "N04"
            ):
                parent = (template, params)
        if parent:
            template, params = parent
            negs = generate_negatives(kg, template, [params], NEGATIVE, BUDGET, measure=measure)
            if name == "org":
                assert negs["status_counts"]["verified_negative"] > 0
            assert all(not candidate["instance"]["answers"] and
                       candidate["instance"]["answer_graph"]["triples"] == []
                       for candidate in negs["candidates"] if candidate["status"] == "verified_negative")
            negatives[name] = negs
            print(name, "perturbations", negs["status_counts"], negs["negative_capacity"], flush=True)
    out.write_bytes(json_bytes({"budget": asdict(BUDGET), "negative_policy": asdict(NEGATIVE),
                               "references": references, "negative_jobs": negatives}))

if __name__ == "__main__":
    main(Path(sys.argv[1]), "--measure" in sys.argv[2:])
