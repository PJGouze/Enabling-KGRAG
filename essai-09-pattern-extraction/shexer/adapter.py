"""Projection existentielle et partielle du SHACL émis par sheXer."""
from dataclasses import dataclass

from rdflib import BNode, Literal, URIRef, Variable
from rdflib.namespace import RDF, SH, XSD

NATIVE_DATATYPE = URIRef(str(SH) + "dataType")
ROOT_VAR = Variable("centre")
KINDS = {SH.IRI, SH.BlankNode, SH.Literal, SH.BlankNodeOrIRI, SH.BlankNodeOrLiteral, SH.IRIOrLiteral}


@dataclass(frozen=True)
class Edge:
    path: URIRef
    inverse: bool
    constant: object = None
    datatype: object = None
    target_class: object = None
    kind: object = None

    def triple(self, value):
        return (value, self.path, ROOT_VAR) if self.inverse else (ROOT_VAR, self.path, value)

    def accepts(self, term):
        datatype = term.datatype or (RDF.langString if term.language else XSD.string) if isinstance(term, Literal) else None
        kind = SH.IRI if isinstance(term, URIRef) else SH.BlankNode if isinstance(term, BNode) else SH.Literal
        allowed = {
            SH.BlankNodeOrIRI: {SH.BlankNode, SH.IRI},
            SH.BlankNodeOrLiteral: {SH.BlankNode, SH.Literal},
            SH.IRIOrLiteral: {SH.IRI, SH.Literal},
        }
        return (self.datatype is None or datatype == self.datatype) and (
            self.kind is None or kind in allowed.get(self.kind, {self.kind})
        )


def shapes(graph):
    for shape in sorted(graph.subjects(RDF.type, SH.NodeShape)):
        targets = sorted(set(graph.objects(shape, SH.targetClass)))
        properties = list(graph.objects(shape, SH.property))
        if not targets:
            yield shape, None, [], [{"raison": "Aucune classe cible", "contraintes": len(properties)}]
        for target in targets:
            edges, rejected = [], []
            for prop in properties:
                path = graph.value(prop, SH.path)
                nested_inverse = graph.value(prop, SH.property)
                if path is None and isinstance(nested_inverse, BNode) and graph.value(nested_inverse, SH.inversePath):
                    path = nested_inverse
                inv = isinstance(path, BNode) and graph.value(path, SH.inversePath)
                predicate = inv or path
                target_node = graph.value(prop, SH.node)
                target_class = graph.value(prop, SH["class"])
                if target_node is not None:
                    target_classes = set(graph.objects(target_node, SH.targetClass))
                    if len(target_classes) != 1 or target_class is not None:
                        rejected.append({"raison": "Référence de forme sans cible de classe unique"})
                        continue
                    target_class = next(iter(target_classes))
                # Les annotations de provenance et les cardinalités restent hors de la projection.
                supported = {SH.path, SH.minCount, SH.maxCount, SH.datatype, NATIVE_DATATYPE, SH.nodeKind, SH.node,
                             SH["class"], SH.property, SH.hasValue, SH["in"], SH.name, SH.description, SH.order, SH.severity}
                unsupported = sorted(str(p) for p in graph.predicates(prop) if str(p).startswith(str(SH)) and p not in supported)
                members = graph.value(prop, SH["in"])
                values = list(graph.items(members)) if members is not None else []
                kind = graph.value(prop, SH.nodeKind)
                constant = graph.value(prop, SH.hasValue)
                if (unsupported or (nested_inverse is not None and nested_inverse != path) or not isinstance(predicate, URIRef) or (inv and len(list(graph.predicate_objects(path))) != 1)
                        or (members is not None and len(values) != 1) or (values and constant is not None)
                        or (kind is not None and kind not in KINDS) or graph.value(prop, SH.maxCount) == Literal(0)):
                    rejected.append({"predicat": str(predicate) if isinstance(predicate, URIRef) else None,
                                     "raison": "Chemin, disjonction, contrainte négative ou valeur non projetable",
                                     "predicats_shacl": sorted(set(map(str, graph.predicates(prop))))})
                    continue
                edge = Edge(predicate, bool(inv), values[0] if values else constant,
                            (graph.value(prop, SH.datatype) or graph.value(prop, NATIVE_DATATYPE)), target_class, kind)
                native = {
                    str(p): sorted(o.n3() for o in graph.objects(prop, p) if not isinstance(o, BNode))
                    for p in set(graph.predicates(prop))
                }
                edges.append((edge, native))
            yield shape, target, sorted(edges, key=lambda item: repr(item[0])), sorted(rejected, key=str)


def pattern(target, edges):
    triples = [(ROOT_VAR, RDF.type, target)]
    guards = {}
    for index, edge in enumerate(edges, 1):
        end = edge.constant if edge.constant is not None else Variable(f"v{index}")
        triple = edge.triple(end)
        if triple not in triples:
            triples.append(triple)
        if edge.target_class:
            constraint = (end, RDF.type, edge.target_class)
            if constraint not in triples:
                triples.append(constraint)
        guards[end] = edge
    return triples, guards


def matches(smaller, larger):
    """Inclusion sous un renommage injectif des variables, constantes inchangées."""
    def search(index, mapping):
        if index == len(smaller):
            return True
        for other in larger:
            candidate = dict(mapping)
            for a, b in zip(smaller[index], other):
                if isinstance(a, Variable):
                    if not isinstance(b, Variable) or (a in candidate and candidate[a] != b):
                        break
                    if a not in candidate and b in candidate.values():
                        break
                    candidate[a] = b
                elif a != b:
                    break
            else:
                if search(index + 1, candidate):
                    return True
        return False
    return search(0, {})
