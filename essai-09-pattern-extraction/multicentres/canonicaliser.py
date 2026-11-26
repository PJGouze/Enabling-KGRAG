"""Identités exactes des petits BGP modulo renommage des variables."""
from collections import defaultdict
from hashlib import sha256
from itertools import permutations, product

from rdflib import Variable


def canonical(triples, root=None, guards=()):
    triples = set(triples)
    variables = {x for t in triples for x in t if isinstance(x, Variable)}
    if root is not None and root not in variables:
        raise ValueError("Le centre doit appartenir au motif")
    guards = tuple(sorted(set(guards)))
    if any(v not in variables for v, _ in guards):
        raise ValueError("Toute garde doit porter sur une variable du motif")
    colors = defaultdict(list)
    for v in variables:
        incident = []
        for t in triples:
            if v in t:
                incident.append(tuple("SELF" if x == v else "VAR" if isinstance(x, Variable) else x.n3() for x in t))
        key = (v == root, tuple(sorted(incident)), tuple(c for x, c in guards if x == v))
        colors[key].append(v)

    best_key, best_value = None, None
    for order in product(*(permutations(colors[k]) for k in sorted(colors))):
        names = {v: Variable(f"v{i}") for i, v in enumerate(x for group in order for x in group)}
        rows = tuple(sorted(tuple(names.get(x, x) for x in row) for row in triples))
        guard_rows = tuple(sorted((names[v], code) for v, code in guards))
        renamed_root = names.get(root)
        key = (tuple(tuple(x.n3() for x in t) for t in rows),
               renamed_root.n3() if renamed_root is not None else "",
               tuple((v.n3(), c) for v, c in guard_rows))
        if best_key is None or key < best_key:
            best_key, best_value = key, (rows, renamed_root, guard_rows)
    return best_value


def identifier(triples, root=None, guards=()):
    rows, center, restrictions = canonical(triples, root, guards)
    return "mc-" + sha256(repr((rows, center, restrictions)).encode()).hexdigest()[:20]


def structure(witness):
    """Une ressource répétée conserve la même identité, y compris à la fermeture."""
    nodes = sorted({x for s, _, o in witness for x in (s, o)})
    names = {v: Variable(f"n{i}") for i, v in enumerate(nodes)}
    return canonical((names[s], p, names[o]) for s, p, o in witness)[0]
