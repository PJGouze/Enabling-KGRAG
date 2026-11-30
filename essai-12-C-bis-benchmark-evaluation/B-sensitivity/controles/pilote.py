"""Equal-template-budget development controls, separate from the frozen-pool arm."""

from collections import Counter
from dataclasses import replace
from random import Random
from time import perf_counter

from enabling_kgrag import load_kg
from enabling_kgrag.configuration import ValidationBudget
from enabling_kgrag.sampling import allocate_quotas
from enabling_kgrag.templates.catalogue import TemplateCatalogue
from enabling_kgrag.templates.instantiation import InstantiationConfig, instantiate_template
from enabling_kgrag.templates.model import Template
from enabling_kgrag.validation import Matcher

from comparer import select
from population import GRAPHS, HERE, ROOT, disposition, dump, read


def main():
    name = "nobel-small"
    metadata = read(HERE / f"populations/{name}-metadata.json")
    catalogue = TemplateCatalogue.load(ROOT / metadata["orientation_catalogue"]).document
    template_ids = set(metadata["selection"])
    entries = [{"family": catalogue["sources"][e["source"]]["family"], "entry": e}
               for e in catalogue["templates"] if e["template"]["template_id"] in template_ids]
    Random(12).shuffle(entries)
    budget = 12
    weights = dict.fromkeys({r["family"] for r in entries}, 1)
    quotas = allocate_quotas(weights, budget)
    uniform, _ = select(entries, quotas, budget, "B0")
    plan, allocation = select(entries, quotas, budget, "B2")
    kg = load_kg(ROOT / GRAPHS[name])
    matcher = Matcher(kg.graph)
    config = InstantiationConfig(discovery=ValidationBudget(bindings=600, states=5000),
                                 evidence=ValidationBudget(bindings=48, states=4000),
                                 max_tuples=256, max_instances_per_template=4, max_evidence_bindings=48,
                                 seed=12, strategy="sample_distinct")
    results, costs = {}, {}
    for arm, cohort, settings in (
        ("B0_pre", uniform, config),
        ("B2_pre", plan, config),
        ("P05_deterministic", plan, replace(config, strategy="deterministic")),
    ):
        started = perf_counter()
        accepted, traversals, decisions = {}, [], Counter()
        for candidate in cohort:
            template = Template.from_document(candidate["entry"]["template"])
            run = instantiate_template(kg, template, settings, matcher=matcher)
            for row in run.pop("instances"):
                reason = disposition(row)
                if reason == "pass":
                    accepted[row["instance_id"]] = candidate["family"]
                decisions[reason] += 1
            traversals.append(run)
        costs[arm] = perf_counter() - started
        results[arm] = {
            "template_ids": [run["template_id"] for run in traversals],
            "eligible_instances": accepted, "eligible_by_family": dict(Counter(accepted.values())),
            "dispositions": dict(decisions), "traversals": traversals,
        }
    dump(HERE / "controles/pilotes.json", {
        "graph": name, "stress": "development only, a single paired seed",
        "template_budget": budget, "target_template_quotas": quotas, "planned_template_allocation": allocation,
        "arms": results,
    })
    dump(HERE / "traces/pilotes-costs.json", {"seconds": costs})


if __name__ == "__main__":
    main()
