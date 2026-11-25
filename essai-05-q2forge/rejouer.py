"""Contrôles locaux et export des preuves sur org.ttl."""
import json
import sys
from hashlib import sha256
from pathlib import Path

from rdflib import BNode, Graph, Namespace
from rdflib.compare import to_canonical_graph
from rdflib.namespace import ORG, RDF

from reconstruction import encodage, reconstruire, terme

ROOT = Path(__file__).resolve().parent
PILOTE = ROOT.parent / "essai-04-template-kgqa"
SOURCE = ROOT.parent / "essai-02-queryfy-local/upstream/org.ttl"
EX = Namespace("https://abc.def/ghi/")
SHA256 = "011030d318ee20e5b98be3c6c4a95f8ddd8219f91d6e6008f37d03cb2f936297"


def charger(path):
    original = Graph().parse(path, format="turtle")
    graph = Graph()
    for prefix, namespace in original.namespaces():
        graph.bind(prefix, namespace)
    graph += to_canonical_graph(original)
    return graph


def adapter(proof):
    """Convertit le motif organisationnel exact en Answers du pilote."""
    if str(PILOTE) not in sys.path:
        sys.path.insert(0, str(PILOTE))
    from answers import paths

    graph = Graph()
    for triple in proof:
        graph.add(triple)
    membership, = graph.subjects(RDF.type, ORG.Membership)
    person, = graph.objects(membership, ORG.member)
    role, = graph.objects(membership, ORG.role)
    dept, = graph.objects(membership, ORG.organization)
    group = paths(person, membership, role, dept)
    if set(proof) != {group["type"], *group["role"], *group["departement"]}:
        raise ValueError("La preuve diffère du motif organisationnel exact")
    return {
        "role": [[terme(term) for term in triple] for triple in group["role"]],
        "departement": [[terme(term) for term in triple] for triple in group["departement"]],
        "type": [terme(term) for term in group["type"]],
    }


def main():
    sys.path.insert(0, str(PILOTE))
    from answers import answer_graph, check_extraction, rejection

    graph = charger(SOURCE)
    fingerprint = sha256(SOURCE.read_bytes()).hexdigest()
    assert fingerprint == SHA256 and len(graph) == 71
    query = (ROOT / "requetes/reference.rq").read_text()
    assert query == (PILOTE / "charles.rq").read_text()
    reference = json.loads((PILOTE / "charles.dataset.json").read_text())["Answers"]
    positive = reconstruire(graph, query)
    answers = [adapter(proof) for _, proof in positive["solutions"]]
    check_extraction(reference, answers)
    assert len(answers) == 1

    # Seule l’affectation initiale est remplacée dans la copie.
    membership, = graph.subjects(ORG.role, EX.chiefResearchOfficer)
    graph.remove((membership, None, None))
    for node, role, dept in (
        (BNode("charles-marketing"), EX.chiefResearchOfficer, EX.marketingDep),
        (BNode("charles-recherche"), EX.researcher, EX.researchDep),
    ):
        for pred, obj in ((RDF.type, ORG.Membership), (ORG.member, EX.charles),
                          (ORG.role, role), (ORG.organization, dept)):
            graph.add((node, pred, obj))
    path = ROOT / "org-jointure-negative.ttl"
    graph.serialize(path, format="turtle")
    graph = charger(path)

    checks = {
        name: reconstruire(graph, (ROOT / "requetes" / f"{name}.rq").read_text())
        for name in ("reference", "role-seul", "departement-seul")
    }
    assert not checks["reference"]["solutions"]
    from rdflib import Variable
    person = Variable("personne")
    _, role_proof = next(item for item in checks["role-seul"]["solutions"] if item[0][person] == EX.charles)
    _, dept_proof = next(item for item in checks["departement-seul"]["solutions"] if item[0][person] == EX.charles)
    role_fact, = (triple for triple in role_proof if triple[1] == ORG.role)
    dept_fact, = (triple for triple in dept_proof if triple[1] == ORG.organization)
    assert role_fact[0] != dept_fact[0]
    role_node = role_fact[0]
    member = (role_node, ORG.member, EX.charles)
    type_fact = (role_node, RDF.type, ORG.Membership)
    invented = (role_node, ORG.organization, EX.researchDep)
    coherent = adapter([role_fact, invented, member, type_fact])
    split = {**coherent, "departement": [
        [terme(term) for term in triple]
        for triple in (dept_fact, (dept_fact[0], ORG.member, EX.charles))
    ]}
    assert all(triple in graph for triple in (*role_proof, *dept_proof))
    assert [triple for triple in answer_graph([coherent]) if triple not in graph] == [invented]

    return {
        "source": {"sha256": fingerprint, "triplets": 71},
        "reference": {**encodage(positive), "Answers": answers, "verdict": "équivalent au pilote"},
        "negatif": {
            "triplets": len(graph), "sha256": sha256(path.read_bytes()).hexdigest(),
            "requetes": {name: encodage(result) for name, result in checks.items()},
            "branches_reelles": {"Answers": [split], "appartenance": "confirmée", **rejection(reference, [split])},
            "jointure_inventee": {"Answers": [coherent], "structure": "acceptée",
                                  "appartenance": "rejetée", "triplet_absent": [terme(term) for term in invented]},
        },
    }


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))
