"""Échantillonnage déterministe de voisinages de ressources Nobel."""
from collections import Counter, defaultdict, deque
from hashlib import sha256

from rdflib import BNode, Graph, Literal, URIRef
from rdflib.compare import to_canonical_graph
from rdflib.namespace import RDF

NAMESPACE = "http://data.nobelprize.org/resource/"


def canonicalize(graph):
    """Linéaire hors tri pour les nœuds anonymes sans liens entre eux."""
    incident = defaultdict(list)
    result = Graph()
    for s, p, o in graph:
        if isinstance(s, BNode) and isinstance(o, BNode):
            return to_canonical_graph(graph)
        if isinstance(s, BNode):
            incident[s].append((None, p, o))
        elif isinstance(o, BNode):
            incident[o].append((s, p, None))
        else:
            result.add((s, p, o))

    def signature(triples):
        return sorted(tuple(term.n3() if term is not None else "" for term in triple)
                      for triple in triples)

    # Des signatures égales sont interchangeables, sans incidence sur les triplets produits.
    for index, triples in enumerate(sorted(incident.values(), key=signature)):
        node = BNode(f"c{index}")
        for triple in triples:
            result.add(tuple(node if term is None else term for term in triple))
    return result


def population(graph):
    return {s for s in graph.subjects() if isinstance(s, URIRef) and str(s).startswith(NAMESPACE)}


def neighborhood(graph, seed, depth, hub_limit, degrees):
    triples = set()
    seen = {seed}
    frontier = deque([(seed, 0)])
    while frontier:
        node, distance = frontier.popleft()
        # Ne jamais traverser une classe via ses arcs rdf:type entrants.
        incident = set(graph.triples((node, None, None)))
        incident.update(t for t in graph.triples((None, None, node)) if t[1] != RDF.type)
        triples.update(incident)
        for s, p, o in incident:
            other = o if node == s else s
            anonymous = isinstance(other, BNode)
            expand = (distance < depth and p != RDF.type and not isinstance(other, Literal)
                      and degrees[other] <= hub_limit)
            if (anonymous or expand) and other not in seen:
                seen.add(other)
                frontier.append((other, distance + 1))
    return triples


def sample(graph, budget=4000, seed="nobel-08b-v1", depth=2, hub_limit=40):
    canonical = canonicalize(graph)
    candidates = population(canonical)
    ordered = sorted(candidates, key=lambda uri: (sha256(f"{seed}\0{uri}".encode()).digest(), uri))
    result = Graph()
    selected = []
    degrees = Counter()
    for s, p, o in canonical:
        if p != RDF.type and not isinstance(o, Literal):
            degrees.update((s, o))
    for anchor in ordered:
        if next(result.predicate_objects(anchor), None) is not None:
            continue
        batch = neighborhood(canonical, anchor, depth, hub_limit, degrees)
        new = {t for t in batch if t not in result}
        if len(result) + len(new) <= budget:
            for triple in new:
                result.add(triple)
            if new:
                selected.append(str(anchor))
        if len(result) == budget:
            break
    if not all(t in canonical for t in result):
        raise ValueError("L’extrait doit rester inclus dans le graphe canonique")
    return result, {"graine": seed, "candidats": len(candidates), "ancres": selected,
                    "budget": budget, "profondeur": depth, "seuil_hub": hub_limit,
                    "triplets": len(result), "sous_graphe_canonique_verifie": True}
