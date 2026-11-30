"""Resolve English labels from local RDF with explicit provenance."""

from collections import defaultdict
from dataclasses import asdict, dataclass
import json
import re
from urllib.parse import unquote, urlsplit

from rdflib import Literal, RDF, URIRef, XSD
from rdflib.namespace import DCTERMS, FOAF, RDFS, SKOS

PRIMARY = (SKOS.prefLabel, RDFS.label, FOAF.name, DCTERMS.title)
ALIASES = (SKOS.altLabel, FOAF.givenName, FOAF.familyName)


def key(text):
    return " ".join(text.split()).casefold()


def _english(term):
    return isinstance(term, Literal) and (term.language is None or term.language.lower().split("-")[0] == "en")


def _words(text):
    words = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
    words = " ".join(re.sub(r"[_-]+", " ", words).split())
    return words.lower() if text[:1].islower() and words != text else words


@dataclass(frozen=True)
class Label:
    text: str
    source: str
    annotation: str | None = None
    language: str | None = None
    ambiguous_with: tuple[str, ...] = ()

    def document(self):
        return asdict(self)


class Lexicon:
    def __init__(self, graph, ontology=None):
        self.labels = defaultdict(list)
        self.aliases = defaultdict(set)
        self.entity_iris = set()
        self.predicate_iris = set()
        self.class_iris = set()
        for source, data in (("explicit_label", graph), ("ontology_annotation", ontology)):
            if data is None:
                continue
            for predicate in (*PRIMARY, *ALIASES):
                for term, label in data.subject_objects(predicate):
                    if isinstance(term, URIRef) and _english(label) and key(str(label)):
                        text = _words(str(label)) if not re.search(r"\s", str(label)) and predicate in (
                            RDFS.label, SKOS.prefLabel) else " ".join(str(label).split())
                        self.labels[term].append((source, predicate, label, text))
                        self.aliases[key(text)].add(str(term))
            for subject, predicate, obj in data:
                self.entity_iris.update(term for term in (subject, predicate, obj) if isinstance(term, URIRef))
                self.predicate_iris.add(str(predicate))
                if predicate == RDF.type and isinstance(obj, URIRef):
                    self.class_iris.add(str(obj))
        self.local_labels = defaultdict(set)
        for term in self.entity_iris:
            local = self._local(term)
            if local:
                self.local_labels[key(local)].add(str(term))

    @staticmethod
    def _local(term):
        parts = urlsplit(str(term))
        local = unquote(parts.fragment or parts.path.rstrip("/").split("/")[-1].split(":")[-1])
        if not re.fullmatch(r"[A-Za-z]+(?:[ _-][A-Za-z]+)*", local):
            return None
        # The authority/path itself is never a label for a trailing delimiter.
        return _words(local)

    def resolve(self, term, role):
        if isinstance(term, Literal):
            if not str(term) or any(ord(char) < 32 for char in str(term)):
                return Label(term.n3(), "formal_fallback")
            if term.datatype in (XSD.integer, XSD.decimal) and re.fullmatch(r"-?\d+(?:\.\d+)?", str(term)):
                return Label(str(term), "rdf_literal")
            if term.datatype not in (None, XSD.string) or term.language:
                return Label(term.n3(), "formal_fallback")
            return Label(json.dumps(str(term), ensure_ascii=False), "rdf_literal")
        if not isinstance(term, URIRef):
            return Label(term.n3(), "formal_fallback")
        candidates = sorted(self.labels[term], key=lambda item: (
            item[1] in ALIASES, item[0] != "explicit_label", item[3] == str(term),
            item[2].language is None, (*PRIMARY, *ALIASES).index(item[1]), key(item[3]), item[3]))
        peers = {"class": self.class_iris, "predicate": self.predicate_iris}.get(role)

        def conflicts(candidates):
            alternatives = candidates - {str(term)}
            return tuple(sorted(alternatives if peers is None else alternatives & peers))
        if candidates:
            source, predicate, label, text = candidates[0]
            if text == str(term):
                return Label(term.n3(), "formal_fallback")
            return Label(text, source, str(predicate), label.language, conflicts(self.aliases[key(text)]))
        local = self._local(term)
        if local:
            return Label(local, "iri_local_name",
                         ambiguous_with=conflicts(self.local_labels[key(local)] | self.aliases[key(local)]))
        return Label(term.n3(), "formal_fallback")

    def collisions(self, text):
        return sorted(self.aliases[key(text)])
