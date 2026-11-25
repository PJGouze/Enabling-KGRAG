"""Archive les sorties du scénario et lance le vérificateur de l’essai 05."""
import argparse
import json
from pathlib import Path

from rdflib import Literal, Variable
from rdflib.namespace import ORG, RDF, RDFS
from rdflib.plugins.sparql import prepareQuery

from experimenter import EX, LABEL, ROOT, SOURCE, archive_preprocessing, save

import evaluer as evaluator
from reconstruction import terme


def mandatory_patterns(node, constants):
    """Relève la conjonction obligatoire sans assimiler les branches à une jointure."""
    if node.name == "BGP":
        return list(node.triples)
    if node.name == "Join":
        return mandatory_patterns(node.p1, constants) + mandatory_patterns(node.p2, constants)
    if node.name == "ToMultiSet" and node.p.name == "values":
        rows = node.p.res
        for variable in set().union(*(row.keys() for row in rows)):
            values = {row.get(variable) for row in rows}
            if len(values) == 1:
                term, = values
                if hasattr(term, "n3"):
                    constants.setdefault(variable, set()).add(term)
    if node.name in {"Filter", "Project", "Distinct", "Reduced", "OrderBy", "Slice", "Extend"}:
        return mandatory_patterns(node.p, constants)
    if node.name in {"LeftJoin", "Minus"}:
        return mandatory_patterns(node.p1, constants)
    return []


def diagnose(source, variable):
    constants = {}
    triples = mandatory_patterns(prepareQuery(source).algebra.p, constants)
    if not triples:
        return {"statut": "motif obligatoire non identifié"}
    roles = {EX.chiefResearchOfficer}
    departments = {EX.researchDep}
    roles.update(var for var, terms in constants.items() if terms == {EX.chiefResearchOfficer})
    departments.update(var for var, terms in constants.items() if terms == {EX.researchDep})
    roles.update(s for s, p, o in triples if p == RDFS.label and o == LABEL[2])
    departments.update(s for s, p, o in triples
                       if p == RDFS.label and o == Literal("Research Department"))
    role_nodes = {s for s, p, o in triples if p == ORG.role and o in roles}
    department_nodes = {s for s, p, o in triples if p == ORG.organization and o in departments}
    member_nodes = {s for s, p, o in triples if p == ORG.member and o == Variable(variable or "")}
    type_nodes = {s for s, p, o in triples if p == RDF.type and o == ORG.Membership}
    joined = role_nodes & department_nodes & member_nodes
    return {
        "statut": "diagnostic partiel des motifs obligatoires",
        "role_IRI_ou_libelle_exact": bool(role_nodes),
        "departement_IRI_ou_libelle_exact": bool(department_nodes),
        "jointure_des_deux_contraintes_avec_cible": bool(joined),
        "type_org_Membership": bool(type_nodes),
        "type_sur_jointure": bool(type_nodes & joined),
        "limite": "Ce relevé couvre les motifs obligatoires, les labels constants et les VALUES univoques. Les expressions FILTER et les prédicats variables restent à examiner.",
    }


def target(source):
    query = prepareQuery(source).algebra
    projected = getattr(query, "PV", None) or []
    if len(projected) == 1:
        return str(projected[0])

    def member_objects(node):
        if not hasattr(node, "name"):
            return set()
        if node.name == "BGP":
            return {obj for _, pred, obj in node.triples if pred == ORG.member and isinstance(obj, Variable)}
        return set().union(*(member_objects(child) for child in node.values()))

    matching = set(projected) & member_objects(query)
    return str(matching.pop()) if len(matching) == 1 else None


def evaluate(case, query):
    try:
        variable = target(query)
    except Exception:
        variable = None
    evaluator.SOURCE = SOURCE if case in ("A", "B") else ROOT / "configurations/org-label.ttl"
    report = evaluator.evaluer(query, variable or "__variable_cible_non_identifiee")
    if report["syntaxe"]:
        try:
            report["diagnostic_motif"] = diagnose(query, variable)
        except Exception as exc:
            report["diagnostic_motif"] = {"statut": "non évaluable", "erreur": str(exc)}
    annotation = [terme(term) for term in LABEL]
    for solution in report.get("reconstruction_stricte", {}).get("solutions", []):
        solution["origines"] = [
            "annotation_ajoutee" if triple == annotation else "instance_originale"
            for triple in solution["preuve"]
        ]
    report["variable_cible"] = variable
    return report


def category(stage, report):
    if stage is None:
        if not report["syntaxe"]:
            return "erreur syntaxique"
        if not report["executable"]:
            return "erreur d’exécution"
        if report.get("erreur", {}).get("type") == "FragmentNonPrisEnCharge":
            return "limitation du moteur de reconstruction"
        if report.get("entite_exacte") is True and report.get("verdict_ensembles") == "équivalents":
            return "succès complet"
        return "erreur sémantique"
    return stage


def archive(case, tag, run):
    from app.utils.sparql_toolkit import find_sparql_queries

    updates = [(name, data) for node in run["noeuds"] for name, data in node.items()]
    ordered = [name for name, _ in updates]
    state = {}
    attempts = []
    for name, data in updates:
        state.update(data or {})
        if name == "generate_query" and data:
            message = data["messages"]
            raw = message["content"] if isinstance(message, dict) else message[-1]["content"]
            i = len(attempts) + 1
            base = ROOT / "requetes" / f"{tag}-tentative-{i}"
            base.with_suffix(".txt").write_text(raw, encoding="utf-8")
            queries = find_sparql_queries(raw)
            reports = []
            for j, query in enumerate(queries, 1):
                path = ROOT / "requetes" / f"{tag}-tentative-{i}-{j}.rq"
                path.write_text(query, encoding="utf-8")
                report = evaluate(case, query)
                proof = ROOT / "preuves" / f"{tag}-tentative-{i}-{j}.json"
                save(proof, report)
                reports.append({"requete": str(path.relative_to(ROOT)), "evaluation": str(proof.relative_to(ROOT))})
            attempts.append({"sortie_brute": str(base.with_suffix(".txt").relative_to(ROOT)),
                             "prompt": state.get("query_generation_prompt"), "requêtes": reports,
                             "correction": i > 1})
    final = state.get("last_generated_query")
    route = None
    report = {}
    if final is not None:
        path = ROOT / "requetes" / f"{tag}-finale.rq"
        path.write_text(final, encoding="utf-8")
        final = str(path.relative_to(ROOT))
        report = evaluate(case, path.read_text())
        proof = ROOT / "preuves" / f"{tag}-finale.json"
        save(proof, report)
        report["archive"] = str(proof.relative_to(ROOT))
        csv = state.get("last_query_results", "")
        if csv.startswith("Error when running the SPARQL query"):
            route = "erreur d’exécution"
    elif "generate_query" in ordered:
        route = "erreur syntaxique" if any(a["requêtes"] for a in attempts) else "absence de génération"
    elif "create_prompt" in ordered:
        route = "absence de génération"
    elif ("select_similar_classes" in ordered and not state.get("selected_classes")) or (
        "preprocess_question" in ordered and "select_similar_classes" not in ordered
    ):
        route = "blocage de la sélection des classes"
    elif "select_similar_classes" in ordered:
        route = "blocage de la construction du contexte"
    elif "validate_question" in ordered and state.get("question_validation_results") == "true":
        route = "blocage du NER"
    else:
        route = "absence de génération"

    return {
        "question": run["question"], "secondes": run["secondes"], "code": run["code"],
        "trace": run["trace"], "trace_noeuds": ordered,
        "mentions": state.get("question_relevant_entities"),
        "classes": state.get("selected_classes"),
        "scores": run["scores"],
        "contexte": state.get("merged_classes_context"),
        "tentatives": attempts, "requete_finale": final,
        "resultat_amont": state.get("last_query_results"), "evaluation": report,
        "motif_arret": category(route, report),
        "fin_processus": (
            "délai maximal de 200 secondes" if run["code"] == 124 else
            "exception (voir la trace)" if run["code"] else "fin LangGraph"
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--anciens-caches", type=Path, help="Dossier des caches du premier lancement")
    args = parser.parse_args()
    path = ROOT / "resultats.json"
    results = json.loads(path.read_text())
    endpoint_usage = {}
    for line in (ROOT / "traces/endpoints.jsonl").read_text().splitlines():
        event = json.loads(line)
        counts = endpoint_usage.setdefault(event["endpoint"], {
            "classes_instanciees": 0, "descriptions_classes": 0, "descriptions_proprietes": 0,
            "autres": 0,
        })
        query = event["requete"]
        if "SELECT distinct ?class WHERE { ?s a ?class. }" in query:
            counts["classes_instanciees"] += 1
        elif "GROUP BY ?class" in query:
            counts["descriptions_classes"] += 1
        elif "GROUP BY ?prop ?domain" in query:
            counts["descriptions_proprietes"] += 1
        else:
            counts["autres"] += 1
    save(ROOT / "traces/usage-endpoints.json", endpoint_usage)
    reference = (ROOT / "requetes/controle-reference.rq").read_text()
    for case, info in results.items():
        if args.anciens_caches:
            info["comptages"] = archive_preprocessing(
                args.anciens_caches / f"donnees-{case}", args.anciens_caches / f"tmp-{case}",
                ROOT / "traces" / case,
            )
        if not info["executions"]:
            info["motif_arret"] = "blocage du prétraitement"
        control = ROOT / "preuves" / f"controle-{case}.json"
        control_report = evaluate(case, reference)
        assert control_report["verdict_ensembles"] == "équivalents"
        save(control, control_report)
        info["evaluation_controle"] = str(control.relative_to(ROOT))
        for language, runs in info["executions"].items():
            for i, run in enumerate(runs, 1):
                run["synthese"] = archive(case, f"{case}-{language}-{i}", run)
    save(path, results)


if __name__ == "__main__":
    main()
