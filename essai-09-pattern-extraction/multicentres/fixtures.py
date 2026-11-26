"""Petits témoins synthétiques et motifs attendus définis indépendamment."""
from rdflib import Graph, Literal, Namespace, RDF, Variable

EX = Namespace("urn:multicentres:")
CASES = {
    "directe": [(0, "p", 1)],
    "chaine2": [(0, "p", 1), (1, "q", 2)],
    "chaine3": [(0, "p", 1), (1, "q", 2), (2, "r", 3)],
    "etoile": [(0, "p", 1), (0, "q", 2), (3, "r", 0)],
    "deux-centres": [(0, "p", 1), (0, "q", 2), (1, "r", 3), (1, "s", 4)],
    "triangle": [(0, "p", 1), (1, "q", 2), (0, "r", 2)],
    "cycle": [(0, "p", 1), (1, "q", 2), (2, "r", 0)],
    "paralleles": [(0, "p", 1), (0, "q", 1)],
    "voies-communes": [(0, "p", 1), (0, "q", 2), (1, "r", 3), (2, "s", 3)],
    "voies-separees": [(0, "p", 1), (0, "q", 2), (1, "r", 3), (2, "s", 4)],
    "boucle": [(0, "p", 0)],
    "alias": [(0, "p", 1), (1, "q", 0)],
}
NATIVE_EXPECTED = {**CASES}
POSITIVE = {name: list(spec) for name, spec in CASES.items()}
POSITIVE["voies-separees"] = CASES["voies-communes"]
POSITIVE["alias"] = CASES["chaine2"]


def graph_for(name):
    graph = Graph()
    for s, p, o in CASES[name]:
        graph.add((EX[f"n{s}"], EX[p], EX[f"n{o}"]))
    return graph


def motif(spec):
    return [(Variable(f"n{s}"), EX[p], Variable(f"n{o}")) for s, p, o in spec]


def term_graph():
    from rdflib import BNode
    from rdflib.namespace import XSD
    graph = graph_for("paralleles")
    for triple in [(EX.n0, RDF.type, EX.Class), (EX.n0, EX.has, BNode("a")),
                   (BNode("a"), EX.year, Literal("02014", datatype=XSD.integer, normalize=False)),
                   (BNode("a"), EX.text, Literal("Texte", lang="fr")), (EX.n0, EX.self, EX.n0)]:
        graph.add(triple)
    return graph
