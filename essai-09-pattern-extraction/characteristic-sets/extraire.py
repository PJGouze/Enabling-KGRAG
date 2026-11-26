"""Index des signatures RDF, avec profils explicites des termes."""
import json
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

import rdflib
from rdflib import BNode, Graph, Literal, URIRef
from rdflib.namespace import RDF, XSD

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[1]
SHEXER = ROOT.parent / "shexer"
NOBEL = PROJECT / "essai-08-macos-nobel/nobel"
sys.path.append(str(NOBEL))
from echantillonner import canonicalize

rdflib.NORMALIZE_LITERALS = False
TYPE = ("out", RDF.type)


def read(path):
    return json.loads(path.read_text())


def save(path, data, indent=2):
    path.write_text(json.dumps(data, indent=indent, ensure_ascii=False, sort_keys=True) + "\n")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load_inputs():
    for name, meta in read(SHEXER / "manifest.json")["entrees"].items():
        path = PROJECT / meta["fichier_relatif_au_depot"]
        if digest(path) != meta["sha256"]:
            raise ValueError(f"Empreinte invalide : {path}")
        graph = Graph().parse(path, format=meta["format"])
        if len(graph) != meta["triplets"]:
            raise ValueError(f"Nombre de triplets incorrect : {path}")
        yield name, canonicalize(graph)


def encode(term):
    if isinstance(term, Literal):
        return {"type": "literal", "value": str(term),
                **({"datatype": str(term.datatype)} if term.datatype else {}),
                **({"xml:lang": term.language} if term.language else {})}
    return {"type": "bnode" if isinstance(term, BNode) else "uri", "value": str(term)}


def feature(term, types):
    if isinstance(term, Literal):
        return ("literal", str(term.datatype or (RDF.langString if term.language else XSD.string)),
                term.language or "", ())
    return ("bnode" if isinstance(term, BNode) else "iri", "", "", tuple(sorted(map(str, types.get(term, ())))))


class Index:
    def __init__(self, graph):
        self.graph = graph
        self.types = defaultdict(set)
        self.edges = defaultdict(lambda: defaultdict(set))
        self.subjects = set()
        self.postings = defaultdict(set)
        for s, p, o in graph:
            self.subjects.add(s)
            self.edges[s]["out", p].add(o)
            self.postings["out", p].add(s)
            if not isinstance(o, Literal):
                self.edges[o]["in", p].add(s)
                self.postings["in", p].add(o)
            if p == RDF.type and isinstance(o, URIRef):
                self.types[s].add(o)

    def groups(self, variant):
        groups = defaultdict(list)
        for center in sorted(self.subjects if variant == "classique" else self.edges):
            keys = tuple(sorted(e for e in self.edges[center] if
                                (e[0] == "out" if variant == "classique" else True)))
            if variant == "sans-types":
                keys = tuple(e for e in keys if e[1] != RDF.type)
            if variant == "typee":
                keys = tuple(e for e in keys if e[1] != RDF.type)
                info = tuple((e, tuple(sorted({feature(t, self.types) for t in self.edges[center][e]})))
                             for e in keys)
                groups[keys, tuple(sorted(self.types[center])), info].append(center)
            else:
                groups[keys, (), ()].append(center)
        return groups

    def report(self, variant):
        groups = self.groups(variant)
        population = sum(map(len, groups.values()))
        records = []
        for (keys, types, neighbors), centers in sorted(groups.items()):
            histogram = Counter(tuple(sorted(map(str, self.types[c]))) for c in centers)
            records.append({
                "predicats": [{"direction": d, "uri": str(p)} for d, p in keys],
                "nombre_predicats": len(keys), "support_exact": len(centers),
                "frequence_relative": len(centers) / population,
                "centres": [encode(c) for c in centers],
                "exemples": [{"centre": encode(c), "objets_par_arc": [
                    [encode(v) for v in sorted(self.edges[c][e])[:3]] for e in keys]} for c in centers[:2]],
                "types_centre_signature": list(map(str, types)),
                "distribution_types": [{"types": t, "centres": n} for t, n in sorted(histogram.items())],
                "multiplicites": [dict(Counter(len(self.edges[c][e]) for c in centers)) for e in keys],
                "profils_voisins": [{"direction": d, "predicat": str(p), "valeurs": f} for (d, p), f in neighbors],
            })
        return {"population": population, "signatures": records}
