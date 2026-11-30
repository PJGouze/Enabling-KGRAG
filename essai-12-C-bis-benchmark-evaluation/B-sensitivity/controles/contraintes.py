"""Paired P04 contrast from frozen 12-C reference groundings."""

from collections import defaultdict

from enabling_kgrag import load_kg
from enabling_kgrag.evaluation import evaluate

from population import GRAPHS, HERE, ROOT, digest, dump, read


def main():
    source = ROOT / "essai-12-competency-questions/12-C-instantiation/controles/references-12a-09d.json"
    paired = defaultdict(dict)
    for row in read(source):
        paired[row["graph"], row["case"]][row["kind"]] = row["instance"]
    results = []
    graphs = {}
    for (graph, case), pair in sorted(paired.items()):
        if not {"relational_control", "frozen_reference"} <= pair.keys():
            continue
        relational, typed = pair["relational_control"], pair["frozen_reference"]
        assert relational["parameters"] == typed["parameters"]
        if graph not in graphs:
            graphs[graph] = load_kg(ROOT / GRAPHS[graph])
        contrast = {"graph": graph, "case": case, "arms": {}}
        for label, row in (("relational", relational), ("typed", typed)):
            metrics = evaluate(graphs[graph], [row])["metrics"]
            contrast["arms"][label] = {
                "instance_id": row["instance_id"],
                "size_profile": metrics["M01"]["value"],
                "answer_status": row["completeness_status"]["answers"],
                "answer_count": row["answer_cardinality"],
                "witness_bindings": row["evidence_binding_count"],
            }
        results.append(contrast)
    dump(HERE / "controles/P04-contraintes.json", {"source_sha256": digest(source), "pairs": results})


if __name__ == "__main__":
    main()
