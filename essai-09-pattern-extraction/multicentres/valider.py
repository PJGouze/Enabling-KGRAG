"""Comptages BGP bornés et preuve témoin par le moteur historique."""
from collections import Counter, defaultdict
from time import perf_counter

from rdflib import Graph, Variable

LIMIT = 2500
STATES = 16000
SECONDS = 0.045


def instantiate(pattern, binding):
    return tuple(tuple(binding.get(v, v) for v in t) for t in pattern)


def query(pattern, binding=None):
    variables = sorted({v for t in pattern for v in t if isinstance(v, Variable)})
    lines = ["SELECT " + " ".join(v.n3() for v in variables) + " WHERE {"]
    if binding:
        keys = sorted(binding)
        lines.append("  VALUES (" + " ".join(k.n3() for k in keys) + ") { (" +
                     " ".join(binding[k].n3() for k in keys) + ") }")
    for triple in pattern:
        lines.append("  " + " ".join(v.n3() for v in triple) + " .")
    return "\n".join([*lines, "}"]) + "\n"


class Matcher:
    def __init__(self, graph):
        self.graph = graph
        self.freq = Counter(p for _, p, _ in graph)

    def count(self, pattern, limit=LIMIT, states=STATES, seconds=SECONDS):
        start = perf_counter()
        deadline = start + seconds
        visited = 0
        images, injective = defaultdict(set), defaultdict(set)
        answers, exact_count = set(), 0
        proofs = set()
        witness = None
        status = "exhaustif"
        variables = sorted({v for t in pattern for v in t if isinstance(v, Variable)})

        def walk(remaining, bindings):
            nonlocal visited, witness, exact_count, status
            if perf_counter() >= deadline or visited >= states:
                status = "budget temps ou états dépassé"
                return
            if not remaining:
                if exact_count >= limit:
                    status = "budget liaisons dépassé"
                    return
                row = tuple(bindings[v] for v in variables)
                if witness is None:
                    witness = bindings
                answers.add(row)
                proof = frozenset(instantiate(pattern, bindings))
                proofs.add(proof)
                exact_count += 1
                for v, value in bindings.items():
                    images[v].add(value)
                    if len(set(row)) == len(row):
                        injective[v].add(value)
                return
            current = min(remaining, key=lambda t: (
                -sum(not isinstance(x, Variable) or x in bindings for x in (t[0], t[2])),
                self.freq[t[1]], t,
            ))
            rest = [t for t in remaining if t != current]
            filtered = tuple(bindings.get(x) if isinstance(x, Variable) else x for x in current)
            for ground in self.graph.triples(filtered):
                if status != "exhaustif":
                    break
                visited += 1
                extended = bindings.copy()
                for x, value in zip(current, ground):
                    if isinstance(x, Variable):
                        if x in extended and extended[x] != value:
                            break
                        extended[x] = value
                else:
                    walk(rest, extended)

        walk(list(pattern), {})
        exact = status == "exhaustif"
        return witness, {
            "statut": status, "liaisons_distinctes": len(answers) if exact else None,
            "preuves_distinctes": len(proofs) if exact else None,
            "images_par_variable": {str(v): len(images[v]) for v in variables} if exact else None,
            "mni_injectif_recalcule": min((len(injective[v]) for v in variables), default=0) if exact else None,
            "mni_injectif_borne_inferieure": min((len(injective[v]) for v in variables), default=0),
            "liaisons_explorees_borne_inferieure": len(answers), "etats": visited,
            "secondes": perf_counter() - start,
        }


def witness_binding(pattern, witness):
    graph = Graph()
    for t in witness:
        graph.add(t)
    # La taille du graphe témoin est celle du motif.
    binding, _ = Matcher(graph).count(pattern, limit=1, seconds=1)
    return binding
