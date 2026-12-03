"""Small generic lexical controls with synthetic RDF."""
import unittest

from rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef
from rdflib.namespace import DCTERMS

from enabling_kgrag.verbalisation.lexical_resources import DictionaryEntry, LayeredLexicon, LexicalResource, PrefixRoute
from enabling_kgrag.verbalisation.semantic import ParseIssue, label_cache

EX = Namespace("https://example.org/entity/")
DIRECT = Namespace("https://example.org/relation/")


class LexicalTests(unittest.TestCase):
    def test_configured_route_and_unchanged_graph(self):
        graph = Graph().add((EX["1"], DIRECT["P7"], EX["2"])).add((EX["1"], DIRECT["X9"], EX["2"]))
        before = set(graph)
        annotation = Graph().add((EX["P7"], RDFS.label, Literal("has award", lang="en")))
        annotation.add((EX["P7"], RDFS.label, Literal("has award", lang="en-us")))
        route = PrefixRoute("predicate", str(DIRECT), str(EX), r"P[0-9]+")
        vocabulary = LayeredLexicon(graph, resources=[LexicalResource("frozen ontology", annotation, routes=(route,))])
        selected = vocabulary.resolve(DIRECT["P7"], "predicate")
        self.assertEqual(selected.source, "derived_mapping")
        self.assertEqual(selected.language, "en")
        self.assertEqual(selected.provenance["subject"], str(EX["P7"]))
        self.assertEqual(label_cache(vocabulary).resolve(selected.text, "predicate"), DIRECT["P7"])
        self.assertEqual(vocabulary.resolve(DIRECT["X9"], "predicate").source, "formal_fallback")
        self.assertEqual(set(graph), before)
        self.assertNotIn((EX["P7"], RDFS.label, Literal("has award", lang="en")), graph)

    def test_duplicate_titles_and_identifier_conflict(self):
        a,b = EX["100"], EX["101"]
        graph = Graph().add((a, DIRECT.cites, b))
        resource = Graph()
        for term in (a, b):
            resource.add((term, DCTERMS.title, Literal("A Study")))
            resource.add((term, DCTERMS.identifier, Literal("same-id")))
        vocabulary = LayeredLexicon(graph, resources=[
            LexicalResource("catalogue", resource, identifier_paths=((DCTERMS.identifier,),))
        ])
        context = label_cache(vocabulary)
        with self.assertRaisesRegex(ParseIssue, "ambiguous_entity"):
            context.resolve("A Study", "entity")
        one = vocabulary.resolve(a, "entity")
        two = vocabulary.resolve(b, "entity")
        self.assertNotEqual(one.text, two.text)
        self.assertEqual(one.source, "disambiguated_alias")
        self.assertEqual(context.resolve(one.text, "entity"), a)
        self.assertEqual(context.resolve(two.text, "entity"), b)

    def test_explicit_identifier_before_opaque_alias(self):
        a,b = EX["100"], EX["101"]
        graph = Graph().add((a, DIRECT.cites, b))
        for term, ident in ((a, "DOI-A"), (b, "DOI-B")):
            graph.add((term, DCTERMS.title, Literal("A Study")))
            graph.add((term, DCTERMS.identifier, Literal(ident)))
        vocab = LayeredLexicon(graph)
        self.assertEqual(vocab.resolve(a, "entity").text, "A Study (DOI-A)")

    def test_dictionary_description_and_exact_literal(self):
        entity, cls = EX["123"], EX["456"]
        graph = Graph().add((entity, RDF.type, cls)).add((cls, RDFS.comment, Literal("Curated collection", lang="en")))
        dictionary = [DictionaryEntry(entity, "entity", "The collection", "audited dictionary"),
                      DictionaryEntry(EX["999"], "entity", "Outside anchor", "audited dictionary")]
        vocab = LayeredLexicon(graph, dictionary=dictionary)
        self.assertEqual(vocab.resolve(entity, "entity").source, "explicit_dictionary")
        self.assertEqual(vocab.resolve(cls, "class").source, "derived_description")
        self.assertEqual(label_cache(vocab).resolve("Curated collection", "class"), cls)
        self.assertEqual(label_cache(vocab).resolve("Outside anchor", "entity"), EX["999"])
        self.assertEqual(label_cache(vocab).resolve('"010"^^<http://www.w3.org/2001/XMLSchema#integer>', "entity").n3(),
                         '"010"^^<http://www.w3.org/2001/XMLSchema#integer>')
        self.assertEqual(vocab.resolve(URIRef("https://example.org/888"), "entity").source, "formal_fallback")


if __name__ == "__main__":
    unittest.main()
