"""Audit stored 14-F runs without running new KGQA predictions."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import permutations, product
import json
import logging
from pathlib import Path
from random import Random
from statistics import mean

from rdflib import Variable

from enabling_kgrag import load_kg
from enabling_kgrag.dataset import evaluation_inputs
from enabling_kgrag.dataset.partition import _components
from enabling_kgrag.evaluation.kgqa_baselines import PublicLinker
from enabling_kgrag.patterns.model import decode_term
from enabling_kgrag.templates import Template
from enabling_kgrag.verbalisation.controlled_language import HEADS
from enabling_kgrag.verbalisation.semantic import compare_contracts, contract_of

HERE = Path(__file__).resolve().parents[1]
FRAMEWORK = HERE.parent / "essai-14-formal-framework-alignment"
F = next(FRAMEWORK.glob("14-F-*"))
E = next(FRAMEWORK.glob("14-E-*/suivi-linux/rejeu-14e/dataset"))
ROOT = HERE.parent
SOURCES = ("essai-02-queryfy-local/upstream/org.ttl", "essai-05-q2forge/org-jointure-negative.ttl",
           "essai-08-macos-nobel/nobel/extraits/nobel-small.nt", "essai-08-macos-nobel/nobel/sources/nobel.nt")


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream]


def structural_bindings(reference, parsed):
    """Align parameter slots without consulting their values or variable spellings."""
    template = Template.from_document(reference["metadata"]["template"])
    roles = tuple(template.parameter_variables)
    input_vars = tuple(parsed.parameters)
    other_vars = {t for triple in parsed.triples for t in triple if isinstance(t, Variable)}
    other_vars -= set(parsed.columns) | set(input_vars)
    pairs = []
    if (len(roles), len(template.existential_variables), len(template.answer_variables)) != (
        len(input_vars), len(other_vars), len(parsed.columns)
    ):
        return pairs
    for target_params, target_other in product(permutations(input_vars), permutations(sorted(other_vars))):
        mapping = dict(zip((*roles, *template.existential_variables, *template.answer_variables),
                           (*target_params, *target_other, *parsed.columns), strict=True))
        candidate_triples = {tuple(mapping.get(t, t) for t in triple) for triple in template.triples}
        original_guards = {(mapping[g.variable], g.kind, g.value) for g in template.guards}
        if candidate_triples == set(parsed.triples) and original_guards == set(parsed.guards):
            pairs.append({str(role): parsed.parameters[mapping[role]] for role in roles})
    return pairs


def interval(components, deltas):
    blocks = [[deltas[i] for i in sorted(ids)] for ids in components]
    rng = Random(15)
    values = sorted(mean(v for block in rng.choices(blocks, k=len(blocks)) for v in block)
                    for _ in range(5000))
    return {"components": len(blocks), "max_component": max(map(len, blocks)),
            "changed_components": sum(any(block) for block in blocks),
            "delta": mean(deltas.values()), "percentile_95": [values[125], values[4874]],
            "replicates": 5000, "seed": 15}


def score_from_runs(runs):
    data = defaultdict(list)
    for r in runs:
        if r["mode"] == "oracle":
            data[r["instance_id"], r["features"]["context"]].append(r["score"]["exact_match"])
    return {i: mean(data[i, "context-1"]) - mean(values)
            for (i, phase), values in data.items() if phase == "context-0"}


def main():
    logging.getLogger("rdflib.term").setLevel(logging.ERROR)
    blind, refs = [rows(E / name) for name in ("evaluation.jsonl", "supervision.jsonl")]
    assert evaluation_inputs(refs) == blind
    r14f = read(F / "resultats.json")
    for filename, digest in r14f["dataset_sha256"].items():
        assert sha256((E / filename).read_bytes()).hexdigest() == digest
    snapshot_linkers = {}
    for path in SOURCES:
        kg = load_kg(ROOT / path)
        snapshot_linkers[kg.metadata["graph_sha256"]] = PublicLinker(kg.graph)
    variants, instances, role_outcome = {}, {}, Counter()
    structure_outcome, ablation = Counter(), Counter()
    by_head, by_alias = defaultdict(set), defaultdict(set)
    for ref, public in zip(refs, blind, strict=True):
        m = ref["metadata"]
        ident, formulation = m["instance_id"], m["formulation_id"]
        instances[ident] = ref
        if formulation in variants:
            continue
        variants[formulation] = ref
        linker = snapshot_linkers[public["snapshot"]]
        parsed = linker.parse(public["q"])
        matches = structural_bindings(ref, parsed)
        expected = {role: decode_term(term) for role, term in ref["Eq"].items()}
        outcome = ("unique_correct" if matches == [expected] else "ambiguous_alignment" if len(matches) > 1
                   else "wrong_binding" if matches else "structure_mismatch")
        structure_outcome[outcome] += 1
        role_outcome[ident, outcome] += 1
        head = next((h for h in HEADS if public["q"].startswith(h)), "other")
        by_head[head].add(formulation)
        if head in HEADS:
            # One content-preserving change to the interrogative wrapper; leave all RDF clauses intact.
            perturbed = "Report " + public["q"][len(head):]
            try:
                linker.parse(perturbed)
            except ValueError:
                ablation["wrapper_unsupported"] += 1
            else:
                ablation["wrapper_supported"] += 1
        for source in {a["source"] for a in m["aliases"]["entries"]} & {"nobel-category-v1", "opaque_award_alias"}:
            by_alias[source, m["answerability"]].add(ident)
    runs = rows(F / "predictions/runs.jsonl")
    deltas = score_from_runs(runs)
    assert set(deltas) == instances.keys()
    bootstrap = {}
    for key, fields in (("lineage", {"instance", "lineage"}), ("lineage_and_question", {"instance", "lineage", "question"})):
        units = [{r["metadata"]["instance_id"] for r in group} for group in _components(refs, fields)]
        bootstrap[key] = interval(units, deltas)
    scope = {}
    for context in ("context-0", "context-1", "full"):
        selected = [r["score"] for r in runs if r["mode"] == "oracle" and r["features"]["context"] == context]
        positives = [s for s in selected if s["positive_reference"]]
        answered_pos = [s for s in positives if s["status"] == "answered"]
        scope[context] = {"all": len(selected), "answered": sum(s["status"] == "answered" for s in selected),
                          "exact": sum(s["exact_match"] for s in selected), "positive": len(positives),
                          "answered_positive": len(answered_pos), "verified_sufficient": sum(s.get("sufficient", False)
                                                                                           for s in answered_pos)}
    output = {"references_unchanged": True, "public_projection_equal": True,
              "records": len(refs), "instances": len(instances),
              "role_alignment": {"formulations": dict(structure_outcome),
                                 "instances": dict(Counter(outcome for _, outcome in role_outcome)),
                                 "technical_role_metric_14f": r14f["el"]["exact"]},
              "grammar": {"head_counts": {k: len(v) for k, v in by_head.items()},
                          "exact_unique_questions": len({r["q"] for r in variants.values()}),
                          "wrapper_probe": dict(ablation)},
              "alias_counts": [{"source": s, "answerability": a, "instances": len(v)} for (s,a),v in sorted(by_alias.items())],
              "evaluation_denominators": scope, "cluster_bootstrap_progressive_difference": bootstrap}
    (HERE / "controles/scientific-audit.json").write_text(json.dumps(output, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
