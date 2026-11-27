"""Construit les entrées contrôlées depuis les graphes archivés."""
import hashlib
import json
from pathlib import Path

from rdflib import Graph, Variable
from rdflib.compare import to_canonical_graph
from rdflib.plugins.sparql import prepareQuery

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]
GRAPHS = {
    "org": "essai-02-queryfy-local/upstream/org.ttl",
    "org-negatif": "essai-05-q2forge/org-jointure-negative.ttl",
    "nobel-small": "essai-08-macos-nobel/nobel/extraits/nobel-small.nt",
}
PREFIXES = """
PREFIX o: <http://www.w3.org/ns/org#>
PREFIX ex: <https://abc.def/ghi/>
PREFIX f: <http://xmlns.com/foaf/0.1/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX n: <http://data.nobelprize.org/terms/>
PREFIX l: <http://data.nobelprize.org/resource/laureate/>
PREFIX p: <http://data.nobelprize.org/resource/nobelprize/>
PREFIX c: <http://data.nobelprize.org/resource/category/>
PREFIX aw: <http://data.nobelprize.org/resource/laureateaward/>
PREFIX d: <http://purl.org/dc/terms/>
"""
PRIZE = "<http://data.nobelprize.org/resource/nobelprize/Chemistry/2014>"
AWARD = "<http://data.nobelprize.org/resource/laureateaward/Chemistry/2014/909>"
PRIZE_LEX = "the 2014 Nobel Prize in Chemistry"
AWARD_LEX = "Eric Betzig's individual award record"

def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")

def prepare(upstream):
    cases = []
    graphs = {key: Graph().parse(ROOT / path) for key, path in GRAPHS.items()}
    for key in ("org", "org-negatif"):
        graphs[key] = to_canonical_graph(graphs[key])
    hashes = {}
    for key, path in GRAPHS.items():
        with (ROOT / path).open("rb") as source:
            hashes[key] = hashlib.file_digest(source, "sha256").hexdigest()
    archived = json.loads((BASE.parent / "integration/resultats.json").read_text())["graphs"]

    def case(id_, group, graph_id, motif, patterns, fixed, target, lexical, context,
             expected, witness=None, parent=None):
        graph = graphs[graph_id]
        bgp = " . ".join(patterns) + " ."
        query = PREFIXES + f"SELECT * WHERE {{ {bgp} {fixed} }}"
        rows = sorted(
            (row.asdict() for row in graph.query(query)),
            key=lambda row: sorted((k, v.n3()) for k, v in row.items()),
        )
        if not rows:
            raise ValueError(f"{id_} sans témoin")
        witness_query = PREFIXES + f"SELECT * WHERE {{ {bgp} {fixed} {witness or ''} }}"
        witnesses = [row.asdict() for row in graph.query(witness_query)] if witness else rows
        if len(witnesses) != 1:
            raise ValueError(f"{id_} doit désigner exactement un témoin, obtenu: {len(witnesses)}")
        verification = witnesses[0]
        # Évalue le BGP normalisé par le moteur RDFLib pour retrouver ses triplets exacts.
        algebra = prepareQuery(PREFIXES + f"SELECT * WHERE {{ {bgp} }}").algebra
        triples = algebra.p.p.triples
        grounded = [tuple(verification[str(term)] if isinstance(term, Variable) else term
                          for term in triple) for triple in triples]
        assert all(triple in graph for triple in grounded)
        reference = archived[graph_id]["references"].get(motif)
        cases.append(dict(
            id=id_, protocole=group, graphe=graph_id, graph_sha256=hashes[graph_id],
            source_graphe=GRAPHS[graph_id], motif=motif, catalogue_id=reference["id"] if reference else None,
            triplets_sources=[[term.n3() for term in triple] for triple in grounded],
            triplets_motif=[[term.n3() for term in triple] for triple in triples],
            liaisons={k: v.n3() for k, v in sorted(verification.items())},
            verbalisation=context, origine_verbalisation="manuelle",
            reponse_designee=dict(variable=target, rdf=verification[target].n3(), texte=lexical),
            requete_verification=query, requete_temoin=witness_query,
            parametres_question=dict(orientation=target, restriction_sparql=fixed),
            reponses_reference=sorted({row[target].n3() for row in rows}),
            contraintes_attendues=expected, parent=parent,
        ))

    wdv_path = upstream / "Data/WDV_dataset.json"
    record = next(r for r in json.loads(wdv_path.read_text()) if r["theme_label"] == "Airport")
    for slot in ("subject", "property", "object"):
        cases.append(dict(
            id=f"WDV-{slot}", protocole="WDV", graphe="WDV", graph_sha256=None,
            empreinte_source=hashlib.sha256(wdv_path.read_bytes()).hexdigest(),
            motif="WDV:" + record["claim_id"], triplets_sources=None,
            liaisons={k: record.get(k) for k in
                      ("subject_id", "property_id", "object", "subject_label", "property_label", "object_label")},
            source_graphe="Data/WDV_dataset.json", verbalisation=record["verbalisation_unk_replaced"],
            origine_verbalisation="verbalisation préparée WDV, importée telle quelle",
            reponse_designee=dict(variable=slot, texte=record[slot + "_label"]),
            parametres_question=dict(orientation=slot, restriction_sparql=None),
            contraintes_attendues=["use", "orientation " + slot],
        ))
    case("A-ORG-1", "A", "org", "unitOf", ["ex:researchDep o:unitOf ?x"], "", "x",
         "Wonder Organization", "The Research Department is an organizational unit of Wonder Organization.",
         ["Research Department", "unitOf"])
    case("A-ORG-2", "A", "org", "surname", ["ex:charles f:surname ?x"], "", "x",
         "Turner", "Charles has the surname Turner.", ["Charles", "surname"])
    case("A-ORG-3", "A", "org", "member", ["?m o:member ?x"], "", "x",
         "Deborah", "Deborah is the member named in this membership record.",
         ["membership record", "member"], "VALUES ?x { ex:deborah }")
    case("A-N-1", "A", "nobel-small", "laureate", [f"{AWARD} n:laureate ?x"], "", "x",
         "Eric Betzig", "The individual 2014 Chemistry award record identifies Eric Betzig as its laureate.",
         ["individual award record", "laureate"])
    case("A-N-2", "A", "nobel-small", "year", [f"{PRIZE} n:year ?x"], "", "x",
         "2014", "This Nobel Prize in Chemistry was awarded in 2014.", ["Nobel Prize in Chemistry", "year"])
    case("A-N-3", "A", "nobel-small", "hasPart", [f"{PRIZE} d:hasPart ?x"], "", "x",
         AWARD_LEX, f"{PRIZE_LEX.capitalize()} includes {AWARD_LEX}.", ["2014", "Chemistry", "individual award record", "hasPart"],
         f"VALUES ?x {{ {AWARD} }}")
    org = ["?m o:member ?x", "?m o:organization ?unit", "?m o:role ?role", "?m a o:Membership"]
    org_fixed = "VALUES (?unit ?role) { (ex:researchDep ex:chiefResearchOfficer) }"
    org_text = "A single Membership record names Charles as the member, the Research Department as the organization, and Chief Research Officer as the role."
    case("B-ORG", "B", "org", "ORG", org, org_fixed, "x", "Charles", org_text,
         ["member", "Research Department", "Chief Research Officer", "same membership", "Membership type"])
    case("B-ORG-role", "B", "org", "ORG", org,
         "VALUES (?unit ?x) { (ex:researchDep ex:charles) }", "role", "Chief Research Officer", org_text,
         ["role", "Research Department", "Charles", "same membership", "Membership type"], parent="B-ORG")
    chain = ["?prize d:hasPart ?award", "?award n:laureate ?person"]
    star = ["?prize n:year ?year", "?prize n:category ?category", "?prize d:hasPart ?award"]
    fixed_prize = f"VALUES ?prize {{ {PRIZE} }}"
    fixed_award = f"VALUES ?award {{ {AWARD} }}"
    case("B-N02", "B", "nobel-small", "N02", chain, fixed_prize, "person", "Eric Betzig",
         f"{PRIZE_LEX.capitalize()} includes an individual award record whose laureate is Eric Betzig.",
         ["2014", "Chemistry", "hasPart", "laureate", "same award"], fixed_award)
    case("B-N03", "B", "nobel-small", "N03", star, fixed_prize, "year", "2014",
         f"The Nobel Prize in Chemistry whose parts include {AWARD_LEX} has award year 2014.",
         ["Chemistry", "award year", "hasPart", "same prize"], fixed_award)
    case("B-N04", "B", "nobel-small", "N04", chain + star[:2] + ["?prize n:laureate ?person",
         "?prize a n:NobelPrize", "?award a n:LaureateAward", "?person a n:Laureate"],
         fixed_prize, "person", "Eric Betzig",
         "One Nobel Prize, in the Chemistry category and awarded in 2014, lists the laureate Eric Betzig directly. That same prize also includes an individual Laureate Award record, which names the same laureate, Eric Betzig.",
         ["2014", "Chemistry", "direct laureate", "hasPart", "award laureate", "same laureate", "same prize", "NobelPrize type", "LaureateAward type", "Laureate type"], fixed_award)
    yc = ["?award a n:LaureateAward", "?award n:year ?year", "?award n:category ?category",
          "?award n:laureate ?person"]
    fixed_yc = "VALUES (?year ?category) { (2014 c:Chemistry) }"
    case("B-N-YC", "B", "nobel-small", "year-category", yc, fixed_yc, "person", "Eric Betzig",
         "One individual Laureate Award record names Eric Betzig as the laureate, gives 2014 as its year and Chemistry as its category.",
         ["laureate", "2014", "Chemistry", "same award", "LaureateAward type"], fixed_award)
    case("C-ORG-branche", "C", "org", "ORG-branche", [org[0], org[1], org[3]],
         "VALUES ?unit { ex:researchDep }", "x", "Charles",
         "A single Membership record names Charles as the member and the Research Department as the organization.",
         ["member", "Research Department", "same membership", "Membership type"],
         "VALUES ?x { ex:charles }", "B-ORG")
    case("C-ORG-jointure", "C", "org-negatif", "ORG-jointure",
         org[:2] + [org[3], "?m2 o:member ?x", "?m2 o:role ?role", "?m2 a o:Membership"],
         org_fixed + " FILTER (?m != ?m2)", "x", "Charles",
         "One Membership record names Charles as a member of the Research Department. A separate Membership record names the same member Charles as Chief Research Officer.",
         ["Research Department", "Chief Research Officer", "two distinct records", "same member", "Membership type"],
         parent="B-ORG")
    for id_, patterns, fixed, context, required in (
        ("categorie", [yc[0], yc[1], yc[3]], "VALUES ?year { 2014 }",
         "One individual Laureate Award record names Eric Betzig as its laureate and gives 2014 as its year.", "2014"),
        ("annee", [yc[0], yc[2], yc[3]], "VALUES ?category { c:Chemistry }",
         "One individual Laureate Award record names Eric Betzig as its laureate and gives Chemistry as its category.", "Chemistry"),
    ):
        case(f"C-N-{id_}", "C", "nobel-small", f"year-category-sans-{id_}", patterns, fixed, "person",
             "Eric Betzig", context, ["laureate", required, "same award", "LaureateAward type"],
             fixed_award, "B-N-YC")
    # Le prénom RDF sert de libellé d’affichage contrôlé pour les deux URI.
    for laureate, surname in ((1037, "Hopfield"), (247, "Cornforth")):
        case(f"C-N-alias-{laureate}", "C", "nobel-small", "alias-prenom",
             ["?person f:givenName ?label", "?person f:familyName ?surname"],
             f"VALUES ?person {{ l:{laureate} }}", "surname",
             surname, f"John has the surname {surname}.", ["URI de John", "surname"], parent="C-N-alias-1037" if laureate == 247 else None)
    return cases

if __name__ == "__main__":
    import sys
    save(BASE / "entrees/cas.json", prepare(Path(sys.argv[1])))
