"""Archive et évalue séparément les propositions natives et leurs copies diagnostiques."""
from difflib import unified_diff
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from rdflib import BNode, Graph, Literal, URIRef, Variable
from rdflib.compare import isomorphic

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "essai-06-q2forge-ontology"
sys.path.insert(0, str(OLD))
from consolider import evaluate
from experimenter import save
from reconstruction import reconstruire, terme

PREFIX_LINE = re.compile(
    r"(?i)^[ \t]*PREFIX[ \t]+(?:[^\s:]+)?:[ \t]*<[^<>\r\n]+>[ \t]*"
    r"(?P<point>\.)?[ \t]*(?:#[^\r\n]*)?(?:\r?\n)?$"
)
BASE_LINE = re.compile(r"(?i)^[ \t]*BASE[ \t]+<[^<>\r\n]+>[ \t]*(?:#[^\r\n]*)?(?:\r?\n)?$")


def supprimer_points(source):
    lines = source.splitlines(keepends=True)
    removals = []
    for i, line in enumerate(lines):
        if not line.strip() or line.lstrip().startswith("#") or BASE_LINE.fullmatch(line):
            continue
        match = PREFIX_LINE.fullmatch(line)
        if match is None:
            break
        if match.group("point"):
            position = match.start("point")
            lines[i] = line[:position] + line[position + 1:]
            removals.append({"ligne": i + 1, "colonne": position + 1})
    return "".join(lines), removals


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def save_text(path, text):
    (ROOT / path).write_bytes(text.encode("utf-8"))
    return path


def decode(term):
    if term["type"] == "literal":
        datatype = term.get("datatype")
        return Literal(term["value"], lang=term.get("xml:lang"),
                       datatype=URIRef(datatype) if datatype else None, normalize=False)
    return {"uri": URIRef, "bnode": BNode}[term["type"]](term["value"])


def couverture(solutions):
    """Cherche la référence uniquement parmi les triplets déjà instanciés."""
    from answers import answer_graph

    dataset = ROOT.parent / "essai-04-template-kgqa/charles.dataset.json"
    reference = json.loads(dataset.read_text())["Answers"]
    patterns = []
    for group in reference:
        graph = answer_graph([group])
        terms = {term for triple in graph for term in triple if isinstance(term, BNode)}
        variables = {term: Variable(f"n{i}") for i, term in enumerate(sorted(terms))}
        body = "\n".join(
            " ".join(variables.get(term, term).n3() for term in triple) + " ."
            for triple in sorted(graph)
        )
        patterns.append((graph, "SELECT * WHERE {\n" + body + "\n}"))

    matches = []
    for index, solution in enumerate(solutions):
        proof = Graph()
        for triple in solution["preuve"]:
            proof.add(tuple(decode(term) for term in triple))
        for group, (reference_graph, query) in enumerate(patterns):
            for _, matched in reconstruire(proof, query)["solutions"]:
                matched_graph = Graph()
                for triple in matched:
                    matched_graph.add(triple)
                if isomorphic(reference_graph, matched_graph):
                    matches.append({"solution": index, "ensemble_reference": group,
                                    "triplets_deja_instancies": [
                                        [terme(term) for term in triple] for triple in matched
                                    ]})
    return {
        "reference_couverte": {match["ensemble_reference"] for match in matches} == set(range(len(patterns))),
        "correspondances": matches,
    }


def evaluation(case, source):
    report = evaluate(case, source)
    if "resultat_sparql" in report:
        rows = report["resultat_sparql"]["results"]["bindings"]
        report["nombre_liaisons"] = len(rows)
        if not rows:
            report["entite_exacte"] = False
    report["preuve_complete"] = report.get("verdict_ensembles") == "équivalents"
    if "reconstruction_stricte" in report:
        solutions = report["reconstruction_stricte"]["solutions"]
        report["couverture_reference"] = couverture(solutions)
        report["triplets_par_solution"] = [len(solution["preuve"]) for solution in solutions]
    report["fragment_supporte"] = (
        True if "reconstruction_stricte" in report else
        False if report.get("erreur", {}).get("type") == "FragmentNonPrisEnCharge" else None
    )
    motif = report.get("diagnostic_motif", {})
    if report.get("entite_exacte") is False:
        report["semantiquement_correcte"] = False
    elif report.get("entite_exacte") is True and (
        report.get("couverture_reference", {}).get("reference_couverte")
        or motif.get("jointure_des_deux_contraintes_avec_cible")
    ):
        report["semantiquement_correcte"] = True
    else:
        report["semantiquement_correcte"] = None
    return report


def archive_run(identifier, case, run, *, original=None):
    from app.utils.sparql_toolkit import find_sparql_queries

    updates = [(name, data or {}) for node in run["noeuds"] for name, data in node.items()]
    state = {}
    attempts = []
    active = None
    contexts = []
    for name, data in updates:
        state.update(data)
        if name in {"create_prompt", "create_retry_prompt"}:
            prompt = data.get("query_generation_prompt")
            if name == "create_prompt" and prompt:
                assert "https://abc.def/ghi/charles" not in prompt
                assert "SELECT ?personne ?affectation" not in prompt
            contexts.append({"noeud": name, "prompt": prompt})
        if name == "verify_query" and active is not None:
            active["validation_amont"] = data
        if name != "generate_query" or not data:
            continue

        message = data["messages"]
        raw = (message if isinstance(message, dict) else message[-1])["content"]
        i = len(attempts) + 1
        raw_path = save_text(f"requetes/brutes/{identifier}-tentative-{i}.txt", raw)
        active = {"numero": i, "modele_brut": raw_path, "sha256": digest(raw),
                  "prompt": state.get("query_generation_prompt"), "propositions": []}
        attempts.append(active)
        queries = find_sparql_queries(raw)
        if original is not None:
            archived_attempt = original["tentatives"][i - 1]
            assert raw.encode() == (OLD / archived_attempt["sortie_brute"]).read_bytes()
            assert len(queries) == len(archived_attempt["requêtes"])
        for j, query in enumerate(queries, 1):
            stem = f"{identifier}-tentative-{i}-{j}"
            raw_query = save_text(f"requetes/brutes/{stem}.rq", query)
            report = evaluation(case, query)
            record = {"brute": raw_query, "sha256_brute": digest(query), "evaluation_brute": report}
            if original is not None:
                source_path = archived_attempt["requêtes"][j - 1]["requete"]
                assert query.encode() == (OLD / source_path).read_bytes()
                corrected, changes = supprimer_points(query)
                assert changes
                corrected_path = save_text(f"requetes/corrigees/{stem}.rq", corrected)
                patch = "".join(unified_diff(query.splitlines(keepends=True),
                                             corrected.splitlines(keepends=True),
                                             fromfile=raw_query, tofile=corrected_path))
                delta = save_text(f"requetes/corrigees/{stem}.diff", patch)
                verdict = evaluation(case, corrected)
                proof = f"preuves/{stem}-diagnostic.json"
                save(ROOT / proof, verdict)
                record.update(archive_06=source_path, corrigee=corrected_path, diff=delta,
                              suppressions=changes, empreinte_corrigee=digest(corrected),
                              points_presents_avant_extraction=True,
                              evaluation_diagnostique=proof)
            else:
                save(ROOT / f"preuves/{stem}-intermediaire.json", report)
            active["propositions"].append(record)

    final = state.get("last_generated_query")
    final_record = None
    if final is not None:
        final_query = save_text(f"requetes/brutes/{identifier}-finale.rq", final)
        verdict = evaluation(case, final)
        final_report = f"preuves/{identifier}-finale.json"
        save(ROOT / final_report, verdict)
        final_record = {"requete": final_query, "evaluation": final_report,
                        "reponse_amont": state.get("last_query_results"),
                        "noeud_execution_atteint": any(name == "run_query" for name, _ in updates)}
    trace = f"traces/{identifier}-contexte.json"
    save(ROOT / trace, {"prompts": contexts, "contexte": state.get("merged_classes_context"),
                       "mentions": state.get("question_relevant_entities"),
                       "classes": state.get("selected_classes"), "scores": run["scores"]})
    source_trace = str(Path("..") / OLD.name / run["trace"]) if original is not None else run["trace"]
    return {"configuration": case, "question": run["question"], "traces": trace,
            "source_trace": source_trace, "noeuds": [name for name, _ in updates],
            "code": run["code"], "secondes": run["secondes"], "tentatives": attempts,
            "requete_finale_native": final_record}


def comparaison_contexte(reference, trial):
    if not reference["contexte"] or not trial["contexte"]:
        return None
    graph_a, graph_b = (
        Graph().parse(data="\n".join(context["contexte"].splitlines()[1:-1]), format="turtle")
        for context in (reference, trial)
    )
    prompt_a, prompt_b = (context["prompts"][0]["prompt"] for context in (reference, trial))
    return {
        "prompt_initial_identique": prompt_a == prompt_b,
        "texte_hors_turtle_identique": (
            prompt_a.replace(reference["contexte"], "") == prompt_b.replace(trial["contexte"], "")
        ),
        "contexte_rdf_isomorphe": isomorphic(graph_a, graph_b),
    }


def main():
    old = json.loads((OLD / "resultats.json").read_text())
    origins = {}
    for case in ("B", "D"):
        for language in ("fr", "en"):
            for i, run in enumerate(old[case]["executions"][language], 1):
                identifier = f"{case}-{language}-{i}"
                origins[identifier] = archive_run(identifier, case, run, original=run["synthese"])
    control = (OLD / "requetes/controle-reference.rq").read_text()
    for case in ("B", "D"):
        report = evaluation(case, control)
        assert report["preuve_complete"] and report["entite_exacte"]
        save(ROOT / f"preuves/controle-{case}.json", report)
    models = {"llama3.2:1b": {"origine": "essai 06", "execution": "D-en-1"}}
    trials = ROOT / "traces/modeles.json"
    if trials.exists():
        for model, run in json.loads(trials.read_text()).items():
            identifier = model.replace(":", "-") + "-D-en-1"
            models[model] = archive_run(identifier, "D", run)
            reference, trial = (
                json.loads((ROOT / item["traces"]).read_text())
                for item in (origins["D-en-1"], models[model])
            )
            models[model]["comparaison_contexte_baseline"] = comparaison_contexte(reference, trial)
    save(ROOT / "resultats.json", {"essai_06": origins, "comparaison_modeles": models})


if __name__ == "__main__":
    main()
