"""Contrôles complémentaires, exécutés à la racine de la copie de rejeu."""
import json
import sys
from hashlib import sha256
from pathlib import Path

from rdflib import Graph, Literal
from rdflib.compare import isomorphic
from rdflib.namespace import FOAF

PILOTE = Path("essai-04-template-kgqa")
ESSAI05 = Path("essai-05-q2forge")
ESSAI06 = Path("essai-06-q2forge-ontology")
ESSAI07 = Path("essai-07-q2forge-diagnostic")
ORIGINAL = Path("essai-02-queryfy-local/upstream/org.ttl")
D = ESSAI06 / "configurations/org-label.ttl"


def lire(path):
    return json.loads(path.read_text())


def verifier_graphe(path, attendu, fmt="turtle"):
    observe = {"sha256": sha256(path.read_bytes()).hexdigest(),
               "triplets": len(Graph().parse(path, format=fmt))}
    assert all(observe[k] == attendu[k] for k in observe), (path, observe)
    return observe


def kg():
    attendu = lire(ESSAI05 / "manifest.json")["graphe"]
    return verifier_graphe(ORIGINAL, attendu)


def pilote():
    from answers import answer_graph, check_extraction
    from rejouer import EX

    graphe = Graph().parse(ORIGINAL)
    assert (EX.charles, FOAF.firstName, Literal("Charles")) in graphe
    assert (EX.charles, FOAF.surname, Literal("Turner")) in graphe
    reference = lire(PILOTE / "charles.dataset.json")["Answers"]
    candidat = lire(Path("charles.dataset.json"))["Answers"]
    check_extraction(reference, candidat)
    return {"entite": str(EX.charles), "nom": "Charles Turner",
            "triplets": len(answer_graph(candidat)), "chemins": 2,
            "affectation_commune_typee": True, "equivalence_noeuds_anonymes": True}


def reconstruction():
    from rejouer import charger, main
    from diagnostiquer import decode

    path = ESSAI05 / "org-jointure-negative.ttl"
    archive = verifier_graphe(path, lire(ESSAI05 / "manifest.json")["graphe_negatif"])
    graphe_archive = charger(path)
    query = (ESSAI05 / "requetes/reference.rq").read_text()
    assert list(graphe_archive.query(query)) == []
    record = main()
    assert isomorphic(graphe_archive, charger(path))
    solution, = record["reference"]["solutions"]
    graphe = charger(ORIGINAL)
    assert len(solution["preuve"]) == 4
    assert all(tuple(map(decode, triple)) in graphe for triple in solution["preuve"])
    assert "affectation" in record["reference"]["variables_partagees"]
    assert record["negatif"]["triplets"] == 75
    return {"graphe_negatif_archive": archive, "rejeu_isomorphe": True, **record}


def ontologies():
    manifest = lire(ESSAI06 / "manifest.json")
    graphes = {str(D): verifier_graphe(D, manifest["instances_annotees"])}
    dossier = ESSAI06 / "ontologies"
    for nom, attendu in lire(dossier / "inventaire.json").items():
        path = dossier / nom
        graphes[str(path)] = verifier_graphe(path, attendu, "turtle" if nom.endswith(".ttl") else "xml")
    return graphes


def qwen():
    from diagnostiquer import evaluation

    verifier_graphe(D, lire(ESSAI07 / "manifest.json")["instances"]["D"])
    query = ESSAI07 / "requetes/brutes/qwen2.5-3b-D-en-1-finale.rq"
    record = evaluation("D", query.read_text())
    assert record["syntaxe"] and record["executable"] and record["entite_exacte"]
    assert record["diagnostic_motif"]["type_sur_jointure"]
    assert record["nombre_liaisons"] == 1 and record["triplets_par_solution"] == [12]
    couverture = record["couverture_reference"]
    assert couverture["reference_couverte"]
    match, = couverture["correspondances"]
    assert len(match["triplets_deja_instancies"]) == 4
    assert record["verdict_ensembles"] != "équivalents" and not record["preuve_complete"]
    return {**record, "triplets_supplementaires": 8,
            "requete_sha256": sha256(query.read_bytes()).hexdigest()}


if __name__ == "__main__":
    for folder in (ESSAI05, PILOTE, ESSAI07):
        sys.path.append(str(folder.resolve()))
    controles = {"kg": kg, "pilote": pilote, "reconstruction": reconstruction,
                 "ontologies": ontologies, "qwen": qwen}
    print(json.dumps(controles[sys.argv[1]](), ensure_ascii=False, indent=2))
