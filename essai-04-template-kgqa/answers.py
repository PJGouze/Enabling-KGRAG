"""Construit et compare les chemins RDF du pilote."""
from copy import deepcopy

from rdflib import BNode, Graph, URIRef
from rdflib.compare import isomorphic
from rdflib.namespace import ORG, RDF


def paths(person, membership, role, department):
    member = (membership, ORG.member, person)
    return {
        "role": [(membership, ORG.role, role), member],
        "departement": [(membership, ORG.organization, department), member],
        "type": (membership, RDF.type, ORG.Membership),
    }


def term_json(term):
    return {"type": "bnode" if isinstance(term, BNode) else "uri", "value": str(term)}


def make_answers(graph, rows, role, department):
    answers = []
    for row in rows:
        person, membership = row.personne, row.affectation
        if not isinstance(person, URIRef) or not isinstance(membership, BNode):
            raise ValueError("La personne doit être une URI et l’affectation un nœud anonyme")
        group = paths(person, membership, role, department)
        facts = [group["type"], *group["role"], *group["departement"]]
        if any(fact not in graph for fact in facts):
            raise ValueError("Un triplet de l’affectation manque dans le graphe chargé")
        answers.append({
            "role": [[term_json(term) for term in fact] for fact in group["role"]],
            "departement": [[term_json(term) for term in fact] for fact in group["departement"]],
            "type": [term_json(term) for term in group["type"]],
        })
    answer_graph(answers)
    return answers


def read_triple(items):
    if len(items) != 3:
        raise ValueError("Un triplet doit contenir trois termes")
    constructors = {"uri": URIRef, "bnode": BNode}
    return tuple(constructors[item["type"]](item["value"]) for item in items)


def answer_graph(answers):
    graph = Graph()
    memberships = set()
    for group in answers:
        if set(group) != {"role", "departement", "type"}:
            raise ValueError("Chaque ensemble doit contenir les deux chemins et le type")
        role_path = [read_triple(triple) for triple in group["role"]]
        department_path = [read_triple(triple) for triple in group["departement"]]
        membership_type = read_triple(group["type"])
        (membership, _, role), (_, _, person) = role_path
        (_, _, department), _ = department_path
        if not isinstance(membership, BNode) or membership in memberships:
            raise ValueError("Chaque ensemble doit avoir sa propre affectation anonyme")
        if not all(isinstance(term, URIRef) for term in (role, department, person)):
            raise ValueError("Rôle, département et personne doivent être des URI")
        expected = paths(person, membership, role, department)
        if (role_path, department_path, membership_type) != (
            expected["role"], expected["departement"], expected["type"]
        ):
            raise ValueError("Les deux chemins doivent partager l’affectation et la personne")
        memberships.add(membership)
        for fact in [membership_type, *role_path, *department_path]:
            graph.add(fact)
    return graph


def check_extraction(reference, candidate):
    if not isinstance(candidate, list):
        raise ValueError("Answers doit être une liste d’ensembles")
    if not isomorphic(answer_graph(reference), answer_graph(candidate)):
        raise ValueError("Les triplets extraits diffèrent de la référence")


def rejection(reference, candidate):
    try:
        check_extraction(reference, candidate)
    except ValueError as exc:
        return {"statut": "rejeté", "motif": str(exc)}
    raise ValueError("Le contrôle a accepté une sortie incomplète ou mal jointe")


def check_controls(reference, multiple):
    missing = deepcopy(reference)
    del missing[0]["departement"]

    renamed = deepcopy(reference)
    for index, group in enumerate(renamed):
        for triple in [group["type"], *group["role"], *group["departement"]]:
            triple[0]["value"] = f"renomme-{index}"
    check_extraction(reference, renamed)

    join = {"statut": "non applicable", "motif": "Moins de deux affectations compatibles"}
    if len(multiple) >= 2:
        broken = deepcopy(multiple)
        broken[0]["departement"][0][0] = deepcopy(broken[1]["departement"][0][0])
        join = rejection(multiple, broken)
    join["affectations_disponibles"] = len(multiple)
    return {
        "triplets_et_motif": "validés pour chaque liaison",
        "renommage_noeud_anonyme": "équivalent",
        "branche_departement_absente": rejection(reference, missing),
        "rupture_jointure": join,
    }
