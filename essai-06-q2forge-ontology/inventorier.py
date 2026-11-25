"""Consigne la provenance et la couverture URI des vocabulaires archivés."""
import json
from hashlib import sha256

from rdflib import Graph, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SKOS

from experimenter import ROOT, SOURCE, SOURCES, save

CLASSES = (OWL.Class, RDFS.Class)
PROPERTIES = (
    RDF.Property, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty,
    OWL.FunctionalProperty, OWL.InverseFunctionalProperty, OWL.TransitiveProperty,
    OWL.SymmetricProperty,
)
LABELS = (RDFS.label, SKOS.prefLabel, SKOS.altLabel)
DESCRIPTIONS = (RDFS.comment, SKOS.definition, DCTERMS.description)


def declared(graph, kinds):
    return {iri for kind in kinds for iri in graph.subjects(RDF.type, kind) if isinstance(iri, URIRef)}


def inventory():
    source = Graph().parse(SOURCE, format="turtle")
    ontologies = {
        name: Graph().parse(ROOT / "ontologies" / name, format=fmt, publicID=url)
        for name, (fmt, url, _) in SOURCES.items()
    }
    ontology_ids = set().union(*(declared(graph, (OWL.Ontology,)) for graph in ontologies.values()))
    loaded_terms = set().union(*(declared(graph, CLASSES + PROPERTIES) for graph in ontologies.values()))
    result = {}
    for name, graph in ontologies.items():
        _, url, namespace = SOURCES[name]
        classes = declared(graph, CLASSES)
        properties = declared(graph, PROPERTIES)
        used_classes = {term for term in source.objects(None, RDF.type) if str(term).startswith(namespace)}
        used_properties = {term for term in source.predicates() if str(term).startswith(namespace)}
        imports = {iri for iri in graph.objects(None, OWL.imports)}
        dependencies = {
            iri for predicate in (RDFS.subClassOf, RDFS.subPropertyOf, RDFS.domain, RDFS.range,
                                  OWL.equivalentClass, OWL.equivalentProperty, OWL.inverseOf)
            for iri in graph.objects(None, predicate)
            if isinstance(iri, URIRef) and iri not in loaded_terms
        }
        versions = {
            str(p): sorted({str(o) for s, o in graph.subject_objects(p)
                            if s in ontology_ids or str(s) == namespace})
            for p in (OWL.versionIRI, OWL.versionInfo, DCTERMS.issued, DCTERMS.modified)
        }

        def annotations(terms):
            return {
                "libelles": sum(any(next(graph.objects(term, p), None) is not None for p in LABELS)
                                for term in terms),
                "descriptions": sum(any(next(graph.objects(term, p), None) is not None for p in DESCRIPTIONS)
                                    for term in terms),
            }

        result[name] = {
            "url": url, "date_recuperation": "2026-11-25", "namespace": namespace,
            "sha256": sha256((ROOT / "ontologies" / name).read_bytes()).hexdigest(),
            "triplets": len(graph), "metadonnees_version": versions,
            "ontologies": sorted(declared(graph, (OWL.Ontology,))),
            "classes": sorted(classes), "proprietes": sorted(properties),
            "annotations_classes": annotations(classes), "annotations_proprietes": annotations(properties),
            "imports_owl": sorted(imports), "imports_non_resolus": sorted(imports - ontology_ids),
            "references_schema_sans_declaration_chargee": sorted(dependencies),
            "classes_utilisees": sorted(used_classes), "classes_utilisees_non_declarees": sorted(used_classes - classes),
            "proprietes_utilisees": sorted(used_properties),
            "proprietes_utilisees_non_declarees": sorted(used_properties - properties),
        }
    return result


if __name__ == "__main__":
    save(ROOT / "ontologies/inventaire.json", inventory())
