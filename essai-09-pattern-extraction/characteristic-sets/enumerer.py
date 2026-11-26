"""Étoiles bornées, identifiants et support conjoint exact par index."""
from dataclasses import dataclass
from itertools import combinations, islice, product
from math import comb, prod

from rdflib import RDF, URIRef

from extraire import encode, feature
from hashlib import sha256
import json

MAX_WIDTH = 4
PER_SIGNATURE = 420
PER_WIDTH = 900
BUDGET = 2500
THRESHOLDS = (1, 2, 5)


@dataclass(frozen=True)
class Arc:
    direction: str
    predicate: URIRef
    constant: object = None
    kind: str = ""
    datatype: str = ""
    language: str = ""
    neighbor_types: tuple = ()

    def key(self):
        return (self.direction, str(self.predicate), self.constant.n3() if self.constant is not None else "",
                self.kind, self.datatype, self.language, tuple(sorted(map(str, self.neighbor_types))))

    def json(self):
        return {"direction": self.direction, "predicat": str(self.predicate),
                "constante": encode(self.constant) if self.constant is not None else None,
                "nature": self.kind or None, "datatype": self.datatype or None,
                "langue": self.language or None, "types_voisin": list(sorted(map(str, self.neighbor_types)))}


def normalize(arcs, types=()):
    return tuple(sorted(set(arcs), key=Arc.key)), tuple(sorted(set(types)))


def pattern_id(arcs, types=()):
    arcs, types = normalize(arcs, types)
    token = json.dumps(([a.key() for a in arcs], list(map(str, types))), ensure_ascii=False)
    return "cs-" + sha256(token.encode()).hexdigest()[:20]


def query(arcs, types=(), *, count=False, limit=None):
    body = [f"?centre a {t.n3()} ." for t in types]
    guards = []
    for i, a in enumerate(arcs, 1):
        value = a.constant.n3() if a.constant is not None else f"?v{i}"
        s, o = (value, "?centre") if a.direction == "in" else ("?centre", value)
        body.append(f"{s} {a.predicate.n3()} {o} .")
        body.extend(f"{value} a {t.n3()} ." for t in a.neighbor_types)
        if a.kind:
            fn = {"iri": "isIRI", "bnode": "isBlank", "literal": "isLiteral"}[a.kind]
            guards.append(f"{fn}({value})")
        if a.datatype:
            guards.append(f"DATATYPE({value}) = <{a.datatype}>")
        if a.language:
            guards.append(f"LANG({value}) = {json.dumps(a.language)}")
    body.extend(f"FILTER ({condition})" for condition in guards)
    select = "(COUNT(DISTINCT ?centre) AS ?centres) (COUNT(*) AS ?liaisons)" if count else "*"
    return f"SELECT {select} WHERE {{\n  " + "\n  ".join(body) + "\n}\n" + (f"LIMIT {limit}\n" if limit else "")


def branch_values(index, center, arc):
    terms = index.edges[center].get((arc.direction, arc.predicate), ())
    if not (arc.kind or arc.datatype or arc.language or arc.neighbor_types or arc.constant is not None):
        return terms
    return [t for t in terms if accepts(index, t, arc)]


def accepts(index, term, arc):
    kind, datatype, language, types = feature(term, index.types)
    return ((arc.constant is None or term == arc.constant) and (not arc.kind or arc.kind == kind)
            and (not arc.datatype or arc.datatype == datatype)
            and (not arc.language or arc.language == language)
            and set(map(str, arc.neighbor_types)).issubset(types))


def support(index, arcs, types=(), exact=None, budget=BUDGET):
    postings = [index.postings.get((a.direction, a.predicate), set()) for a in arcs]
    centers = set.intersection(*postings) if postings else set(index.edges)
    total = 0
    proof_sets = set()
    injective_proof = len({a.predicate for a in arcs}) == len(arcs)
    example = None
    example_center = None
    kept = 0
    typed = 0
    signature = frozenset((a.direction, a.predicate) for a in arcs)
    for center in centers:
        if types and not set(types).issubset(index.types[center]):
            continue
        branch = [branch_values(index, center, a) for a in arcs]
        n = prod(map(len, branch))
        if not n:
            continue
        kept += 1
        typed += bool(index.types[center])
        total += n
        context = {(center, RDF.type, t) for t in types}

        def instantiate(vals):
            proof = set(context)
            for arc, term in zip(arcs, vals):
                proof.add((term, arc.predicate, center) if arc.direction == "in" else (center, arc.predicate, term))
                proof.update((term, RDF.type, t) for t in arc.neighbor_types)
            return frozenset(proof)
        if example_center is None or center < example_center:
            example_center = center
            one = [min(values) for values in branch]
            proof = instantiate(one)
            assert all(t in index.graph for t in proof)
            example = {"centre": encode(center), "triplets": [[encode(t) for t in row] for row in sorted(proof)]}
        if total <= budget and not injective_proof:
            proof_sets.update(instantiate(vals) for vals in product(*branch))
        elif total > budget:
            proof_sets.clear()
    return {"support_exact_signature": (exact or {}).get(signature, 0),
            "support_inclusion_structurelle": len(centers), "centres": kept,
            "centres_types": typed, "centres_non_types": kept - typed,
            "liaisons": total, "preuves_distinctes": (total if injective_proof else len(proof_sets)) if total <= budget else None,
            "statut": "comptage exhaustif" if total <= budget else "preuves hors budget, comptage exact des liaisons",
            "exemple": example}


def enumerate_stars(groups, *, per_signature=PER_SIGNATURE, per_width=PER_WIDTH):
    counts = {k: {} for k in range(1, MAX_WIDTH + 1)}
    trimmed = {k: {"signatures_tronquees": 0, "sous_ensembles_non_parcourus": 0,
                   "candidats_uniques_ecartes_apres_parcours": 0} for k in counts}
    for (keys, _, _), centers in sorted(groups.items(), key=lambda row: (-len(row[1]), row[0][0])):
        keys = tuple(e for e in keys if e[1] != RDF.type)
        for k, out in counts.items():
            possible = comb(len(keys), k)
            if possible > per_signature:
                trimmed[k]["signatures_tronquees"] += 1
                trimmed[k]["sous_ensembles_non_parcourus"] += possible - per_signature
            for pattern in islice(combinations(keys, k), per_signature):
                out[pattern] = out.get(pattern, 0) + len(centers)
    chosen = []
    for k, out in counts.items():
        ranked = sorted(out, key=lambda p: (-out[p], p))
        trimmed[k]["candidats_uniques_ecartes_apres_parcours"] = max(0, len(ranked) - per_width)
        chosen.extend(ranked[:per_width])
    return chosen, trimmed
