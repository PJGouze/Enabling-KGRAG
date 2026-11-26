"""Rejeu local 08-C. Les motifs de référence sont transcrits indépendamment."""
import json
import resource
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import rdflib
from rdflib import Graph, Literal, Namespace, URIRef, Variable
from rdflib.namespace import DCTERMS, FOAF, RDF, XSD
from rdflib.util import from_n3

from evaluer import metrics, satisfies

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[1]
NOBEL = ROOT.parent / "nobel"
ENGINE = PROJECT / "essai-05-q2forge"
sys.path.insert(0, str(ENGINE))
from reconstruction import FragmentNonPrisEnCharge, encodage, reconstruire, terme

rdflib.NORMALIZE_LITERALS = False
N = Namespace("http://data.nobelprize.org/terms/")
RES = Namespace("http://data.nobelprize.org/resource/")
CHEMISTRY_AWARD = RES["category/Chemistry"]
prix, attribution, laureat, annee, categorie = map(Variable, ("prix", "attribution", "laureat", "annee", "categorie"))
DIRECT = [(prix, N.laureate, laureat)]
CHAIN = [(prix, DCTERMS.hasPart, attribution), (attribution, N.laureate, laureat)]
STAR = [(prix, N.year, annee), (prix, N.category, categorie), CHAIN[0]]
CONJUNCTION = [*STAR, *DIRECT, CHAIN[1], (prix, RDF.type, N.NobelPrize),
               (attribution, RDF.type, N.LaureateAward), (laureat, RDF.type, N.Laureate)]
CONSTRAINTS = [(attribution, RDF.type, N.LaureateAward), (attribution, N.year, annee),
               (attribution, N.category, categorie), CHAIN[1]]
PATTERNS = dict(directe=DIRECT, chaine=CHAIN, etoile=STAR, conjonction=CONJUNCTION,
                contraintes=CONSTRAINTS, **{"multiples-auxiliaire": CHAIN})
QUESTIONS = {
    "directe": "Who received the 2014 Nobel Prize in Chemistry?",
    "chaine": "Who received the 2014 Nobel Prize in Chemistry?",
    "etoile": "Which individual awards are part of the 2014 Nobel Prize in Chemistry?",
    "conjonction": "Who received the 2014 Nobel Prize in Chemistry?",
    "multiples-auxiliaire": "Who received the 2014 Nobel Prize in Chemistry?",
    "contraintes": "Who received the Nobel Prize in Chemistry in 2014?",
}
INPUTS = {
    "complet": ("sources/nobel.nt", "65318db066dcb0ce62094679f064102b3eff9149fcf98ba93614543a6685b5d5", 43881),
    "extrait": ("extraits/nobel-small.nt", "0a655318c7ef8a0f4441f4a9dd5bbf11392059cfa122d82eeb992a46837c0ea0", 3997),
}
CONFIG = json.loads((ROOT / "references/configuration.json").read_text())


def read(path):
    return json.loads(path.read_text())


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(triples):
    return [[terme(t) for t in triple] for triple in sorted(triples, key=lambda row: tuple(t.n3() for t in row))]


def bindings(row):
    return {str(k): v.n3() for k, v in row.items() if v is not None}


def bag(rows):
    return Counter(tuple(sorted(row.items())) for row in rows)


def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)


def query(name):
    return (ROOT / "requetes" / f"{name}.rq").read_text()


def sparql(graph, name):
    return [bindings(row.asdict()) for row in graph.query(query(name))]


def load(name):
    path, expected, count = INPUTS[name]
    if digest(NOBEL / path) != expected:
        raise ValueError(f"Empreinte inattendue : {path}")
    graph = Graph().parse(NOBEL / path, format="nt")
    if len(graph) != count:
        raise ValueError(f"Nombre de triplets inattendu : {path}")
    return graph


def instantiate(pattern, mapping):
    return {tuple(mapping.get(t, t) for t in row) for row in pattern}


def references(name, archive, graph):
    """Instancie la transcription manuelle avec les liaisons archivées 08-B."""
    known_prize = URIRef(archive["prix"])
    params = ({annee: Literal(2014), categorie: CHEMISTRY_AWARD} if name == "contraintes" else {prix: known_prize})
    origin = "conjonction" if name == "contraintes" else "chaine" if name == "multiples-auxiliaire" else name
    entries = []
    for row in archive["exemples"][origin]["source"]:
        mapping = {**{Variable(k): from_n3(v) for k, v in row.items()}, **params}
        proof = instantiate(PATTERNS[name], mapping)
        assert len(proof) == CONFIG[name]["triplets"] and all(t in graph for t in proof), (name, proof)
        entries.append((mapping, proof))
    return params, entries


def build_references(archive, graph):
    refs = {}
    for name, pattern in PATTERNS.items():
        params, cases = references(name, archive, graph)
        refs[name] = cases
        uses = Counter(t for row in pattern for t in row if isinstance(t, Variable))
        save(ROOT / "references" / f"{name}.json", {
            "question": QUESTIONS[name], "motif": encode(pattern),
            "parametres": {str(k): terme(v) for k, v in params.items()},
            "variables_cibles": CONFIG[name]["cible"],
            "variables_partagees": sorted(str(t) for t, count in uses.items() if count > 1),
            "contraintes_type": encode(t for t in pattern if t[1] == RDF.type),
            "cas": [{"liaisons": {str(k): terme(v) for k, v in mapping.items()},
                     "entites_reponse": [terme(mapping[Variable(k)]) for k in CONFIG[name]["cible"]],
                     "preuve_attendue": encode(proof),
                     "termes_types": sorted({t.n3() for triple in proof for t in triple
                                              if isinstance(t, Literal) and t.datatype})}
                    for mapping, proof in cases],
        })
    return refs


def evaluate_case(graph, name, archive_rows, refs):
    start = perf_counter()
    native = sparql(graph, name)
    duration_query = perf_counter() - start
    if archive_rows is not None:
        assert bag(native) == bag(archive_rows), name
    start = perf_counter()
    result = reconstruire(graph, query(name))
    elapsed = perf_counter() - start
    support = []
    for row, proof in result["solutions"]:
        visible = {k: row[k] for k in result["projection"]}
        expected, = (r for binding, r in refs if all(binding[k] == value for k, value in visible.items()))
        score = metrics(graph, proof, expected)
        assert score["egalite_stricte"] and score["appartenance_kg"] and score["satisfaction_motif"], name
        support.append(score)
    assert bag(native) == bag([bindings({k: row[k] for k in result["projection"]}) for row, _ in result["solutions"]])
    assert len(native) == len(refs) == 3, name
    return result, {"liaisons_originales": native, "concordance_08b": True if archive_rows is not None else None,
                    "metriques": support, "secondes_sparql": duration_query,
                    "secondes_reconstruction": elapsed, "pic_rss_processus_octets": rss(),
                    "preuves_distinctes": len({frozenset(p) for _, p in result["solutions"]}),
                    "triplets_par_preuve": [len(p) for _, p in result["solutions"]]}


def alternatives(graph, results, archived, refs):
    unsupported = {}
    for name in ("preuves_alternatives", "reponses_multiples"):
        assert bag(sparql(graph, name)) == bag(archived[name])
        try:
            reconstruire(graph, query(name))
        except FragmentNonPrisEnCharge as error:
            unsupported[name] = str(error)
        else:
            raise AssertionError(f"Rejet attendu : {name}")
    groups = {}
    observed = []
    for family, voie in (("directe", "directe"), ("chaine", "attribution")):
        for row, proof in results[family]["solutions"]:
            person = row[laureat]
            observed.append(bindings({"laureat": person, "voie": Literal(voie), "attribution": row.get(attribution)}))
            candidate_refs = [(kind, p) for kind in ("directe", "chaine") for b, p in refs[kind]
                              if b[laureat] == person]
            groups.setdefault(str(person), {})[voie] = {
                "preuve": encode(proof),
                "comparaisons_individuelles": {kind: metrics(graph, proof, p) for kind, p in candidate_refs},
            }
    assert bag(observed) == bag(archived["preuves_alternatives"])
    assert len(groups) == 3 and all(len(ways) == 2 for ways in groups.values())
    auxiliary = results["multiples-auxiliaire"]["solutions"]
    entities = sorted({row[laureat].n3() for row, _ in auxiliary})
    assert entities == sorted(row["laureat"] for row in archived["reponses_multiples"])
    return {"rejets_attendus": unsupported, "liaisons_union": observed, "preuves_par_entite": groups,
            "preuves_candidates": sum(map(len, groups.values())), "entites_distinct": entities,
            "preuves_auxiliaires_conservees": len(auxiliary),
            "structures_equivalentes_pour_question_canonique": "Pour ce prix, un lien direct et un lien via son attribution attestent chacun que le lauréat a reçu le prix. Cela ne démontre pas une équivalence générale des deux requêtes."}


def negative_controls(graph, refs):
    curie = RES["laureate/6"]
    physics = RES["laureateaward/Physics/1903/6"]
    chemistry = RES["laureateaward/Chemistry/1911/6"]
    known = {annee: Literal(1903), categorie: CHEMISTRY_AWARD, laureat: curie}
    fixed = instantiate(CONSTRAINTS, known)
    ideal = instantiate(fixed, {attribution: physics})
    assert (curie, FOAF.name, Literal("Marie Curie")) in graph
    split = (ideal - {(physics, N.category, CHEMISTRY_AWARD)}) | {(chemistry, N.category, CHEMISTRY_AWARD)}
    assert all(t in graph for t in split) and (chemistry, N.laureate, curie) in graph
    assert not sparql(graph, "negatif-curie")
    assert not satisfies(graph, fixed)
    broken = metrics(graph, split, ideal, fixed)
    invented = metrics(graph, ideal, ideal, fixed)
    assert broken["appartenance_kg"] and not broken["satisfaction_motif"]
    assert not invented["appartenance_kg"] and invented["satisfaction_motif"]
    assert ideal - set(graph.triples((physics, None, None))) == {(physics, N.category, CHEMISTRY_AWARD)}
    mapping, exact = refs["contraintes"][0]
    complete_motif = instantiate(CONSTRAINTS, {k: mapping[k] for k in (annee, categorie, laureat)})
    incomplete = []
    for triplet in sorted(exact, key=lambda t: tuple(x.n3() for x in t)):
        reduced = exact - {triplet}
        score = metrics(graph, reduced, exact, complete_motif)
        assert score["manquants"] == 1 and not score["satisfaction_motif"]
        incomplete.append({"supprime": encode([triplet])[0], "preuve": encode(reduced), **score})
    save(ROOT / "controles-negatifs/nobel.json", {
        "temoin": "Marie Curie, physique 1903 et chimie 1911",
        "reference_contrefactuelle": encode(ideal),
        "motif_1903_chimie": encode(fixed), "liaisons_kg": [],
        "rupture": {"preuve": encode(split), **broken},
        "jointure_artificielle": {"preuve": encode(ideal),
                                  "triplet_invente": encode([(physics, N.category, CHEMISTRY_AWARD)])[0], **invented},
        "incompletes_sur_attribution_2014": incomplete,
    })


def qwen_control():
    """Vérifie le rejeu déterministe de 08-A contre les Answers du pilote ORG."""
    from rdflib import BNode
    sys.path.insert(0, str(PROJECT / "essai-04-template-kgqa"))
    from answers import answer_graph

    def decode(t):
        if t["type"] == "literal":
            return Literal(t["value"], lang=t.get("xml:lang"), datatype=t.get("datatype"), normalize=False)
        return {"bnode": BNode, "uri": URIRef}[t["type"]](t["value"])

    org = Graph().parse(PROJECT / "essai-06-q2forge-ontology/configurations/org-label.ttl")
    pilot = read(PROJECT / "essai-04-template-kgqa/charles.dataset.json")["Answers"]
    ref = answer_graph(pilot)
    replay = read(ROOT / "controles-negatifs/qwen-rejeu-07.json")
    solution, = replay["reconstruction_stricte"]["solutions"]
    proof = [tuple(map(decode, triple)) for triple in solution["preuve"]]
    score = metrics(org, proof, ref)
    assert score["appartenance_kg"] and score["couverture_reference"] and score["satisfaction_motif"]
    assert (score["communs"], score["supplementaires"], score["egalite_stricte"]) == (4, 8, False)
    save(ROOT / "controles-negatifs/qwen-metriques.json", score)
    return score


def pilots(archive, refs):
    examples = []
    for names, identifier in ((("directe", "chaine"), "laureats-par-prix"),
                              (("etoile",), "attributions-par-prix"),
                              (("contraintes",), "laureats-par-annee-categorie")):
        grouped = {}
        for name in names:
            for row, proof in refs[name]:
                target, = CONFIG[name]["cible"]
                grouped.setdefault(str(row[Variable(target)]), []).append({"voie": name, "triplets": encode(proof)})
        constrained = names[0] == "contraintes"
        path, fingerprint, _ = INPUTS["extrait"]
        examples.append({
            "id": identifier, "q": QUESTIONS[names[0]],
            "E_q": [str(CHEMISTRY_AWARD) if constrained else archive["prix"]],
            "E_a": sorted(grouped), "G_a": grouped,
            "G_q": {"fichier": f"../nobel/{path}", "sha256": fingerprint, "format": "nt",
                    "chemin_relatif_a": "racine de reconstruction-nobel"},
            "parametres_litteraux": {"annee": terme(Literal(2014, datatype=XSD.integer))} if constrained else {},
        })
    save(ROOT / "dataset-pilote/quintuplets.json", examples)


def verify_archive():
    manifest = read(NOBEL / "manifest.json")
    paths = ["controles/resultats.json", *(f"controles/{s}.rq" for s in (
        "directe", "chaine", "etoile", "conjonction", "preuves_alternatives", "reponses_multiples"))]
    for relative in paths:
        assert digest(NOBEL / relative) == manifest["fichiers"][relative]["sha256"], relative
        if relative.endswith(".rq"):
            assert (NOBEL / relative).read_bytes() == (ROOT / "requetes" / Path(relative).name).read_bytes()
    return {name: digest(NOBEL / name) for name in paths}


def main():
    archived_hashes = verify_archive()
    archive = read(NOBEL / "controles/resultats.json")
    refs = None
    reports = {}
    all_proofs = {}
    for scope, key in (("complet", "source"), ("extrait", "extrait")):
        start = perf_counter()
        graph = load(scope)
        report = {"entree_sha256": INPUTS[scope][1], "triplets": len(graph),
                  "chargement_secondes": perf_counter() - start, "cas": {}}
        if refs is None:
            refs = build_references(archive, graph)
        archived = {name: runs[key] for name, runs in archive["exemples"].items()}
        raw_results = {}
        all_proofs[scope] = {}
        for name in CONFIG:
            raw, verdict = evaluate_case(graph, name, archived.get(name), refs[name])
            raw_results[name] = raw
            report["cas"][name] = verdict
            serialized = encodage(raw)
            all_proofs[scope][name] = Counter(
                (frozenset(row.items()), frozenset(proof)) for row, proof in raw["solutions"]
            )
            save(ROOT / "preuves" / scope / f"{name}.json", {
                **serialized, "variables_cibles": CONFIG[name]["cible"],
                "entites_reponse": sorted({tuple(str(row[Variable(k)]) for k in CONFIG[name]["cible"])
                                            for row, _ in raw["solutions"]}),
            })
        native_proposal = sparql(graph, "contraintes-proposition")
        proposal = reconstruire(graph, query("contraintes-proposition"))
        assert not native_proposal and not proposal["solutions"]
        report["contraintes_proposition"] = {"liaisons": native_proposal, **encodage(proposal)}
        report["alternatives_et_multiples"] = alternatives(graph, raw_results, archived, refs)
        save(ROOT / "preuves" / scope / "alternatives-et-multiples.json", report["alternatives_et_multiples"])
        reports[scope] = report
        if scope == "complet":
            negative_controls(graph, refs)
        del graph
    assert all_proofs["complet"] == all_proofs["extrait"]
    pilots(archive, refs)
    save(ROOT / "resultats.json", {"graphes": reports, "archives_08b_verifiees": archived_hashes,
                                   "preuves_identiques_complet_extrait": True, "qwen": qwen_control()})


if __name__ == "__main__":
    main()
