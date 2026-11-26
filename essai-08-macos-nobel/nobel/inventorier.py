"""Mesures RDF explicites, sans import réseau ni inférence."""
import json
import resource
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from time import perf_counter

import rdflib
from rdflib import BNode, Graph, Literal, URIRef
from rdflib.namespace import DC, DCTERMS, FOAF, OWL, RDF, RDFS, SKOS

ROOT = Path(__file__).resolve().parent
LEXICAL = (RDFS.label, SKOS.prefLabel, SKOS.altLabel, FOAF.name)
rdflib.NORMALIZE_LITERALS = False


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def load(path, fmt):
    start = perf_counter()
    graph = Graph().parse(path, format=fmt)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return graph, {"secondes": perf_counter() - start, "triplets": len(graph),
                   "pic_rss_processus_octets": rss if sys.platform == "darwin" else rss * 1024}


def identifier(term):
    return term.n3()


def distribution(values):
    values = sorted(values)
    if not values:
        return {"histogramme": {}, "moyenne": None, "mediane": None, "max": None, "quantiles": {}}
    return {"histogramme": dict(Counter(values)), "moyenne": sum(values) / len(values),
            "mediane": median(values), "max": values[-1],
            "quantiles": {str(q): values[(len(values) * q + 99) // 100 - 1] for q in (25, 50, 75, 90, 95, 99)}}


def inspect(graph):
    subjects, predicates, objects = set(), Counter(), set()
    incoming, outgoing, literal_predicates = Counter(), Counter(), Counter()
    types, lexical = defaultdict(set), defaultdict(set)
    parent = {}

    def find(node):
        while node != parent[node]:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for s, p, o in graph:
        subjects.add(s)
        predicates[p] += 1
        objects.add(o)
        parent.setdefault(s, s)
        if isinstance(o, Literal):
            literal_predicates[p] += 1
            if p in LEXICAL:
                lexical[p].add(s)
            continue
        parent.setdefault(o, o)
        outgoing[s] += 1
        incoming[o] += 1
        parent[find(o)] = find(s)
        if p == RDF.type:
            types[s].add(o)

    relations = Counter()
    for s, p, o in graph:
        if p != RDF.type and s in types and o in types:
            relations.update((identifier(a), identifier(p), identifier(b)) for a in types[s] for b in types[o])

    terms = subjects | set(predicates) | objects
    literals = {o for o in objects if isinstance(o, Literal)}
    components = Counter(find(v) for v in parent)
    classes = Counter(t for ts in types.values() for t in ts)
    return {
        "triplets": len(graph), "sujets": len(subjects), "predicats_distincts": len(predicates),
        "objets": len(objects), "uri": sum(isinstance(t, URIRef) for t in terms),
        "noeuds_anonymes": sum(isinstance(t, BNode) for t in terms), "litteraux": len(literals),
        "types_litteraux": dict(Counter(str(t.datatype or (RDF.langString if t.language else "sans datatype explicite")) for t in literals)),
        "litteraux_mal_types": dict(Counter(str(t.datatype) for t in literals if t.ill_typed)),
        "langues_litteraux": dict(Counter(t.language or "sans langue" for t in literals)),
        "classes": {identifier(k): v for k, v in classes.items()},
        "predicats": {identifier(k): v for k, v in predicates.items()},
        "predicats_litteraux": {identifier(k): v for k, v in literal_predicates.items()},
        "relations_classes": [{"sujet": a, "predicat": p, "objet": b, "triplets": n}
                              for (a, p, b), n in sorted(relations.items())],
        "ressources_multitypees": sum(len(v) > 1 for v in types.values()),
        "ressources_avec_annotation": len(set().union(*lexical.values())),
        "ressources_par_annotation": {identifier(k): len(v) for k, v in lexical.items()},
        "structure": {"sommets": len(parent), "degre_entrant": distribution(incoming[v] for v in parent),
                      "degre_sortant": distribution(outgoing[v] for v in parent),
                      "composantes": len(components), "principales_composantes": sorted(components.values(), reverse=True)[:20]},
    }


def ontology(schema, graph):
    classes = set(schema.subjects(RDF.type, OWL.Class)) | set(schema.subjects(RDF.type, RDFS.Class))
    property_types = (RDF.Property, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty,
                      OWL.FunctionalProperty, OWL.InverseFunctionalProperty, OWL.TransitiveProperty,
                      OWL.SymmetricProperty)
    properties = {s for kind in property_types for s in schema.subjects(RDF.type, kind)}
    used_types = set(graph.objects(None, RDF.type))
    used_props = set(graph.predicates())
    types = defaultdict(set)
    for s, _, o in graph.triples((None, RDF.type, None)):
        types[s].add(o)

    def coverage(used, declared):
        return {"utilises": len(used), "declares_parmi_utilises": len(used & declared),
                "sans_declaration_locale": sorted(map(identifier, used - declared)),
                "avec_label_schema": sum(any(schema.objects(x, RDFS.label)) for x in used),
                "avec_label_instances": sum(any(graph.objects(x, RDFS.label)) for x in used)}

    def triples(predicates):
        return sorted([list(map(identifier, t)) for p in predicates for t in schema.triples((None, p, None))])

    domains = []
    for p, domain in sorted(schema.subject_objects(RDFS.domain)):
        explicit = Counter("type explicite concordant" if domain in types[s]
                           else "autres types explicites" if types.get(s)
                           else "aucun type explicite" for s, _ in graph.subject_objects(p))
        domains.append({"propriete": identifier(p), "domaine": identifier(domain), "usages": dict(explicit)})

    return {
        "classes": sorted(map(identifier, classes)), "proprietes": sorted(map(identifier, properties)),
        "sous_classes": triples([RDFS.subClassOf]), "domaines_ranges": triples([RDFS.domain, RDFS.range]),
        "annotations": triples([*LEXICAL, RDFS.comment, DC.description, DCTERMS.description, SKOS.definition]),
        "imports": triples([OWL.imports]),
        "axiomes_owl": triples(sorted({p for p in schema.predicates() if str(p).startswith(str(OWL))} | {RDF.type})),
        "couverture_classes": coverage(used_types, classes), "couverture_predicats": coverage(used_props, properties),
        "domaines_usages_explicites": domains,
    }
