"""Conversions RDF/ligne GraMi explicites, avec dictionnaire RDF réversible."""
from collections import Counter

from rdflib import BNode, Graph, Literal, RDF, URIRef


def term_record(term):
    return {"kind": "bnode" if isinstance(term, BNode) else "literal" if isinstance(term, Literal) else "iri",
            "value": str(term), "datatype": str(term.datatype) if isinstance(term, Literal) and term.datatype else None,
            "lang": term.language if isinstance(term, Literal) else None}


def term(record):
    if record["kind"] == "literal":
        dt = record["datatype"]
        return Literal(record["value"], datatype=URIRef(dt) if dt else None,
                       lang=record["lang"], normalize=False)
    return (BNode if record["kind"] == "bnode" else URIRef)(record["value"])


def encode(graph, mode="direct", include_types=False):
    if mode not in {"direct", "incidence"}:
        raise ValueError(mode)
    triples = sorted(graph)
    nodes = sorted({n for s, _, o in triples for n in (s, o)})
    ids = {n: i for i, n in enumerate(nodes)}
    pred = sorted({str(p) for _, p, _ in triples})
    labels = {p: i + 3 for i, p in enumerate(pred)}
    omitted = [(ids[s], labels[str(p)], ids[o]) for s, p, o in triples if p == RDF.type and not include_types]
    omitted_set = set(omitted)
    selected = [(ids[s], labels[str(p)], ids[o]) for s, p, o in triples
                if (ids[s], labels[str(p)], ids[o]) not in omitted_set]
    # Exclure du .lg les sommets qui n'ont aucune arête dans la projection.
    # La table de métadonnées conserve les autres termes et les rdf:type.
    active = sorted({v for s, _, o in selected for v in (s, o)})
    numbering = {old: i for i, old in enumerate(active)}
    vertices = [f"v {i} 0" for i in range(len(active))]
    edges = []
    for j, (s, p, o) in enumerate(selected):
        if mode == "direct":
            edges.append(f"e {numbering[s]} {numbering[o]} {p}")
        else:
            assertion = len(active) + j
            vertices.append(f"v {assertion} {p}")
            edges.extend([f"e {numbering[s]} {assertion} 1", f"e {assertion} {numbering[o]} 2"])
    groups = Counter((s, o) for s, _, o in selected)
    return "\n".join(["t # 0", *vertices, *edges]) + "\n", {
        "mode": mode, "termes": list(map(term_record, nodes)), "predicats": {str(v): p for p, v in labels.items()},
        "sommets_rdf_actifs": active, "types_ecartes": omitted,
        "triplets_relationnels": len(selected), "sommets_lg": len(vertices), "aretes_lg": len(edges),
        "paires_paralleles": sum(n > 1 for n in groups.values()),
        "triplets_en_exces_sur_paires": sum(n - 1 for n in groups.values()),
        "boucles": sum(s == o for s, _, o in selected),
    }


def parse_lines(source):
    labels, edges = {}, []
    for line in source.splitlines():
        fields = line.split()
        if fields[:1] == ["v"]:
            a, b = map(int, fields[1:])
            labels[a] = b
        if fields[:1] == ["e"]:
            a, b, c = map(int, fields[1:])
            edges.append((a, c, b))
    return labels, edges


def collapse(labels, edges, mode):
    if mode == "direct":
        return edges
    incoming, outgoing = {}, {}
    for s, p, o in edges:
        if p == 1 and labels[s] == 0 and labels[o] != 0 and o not in incoming:
            incoming[o] = s
        elif p == 2 and labels[o] == 0 and labels[s] != 0 and s not in outgoing:
            outgoing[s] = o
        else:
            raise ValueError("Incidence incomplète ou non RDF")
    assertions = {v for v in labels if labels[v] != 0}
    if assertions != incoming.keys() or assertions != outgoing.keys():
        raise ValueError("Incidence incomplète")
    return [(incoming[v], labels[v], outgoing[v]) for v in sorted(assertions)]


def decode(source, meta):
    labels, edges = parse_lines(source)
    active = meta["sommets_rdf_actifs"]
    triples = [(active[s], p, active[o]) for s, p, o in collapse(labels, edges, meta["mode"])]
    graph = Graph()
    for s, p, o in [*triples, *meta["types_ecartes"]]:
        graph.add((term(meta["termes"][s]), URIRef(meta["predicats"][str(p)]), term(meta["termes"][o])))
    return graph
