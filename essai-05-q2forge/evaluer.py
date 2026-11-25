"""Évalue une requête finale brute sur org.ttl et reconstruit sa preuve stricte."""
import argparse
import json
import sys
from pathlib import Path

from rdflib import Variable
from rdflib.namespace import ORG, RDF
from rdflib.plugins.sparql import prepareQuery
from rdflib.plugins.sparql.parser import parseQuery

from endpoint import distant
from reconstruction import encodage, reconstruire
from rejouer import EX, PILOTE, SOURCE, adapter, charger


def evaluer(source, variable):
    graph = charger(SOURCE)
    record = {"syntaxe": False, "executable": False}
    phase = "syntaxe"
    try:
        parseQuery(source)
        record["syntaxe"] = True
        phase = "execution"
        query = prepareQuery(source)
        if distant(query.algebra):
            raise ValueError("Le jeu de données est exclusivement local")
        result = graph.query(query)
        if result.type != "SELECT":
            record["executable"] = True
            raise ValueError(f"Résultat {result.type} hors protocole SELECT")
        rows = list(result)
        record["executable"] = True
        record["resultat_sparql"] = json.loads(result.serialize(format="json"))
        target_var = Variable(variable)
        record["entite_exacte"] = (
            {row.get(target_var) for row in rows} == {EX.charles}
            if target_var in result.vars else None
        )
        phase = "reconstruction"
        strict = reconstruire(graph, source)
        record["reconstruction_stricte"] = encodage(strict)
    except Exception as exc:
        record["erreur"] = {"phase": phase, "type": type(exc).__name__, "message": str(exc)}
        return record

    groups = []
    controls = []
    for binding, proof in strict["solutions"]:
        person = binding.get(target_var)
        role = {s for s, p, o in proof if p == ORG.role and o == EX.chiefResearchOfficer}
        department = {s for s, p, o in proof if p == ORG.organization and o == EX.researchDep}
        member = {s for s, p, o in proof if p == ORG.member and o == person}
        types = {s for s, p, o in proof if p == RDF.type and o == ORG.Membership}
        joined = role & department & member
        controls.append({
            "role": bool(role), "departement": bool(department), "jointure": bool(joined),
            "type_sur_jointure": bool(joined & types), "type_present": bool(types),
            "appartenance": True,
        })
        try:
            groups.append(adapter(proof))
        except ValueError:
            pass  # Les motifs hors adaptateur restent dans la preuve stricte.
    record["controles_par_solution"] = controls
    record["Answers_adaptes"] = groups
    record["adaptation_complete"] = bool(controls) and len(groups) == len(controls)
    sys.path.insert(0, str(PILOTE))
    from answers import check_extraction
    reference = json.loads((PILOTE / "charles.dataset.json").read_text())["Answers"]
    try:
        if not record["adaptation_complete"]:
            raise ValueError("Au moins une preuve manque ou diffère du motif exact")
        check_extraction(reference, groups)
        record["verdict_ensembles"] = "équivalents"
    except ValueError as exc:
        record["verdict_ensembles"] = str(exc)
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("requete", type=Path)
    parser.add_argument("--variable", required=True, help="Variable projetée désignant la personne")
    args = parser.parse_args()
    print(json.dumps(evaluer(args.requete.read_text(), args.variable), ensure_ascii=False, indent=2))
