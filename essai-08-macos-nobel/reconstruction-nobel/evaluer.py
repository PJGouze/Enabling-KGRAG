"""Mesures ensemblistes RDF et vérification de motifs avec liaisons cohérentes."""
from rdflib import BNode, Graph, Variable


def nodes(triples):
    return {term for triple in triples for term in triple if isinstance(term, BNode)}


def satisfies(graph, motif, bindings=None):
    """Jointure existentielle. Les anonymes du motif se renomment injectivement."""
    def match(index, bound):
        if index == len(patterns):
            return True
        pattern = patterns[index]
        filters = tuple(bound.get(t) if isinstance(t, (Variable, BNode)) else t for t in pattern)
        for triple in graph.triples(filters):
            candidate = bound.copy()
            for term, value in zip(pattern, triple):
                if isinstance(term, (Variable, BNode)):
                    if term in candidate and candidate[term] != value:
                        break
                    if isinstance(term, BNode) and term not in candidate:
                        if not isinstance(value, BNode) or any(
                            isinstance(k, BNode) and v == value for k, v in candidate.items()
                        ):
                            break
                    candidate[term] = value
            else:
                if match(index + 1, candidate):
                    return True
        return False

    patterns = sorted(motif, key=lambda t: sum(isinstance(v, (Variable, BNode)) for v in t))
    return match(0, dict(bindings or {}))


def overlap(predicted, reference):
    """Maximum de triplets communs sous renommage partiel injectif."""
    left = sorted(nodes(predicted))
    right = nodes(reference)

    def score(index, available, mapping):
        if index == len(left):
            return sum(all(not isinstance(t, BNode) or t in mapping for t in triple)
                       and tuple(mapping.get(t, t) for t in triple) in reference for triple in predicted)
        node = left[index]
        return max([score(index + 1, available, mapping)] + [
            score(index + 1, available - {other}, {**mapping, node: other}) for other in available
        ])

    if not left or not right:
        return len(predicted & reference)
    return score(0, right, {})


def metrics(graph, predicted, reference, motif=None, bindings=None):
    p, r = set(predicted), set(reference)
    shared = overlap(p, r)
    grounded = {t for t in p if not nodes((t,))}
    absent = sum(t not in graph for t in grounded)
    anonymous = p - grounded
    coherent = not anonymous or satisfies(graph, anonymous)
    proof = Graph()
    for triple in p:
        proof.add(triple)
    return {
        "appartenance_kg": absent == 0 and coherent,
        "triplets_groundes_absents": absent,
        "appartenance_anonyme_coherente": coherent,
        "communs": shared, "manquants": len(r) - shared, "supplementaires": len(p) - shared,
        "precision": shared / len(p) if p else float(not r),
        "rappel": shared / len(r) if r else 1.0,
        "f1": 2 * shared / (len(p) + len(r)) if p or r else 1.0,
        "egalite_stricte": shared == len(p) == len(r),
        "couverture_reference": shared == len(r),
        "satisfaction_motif": satisfies(proof, r if motif is None else motif, bindings),
    }
