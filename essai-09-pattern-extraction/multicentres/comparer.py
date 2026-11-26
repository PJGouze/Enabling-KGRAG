"""Analyse postérieure à la découverte et comparaison des deux transports RDF."""
import resource
import signal
import sys
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

from rdflib import BNode, Literal, RDF, URIRef, Variable
from rdflib.util import from_n3

from canonicaliser import canonical, identifier
from composer import shapes
from fixtures import CASES, POSITIVE, graph_for, motif
from grami_io import term, term_record
from valider import Matcher, instantiate, query, witness_binding

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT.parent / "characteristic-sets"))
from extraire import PROJECT, load_inputs, save, read, digest

ENGINE = PROJECT / "essai-05-q2forge"
REF = PROJECT / "essai-08-macos-nobel/reconstruction-nobel"
sys.path.append(str(ENGINE))
from reconstruction import reconstruire, terme

TOTAL_VALIDATION_SECONDS = 14


def atom(data):
    if data["type"] == "literal":
        return Literal(data["value"], datatype=data.get("datatype"), lang=data.get("xml:lang"), normalize=False)
    return {"uri": URIRef, "bnode": BNode, "variable": Variable}[data["type"]](data["value"])


def serialized(triples):
    return [[terme(x) for x in t] for t in triples]


def decoded(pattern):
    return tuple(tuple(Variable(x[1:]) if x.startswith("?") else from_n3(x) for x in line) for line in pattern)


def archive(graph, name, ref, source, expected=None):
    rows = list(graph.query(source))
    recon = reconstruire(graph, source)
    proofs = [frozenset(p) for _, p in recon["solutions"]]
    if expected is not None:
        assert Counter(proofs) == Counter(expected), (name, ref)
    assert len(rows) == len(proofs) and all(t in graph for p in proofs for t in p)
    (ROOT / "requetes" / f"{ref}.rq").write_text(source)
    save(ROOT / "preuves" / f"{name}-{ref}.json", [serialized(sorted(p)) for p in proofs])
    return {"liaisons": len(rows), "preuves_distinctes": len(set(proofs)),
            "conforme_reference": True if expected is not None else None}


def historical(graph, name, discovered, prior):
    reports = {}
    if name.startswith("org"):
        source = (ENGINE / "requetes/reference.rq").read_text()
        verdict = archive(graph, name, "org-reference", source)
        expected = 0 if name == "org-negatif" else 1
        assert verdict["liaisons"] == expected
        a, p, r, d = map(Variable, ("a", "p", "r", "d"))
        org = "http://www.w3.org/ns/org#"
        base = canonical([(a, URIRef(org + k), n) for k, n in (("member", p), ("role", r), ("organization", d))])[0]
        reports["ORG"] = {"structure": identifier(base) if base in discovered else None,
                          "structure_09b": identifier(base) if base in prior else None, **verdict}
    else:
        for ref, expected in (("N01", "directe"), ("N02", "chaine"), ("N03", "etoile"),
                              ("N04", "conjonction"), ("annee-categorie", "contraintes")):
            doc = read(REF / "references" / f"{expected}.json")
            target = [tuple(map(atom, t)) for t in doc["motif"]]
            grounded = [frozenset(tuple(map(atom, t)) for t in row["preuve_attendue"]) for row in doc["cas"]]
            constraints = [(s, p, o) for s, p, o in target if p == RDF.type]
            relation = canonical([t for t in target if t[1] != RDF.type])[0]
            report = {"structure": identifier(relation) if relation in discovered else None,
                      "structure_09b": identifier(relation) if relation in prior else None,
                      **archive(graph, name, expected, (REF / "requetes" / f"{expected}.rq").read_text(), grounded)}
            if ref == "N04":
                year = URIRef("http://data.nobelprize.org/terms/year")
                cat = URIRef("http://data.nobelprize.org/terms/category")
                components = {
                    "triangle": canonical([t for t in relation if t[1] not in {year, cat}])[0],
                    "avec_annee": canonical([t for t in relation if t[1] != cat])[0],
                    "avec_categorie": canonical([t for t in relation if t[1] != year])[0],
                    "avec_annee_et_categorie": relation,
                }
                report["etapes"] = {key: identifier(part) if part in discovered else None for key, part in components.items()}
                report["meme_laureat"] = components["triangle"] in discovered
                _, expected_types = attach_types(target, constraints, discovered.get(relation), graph)
                report["types_reference_dans_premier_temoin"] = expected_types
                if relation in discovered:
                    report["assemblage_candidat_parametre"] = assemble_n04(graph, name, doc, target,
                                                                             constraints, grounded)
                report["triplets_par_preuve_parametree"] = sorted(map(len, grounded))
            reports[ref] = report
        if name == "nobel":
            negative = archive(graph, name, "negatif-curie", (REF / "requetes/negatif-curie.rq").read_text())
            assert negative["liaisons"] == 0
            reports["negatif-curie"] = negative
    return reports


def assemble_n04(graph, name, doc, target, constraints, grounded):
    """Enrichit le candidat structurel après application des paramètres historiques."""
    relational = [t for t in target if t[1] != RDF.type]
    params = {Variable(k): atom(v) for k, v in doc["parametres"].items()}
    family = reconstruire(graph, query(relational, params))["solutions"]
    profiles = {}
    for var in sorted({s for s, p, o in relational} | {o for s, p, o in relational}):
        if not isinstance(var, Variable):
            continue
        types = [set(graph.objects(binding[var], RDF.type)) for binding, _ in family]
        profiles[var] = set.intersection(*types) if types else set()
    supported = all(t in profiles.get(v, ()) for v, _, t in constraints)
    assert supported and len(family) == len(grounded) == 3
    typed = archive(graph, name, "n04-assemble", query([*relational, *constraints], params), grounded)
    return {"liaisons_structurelles_apres_parametrage": len(family),
            "types_communs_ajoutes_au_profil": {str(v): sorted(map(str, types))
                                                 for v, types in profiles.items() if types},
            "types_reference_disponibles": supported, "selection_des_types_guidée_par_reference": True,
            "controle_exact": typed}


def attach_types(target, types, row, graph):
    if row is None:
        return {}, False
    relation = [t for t in target if t[1] != RDF.type]
    binding = witness_binding(relation, row["temoin"])
    if binding is None:
        return {}, False
    observed = {str(v): sorted(map(str, graph.objects(n, RDF.type))) for v, n in binding.items()}
    return observed, all(str(t) in observed.get(str(v), ()) for v, _, t in types)


def engine_check(graph, pattern, witness, expected_count=None):
    if expected_count is None and (witness is None or any(isinstance(v, BNode) for v in witness.values())):
        return "preuve témoin vérifiée par appartenance"
    def timeout(*_):
        raise TimeoutError

    previous = signal.signal(signal.SIGALRM, timeout)
    signal.setitimer(signal.ITIMER_REAL, 0.1)
    try:
        source = query(pattern, witness if expected_count is None else None)
        record = reconstruire(graph, source)
        expected = 1 if expected_count is None else expected_count
        assert len(record["solutions"]) == expected
        assert all(t in graph for _, proof in record["solutions"] for t in proof)
        return "rejeu historique témoin" if expected_count is None else "rejeu historique exhaustif"
    except TimeoutError:
        return "délai moteur historique"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def normalized_cs():
    """Déduplique les étoiles structurelles de 09-B en oubliant leur centre."""
    common = defaultdict(set)
    older = ROOT.parent / "characteristic-sets/catalogue.json"
    for c in read(older):
        if c["types_centre"] or c["base_structurelle"] is not None:
            continue
        center = Variable("center")
        edges = []
        for i, a in enumerate(c["arcs"]):
            neighbor = Variable(f"neighbor{i}")
            s, o = (neighbor, center) if a["direction"] == "in" else (center, neighbor)
            edges.append((s, URIRef(a["predicat"]), o))
        common[c["graphe"]].add(canonical(edges)[0])
    return common


def validate_graph(name, graph, prior, grami, runs):
    start = perf_counter()
    stage = read(ROOT / "controles" / f"decouverte-{name}.json")
    candidates = {}
    for data in stage["motifs"]:
        pattern = decoded(data["motif"])
        candidates[pattern] = {"origine": data["origine"], "famille": data["famille"],
                               "temoin": [tuple(map(term, t)) for t in data["temoin"]]}
    normalized = perf_counter() - start
    native = {}
    for run, motifs in grami.items():
        if not run.startswith(name + "-") or run.removeprefix(name + "-").split("-")[0] not in {"direct", "incidence"}:
            continue
        native[run] = {decoded(p) for p in motifs}
    comparison = {}
    for run, patterns in native.items():
        if runs[run]["statut"] != "sortie produite":
            comparison[run] = {"statut": runs[run]["statut"], "commun": None, "grami_distincts": None}
            continue
        comparison[run] = {
            "statut": runs[run]["statut"], "commun": len(candidates.keys() & patterns),
            "grami_seul": sorted(identifier(p) for p in patterns - candidates.keys()),
            "composition_seule": sorted(identifier(p) for p in candidates.keys() - patterns)
            if name in CASES else None,
            "grami_distincts": len(patterns),
        }
    matcher = Matcher(graph)
    start_validation = perf_counter()
    catalogue, queries = [], {}
    for motif in sorted(candidates.keys() | set().union(*native.values())):
        data = candidates.get(motif)
        pid = identifier(motif)
        origin = [data["origine"]] if data else []
        support_native = [{"rejeu": run, "seuil_mni": runs[run]["seuil_mni"]} for run, pats in native.items() if motif in pats]
        if perf_counter() - start_validation < TOTAL_VALIDATION_SECONDS:
            witness, report = matcher.count(motif)
        else:
            witness = None
            report = {"statut": "budget total dépassé", "liaisons_distinctes": None,
                      "preuves_distinctes": None, "images_par_variable": None, "mni_injectif_recalcule": None}
        if witness is None and data:
            witness = witness_binding(motif, data["temoin"])
        ground = instantiate(motif, witness) if witness else ()
        assert all(t in graph for t in ground), (name, pid)
        check = None
        if len(catalogue) < 12 and report["liaisons_distinctes"] is not None and report["liaisons_distinctes"] <= 80:
            check = engine_check(graph, motif, witness, report["liaisons_distinctes"])
        elif len(catalogue) < 24 and witness:
            check = engine_check(graph, motif, witness)
        profiles = {str(v): {"types_explicites": sorted(map(str, graph.objects(node, RDF.type))),
                             "nature": term_record(node)["kind"],
                             "datatype": term_record(node)["datatype"], "langue": term_record(node)["lang"]}
                    for v, node in (witness or {}).items()}
        queries[pid] = query(motif)
        catalogue.append({"id": pid, "graphe": name, "motif": serialized(motif), "taille_rdf": len(motif),
                          "famille": data["famille"] if data else shapes(motif),
                          "provenance_composition": origin, "provenance_grami": support_native,
                          "profils_du_temoin": profiles, "temoin": serialized(ground),
                          "preuve_moteur": check, "support": report, "nouveau_depuis_09b": motif not in prior})
    for run, comparisons in comparison.items():
        if runs[run]["statut"] != "sortie produite":
            continue
        threshold = runs[run]["seuil_mni"]
        qualified = {row["id"] for row in catalogue
                     if (row["support"]["mni_injectif_recalcule"] or 0) >= threshold}
        discovered_ids = {identifier(m) for m in candidates}
        grami_ids = {identifier(m) for m in native[run]}
        comparisons["composition_seule_mni_compatible_verifiee"] = sorted(
            (discovered_ids - grami_ids) & qualified)
        comparisons["grami_seul_mni_compatible_verifiee"] = sorted(
            (grami_ids - discovered_ids) & qualified)
        comparisons["grami_mni_injectif_violation_verifiee"] = sorted(
            row["id"] for row in catalogue if row["id"] in grami_ids
            and row["support"]["mni_injectif_recalcule"] is not None
            and row["support"]["mni_injectif_recalcule"] < threshold)
    save(ROOT / "requetes" / f"{name}-catalogue.json", queries, indent=None)
    summary = {"decouverte": stage["mesures"], "secondes_normalisation": normalized,
               "secondes_validation": perf_counter() - start_validation,
               "pic_rss_processus_octets": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
               "motifs_composition": len(candidates), "motifs_09b": len(prior),
               "motifs_union": len(candidates.keys() | prior), "motifs_nouveaux_depuis_09b": len(candidates.keys() - prior),
               "statuts": dict(Counter(c["support"]["statut"] for c in catalogue)),
               "temoins_verifies": sum(bool(c["temoin"]) for c in catalogue),
               "moteur_historique": dict(Counter(c["preuve_moteur"] for c in catalogue if c["preuve_moteur"])),
               "comparaisons_natives": comparison}
    if name in CASES:
        expected_pattern = canonical(motif_fixture(name))[0]
        _, positive = matcher.count(expected_pattern, seconds=1)
        summary["temoin_synthetique"] = {"decouvert": expected_pattern in candidates, **positive}
    else:
        summary["references"] = historical(graph, name, candidates, prior)
    return catalogue, summary


def motif_fixture(name):
    return motif(POSITIVE[name])


def main():
    grami = read(ROOT / "grami/motifs.json")
    runs = read(ROOT / "grami/executions.json")
    stars = normalized_cs()
    results, catalogue = {}, []
    for name, graph in [*((name, graph_for(name)) for name in CASES), *load_inputs()]:
        rows, result = validate_graph(name, graph, stars[name], grami, runs)
        results[name] = result
        catalogue.extend(rows)
        print(name, result["motifs_composition"], result["statuts"], flush=True)
    save(ROOT / "catalogue.json", catalogue, indent=None)
    save(ROOT / "resultats.json", {"graphes": results, "grami": runs})
    lines = ["# Catalogue des motifs multi-centres", "",
             "Le catalogue JSON fournit les motifs complets, témoins RDF et requêtes par identifiant.", "",
             "| Graphe | Identifiant | Arcs | Famille | Statut | Témoin |",
             "|---|---|---:|---|---|---|"]
    for c in catalogue:
        lines.append(f"| {c['graphe']} | {c['id']} | {c['taille_rdf']} | {c['famille']} | {c['support']['statut']} | {'oui' if c['temoin'] else 'non'} |")
    (ROOT / "catalogue.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
