"""Optional local model replay of the immutable 16-C cohort and challenge cases."""
import argparse
from collections import Counter
import importlib.util
import json
import logging
from pathlib import Path
import sys
from time import perf_counter

from rdflib import Variable

from controls import new_cases
from study import B, D, HERE, ROOT, SEED, population, resolve, verdict_table, write
from enabling_kgrag import load_kg
from enabling_kgrag.patterns.model import decode_term
from enabling_kgrag.sampling.capacity_composer import fingerprint
from enabling_kgrag.verbalisation.free_form import LocalFreeForm, assess, public_frame
from enabling_kgrag.verbalisation.lexical_resources import LayeredLexicon
from enabling_kgrag.verbalisation.lexicon import Lexicon
from enabling_kgrag.verbalisation.pipeline import SAFE_DIAGNOSTICS
from enabling_kgrag.verbalisation.semantic import compare_contracts, contract_of, label_cache, read_frame

INSTRUCTION = """Return one natural English question. Retain all ordered answer roles,
input identities, edges with their direction, shared referents, class constraints,
and effective RDF guards. Preserve literals. Avoid adding assumptions or actual answers.
If a controlled question is present, rephrase it naturally without changing its meaning.
In textual SELECT, symbolic terms refer only to the supplied surface-label legend.
GUARD lines describe mandatory conditions. Return a question without commentary."""


def textual_contract(frame, lexical):
    """Build a non-executable SPARQL-style rendering with symbolic constants."""
    terms, legend = {}, {}
    label_for = {(entry["role"], fingerprint(entry["term"])): entry["label"] for entry in lexical}

    def variable(name):
        return "?" + "_".join(name.split())

    def term(doc, role):
        if doc["kind"] == "variable":
            return variable(doc["value"])
        key = fingerprint(doc)
        symbol = terms.setdefault(key, f":t{len(terms) + 1}")
        legend.setdefault(symbol, {})[role] = label_for[role, key]
        return symbol

    clauses, guards = [], []
    for obligation in frame["obligations"]:
        kind = obligation["kind"]
        if kind == "parameter":
            clauses.append(f"VALUES {variable(obligation['variable'])} {{ {term(obligation['term'], 'entity')} }}")
        elif kind in ("type", "relation"):
            s, p, o = obligation["triple"]
            predicate = "rdf:type" if kind == "type" else term(p, "predicate")
            clauses.append(" ".join((term(s, "entity"), predicate, term(o, "class" if kind == "type" else "entity"))) + " .")
        elif kind == "guard":
            guards.append("GUARD " + variable(obligation["variable"]) + " " + obligation["guard"]
                          + " " + json.dumps(obligation["value"], ensure_ascii=False))
    projection = " ".join(map(variable, frame["answer_variables"]))
    return {"text": "SELECT DISTINCT " + projection + " WHERE {\n  " + "\n  ".join(clauses + guards) + "\n}",
            "legend": legend, "variable_interpretation": frame["variable_interpretation"]}


def generator_input(method, frame, lexical, question):
    labels = sorted({entry["label"] for entry in lexical})
    if method == "M1":
        return {"semantic_frame": public_frame(frame, lexical), "public_labels": labels}
    if method == "M2":
        return {"controlled_question": question, "public_labels": labels}
    if method == "M3":
        return {"textual_contract": textual_contract(frame, lexical), "public_labels": labels}
    raise ValueError("Invalid generator method")


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def private_environment():
    old = load_module("archive_14d_experiment", D / "controles/experiment.py")
    templates, groups = old.study_inputs()
    bis = next((ROOT / "essai-16-final-experiments").glob("A-bis-*"))
    sys.path.insert(0, str(bis / "controles"))
    lex_study = load_module("archive_16a_lexical", bis / "controles/experiment.py")
    local_lexicons = {}
    local_templates = {}
    local_references = {}
    for graph_name in ("nobel", "wikidata", "opencitations"):
        frozen_result, refs, documents, _ = lex_study.frozen(graph_name)
        kg = load_kg(ROOT / frozen_result["source"])
        local, _ = lex_study.base_resources(graph_name)
        external = []
        if graph_name in lex_study.BOUNDS:
            external, _ = lex_study.resource(bis / "captures" / graph_name, graph_name, "approved-L2-" + graph_name)
        lexicon = LayeredLexicon(kg.graph, resources=[*local, *external])
        local_lexicons[(False, graph_name)] = lexicon, label_cache(lexicon)
        local_templates.update(documents)
        local_references.update(refs)
    for graph_name, path in old.GRAPHS.items():
        kg = load_kg(ROOT / path)
        lexicon = Lexicon(kg.graph)
        local_lexicons[(True, graph_name)] = lexicon, label_cache(lexicon)

    def inputs(item):
        pilot = item.get("pilot", False)
        name = item["snapshot_fixture"]
        identity = item["instance_id"]
        frame, lexical = resolve(item["semantic_frame"]), resolve(item["lexical_context"])
        reference = groups[name][identity][0] if pilot else local_references[identity]
        expected_hash = item["lineage"]["reference_sha256"] if pilot else item["reference_sha256"]
        if fingerprint(reference) != expected_hash:
            raise ValueError(f"Native reference differs for {identity}")
        template = (templates if pilot else local_templates)[reference["template_id"]]
        expected = contract_of(template, {Variable(k): decode_term(v) for k, v in reference["parameters"].items()})
        if compare_contracts(expected, read_frame(frame)) != "canonical_identity":
            raise ValueError(f"Native contract differs from archived frame for {identity}")
        lexicon, context = local_lexicons[(pilot, name)]
        return frame, lexical, expected, context, reference, lexicon

    return inputs


def run(method, model, item, inputs):
    started = perf_counter()
    if item["status"] == "blocked":
        return {"status": "ineligible", "reason": item["generation_attempt_reasons"], "attempts": []}
    question = resolve(item["accepted_controlled_formulations"][0]["text_pointer"])
    frame, lexical, *_ = inputs
    payload = generator_input(method, frame, lexical, question)
    attempts, notifications = [], []
    for index in range(2):
        data = payload | ({"authorized_diagnostics": notifications} if index else {})
        emission = model.call(INSTRUCTION, data, seed=SEED + index)
        attempt = {"attempt": index+1, "input_sha256": fingerprint(data), "generation": emission}
        attempts.append(attempt)
        if not emission.get("text"):
            break
        check = assess(emission["text"], *inputs, model, seed=SEED)
        attempt["assessment"] = check
        if check["decision"] == "accept":
            break
        notifications = sorted(set(check["baseline"]["feedback"]) & SAFE_DIAGNOSTICS)
        if check["model_parser"]["status"] == "semantic_difference":
            notifications = sorted(set(notifications) | {"semantic_difference"})
    return {"status": "attempted", "attempts": attempts, "seconds": perf_counter()-started}


def summarize(rows, attempt_index):
    statuses = Counter()
    texts = []
    model_dispositions = Counter()
    dimensions = {d: Counter() for d in ("snapshot", "family", "arity", "ga_size", "answerability")}
    for row in rows:
        attempts = row["attempts"]
        if attempts:
            observed = attempts[min(attempt_index, len(attempts) - 1)]
            status = observed.get("assessment", {}).get("decision", observed["generation"]["status"])
            if text := observed["generation"].get("text"):
                texts.append(text)
            if assessment := observed.get("assessment"):
                model_dispositions[assessment["experimental_decision"]] += 1
        else:
            status = row["status"]
        statuses[status] += 1
        for key in dimensions:
            dimensions[key][str(row[key]), status] += 1
    return {"population": len(rows), "statuses": dict(statuses), "model_dispositions": dict(model_dispositions),
            "generated_instances": len(texts), "exact_unique_questions": len(set(texts)),
            "generation_rate_population": len(texts) / len(rows) if rows else None,
            "acceptance_rate_population": statuses["accept"] / len(rows) if rows else None,
            "total_attempts_through_arm": sum(min(len(r["attempts"]), attempt_index + 1) for r in rows),
            "stratified": {dim: [{"value": value, "status": status, "count": n}
                                 for (value, status), n in sorted(counts.items())]
                           for dim, counts in dimensions.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", default="http://127.0.0.1:11434")
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--model", action="append", help="Exact name of an already-installed model")
    modes.add_argument("--verify-inputs", action="store_true")
    args = parser.parse_args()
    logging.getLogger("rdflib.term").setLevel(logging.ERROR)
    models = [LocalFreeForm(name, endpoint=args.endpoint, max_tokens=192, temperature=0, timeout=100)
              for name in sorted(set(args.model or ()))]
    for model in models:
        model.verify_local()
    inv, items, _ = population()
    inputs = private_environment()
    if args.verify_inputs:
        for item in items:
            if item["status"] == "blocked":
                continue
            frame, lexical, *_ = inputs(item)
            question = resolve(item["accepted_controlled_formulations"][0]["text_pointer"])
            for arm in ("M1", "M2", "M3"):
                generator_input(arm, frame, lexical, question)
        print("Verified 56 native contracts and 168 model-input projections without calling a model.")
        return
    destination = HERE / "outputs/model-runs"
    destination.mkdir(exist_ok=True)
    historical_fixture = load_module("archived_synthetic_fixture", B / "controles/validation_cases.py").fixture()
    controls = [(row["id"], resolve(row["source"])["question"], row["expected_valid"], historical_fixture)
                for row in inv["historical_controls"]]
    controls.extend(new_cases())
    for slot, model in enumerate(models):
        outputs, summary = {}, {}
        for method in ("M1", "M2", "M3"):
            rows = []
            for item in items:
                outcome = run(method, model, item, inputs(item) if item["status"] != "blocked" else None)
                meta = item["lineage"]
                rows.append({**outcome, "instance_id": item["instance_id"], "snapshot": item["snapshot_fixture"],
                             "family": meta["family_id"], "arity": meta["answer_arity"], "ga_size": meta["ga_size"],
                             "answerability": meta["answerability"]})
            outputs[method] = rows
            summary[method] = {"first_attempt": summarize(rows, 0), "up_to_two": summarize(rows, 1)}
        control_outputs = [{"case": name, "expected_valid": expected, "baseline": assess(text, *case, model, seed=SEED)}
                           for name, text, expected, case in controls]
        directions = {}
        for direction in ("frame_to_question", "question_to_frame"):
            directions[direction] = verdict_table(control_outputs, lambda row: {
                "entails": "accept", "contradicts": "reject", "undetermined": "undetermined",
            }[row["model_entailment"][direction]["verdict"]])
        parsed_metrics = verdict_table(control_outputs, lambda row: row["model_parser"]["status"])
        write(destination / f"model-{slot+1}.json", {"model": model.model, "revision": model.revision,
                                                     "runs": outputs, "summary": summary, "controls": control_outputs,
                                                     "entailment_by_direction": directions,
                                                     "parser_counts": parsed_metrics})


if __name__ == "__main__":
    main()
