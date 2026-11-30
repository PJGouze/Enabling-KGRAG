"""Independently replay archived answers and witnesses using RDFLib."""

from itertools import combinations
import json

from rdflib import Variable
from rdflib.plugins.sparql.evaluate import evalBGP
from rdflib.plugins.sparql.sparql import QueryContext

from enabling_kgrag import load_kg
from enabling_kgrag.evaluation.complexity import contract
from enabling_kgrag.patterns.model import decode_term
from inventorier import ARCHIVE, GRAPHS, ROOT
from rejouer import save, HERE


def run_query(kg, patterns, values, root):
    ordered = sorted(patterns, key=lambda triple: -sum(not isinstance(t, Variable) or t in values for t in triple))
    context = QueryContext(kg.graph, initBindings=values)
    answers, proofs = set(), set()
    for row in evalBGP(context, ordered):
        answer = row.get(root)
        if answer is None:
            continue
        answers.add(answer)
        proofs.add((answer, frozenset(tuple(row[t] if isinstance(t, Variable) else t for t in triple)
                                      for triple in patterns)))
    return answers, proofs


def main():
    reference_path = ARCHIVE / "controles/references-12a-09d.json"
    fixtures = json.loads(reference_path.read_text())
    outputs = []
    for name, path in GRAPHS.items():
        kg = load_kg(ROOT / path)
        for record in (r for r in fixtures if r["graph"] == name):
            row = record["instance"]
            if not row["answer_query"]:
                outputs.append({"graph": name, "case": record["case"], "status": "unsupported"})
                continue
            triples, tables, [root] = contract(row["answer_query"])
            values = {Variable(k): decode_term(v) for k, v in row["parameters"].items()}
            assert all(len(table) == 1 and table[0] == values for table in tables)
            answers, proofs = run_query(kg, triples, values, root)
            gold_answers = {decode_term(term) for term in row["answers"]}
            gold_proofs = {
                (decode_term(group["answer"]), frozenset(tuple(map(decode_term, triple)) for triple in proof))
                for group in row["evidence_by_answer"] for proof in group["proofs"]
            }
            assert row["graph_fingerprint"] == kg.metadata["graph_sha256"]
            assert row["completeness_status"]["answers"] == "exact" and answers == gold_answers
            assert gold_proofs <= proofs
            if row["completeness_status"]["evidence_export"] == "exact":
                assert gold_proofs == proofs
            output = {"graph": name, "case": record["case"], "kind": record["kind"],
                      "status": "exact", "answers": len(answers), "proofs": len(proofs)}
            if name.startswith("org") and answers:
                # This control allows every nonempty proper subset that still binds
                # the projected answer. Fixed inputs and RDF term equality are retained.
                subqueries = [subset for size in range(1, len(triples))
                              for subset in combinations(triples, size) if any(root in t for t in subset)]
                output["M13_control"] = {
                    "subqueries_enumerated": len(subqueries),
                    "has_equal_answer_subset": any(run_query(kg, subset, values, root)[0] == answers
                                                   for subset in subqueries),
                }
            outputs.append(output)
        print(name, flush=True)
    save(HERE / "controles/references.json", outputs)


if __name__ == "__main__":
    main()
