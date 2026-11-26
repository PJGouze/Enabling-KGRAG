"""Catalogue, contrôle SPARQL local et comparaison avec les références gelées."""
import json
import sys
import signal
from collections import Counter
from math import prod

import rdflib
from rdflib import BNode, Graph, Literal, Namespace, URIRef, Variable
from rdflib.namespace import RDF, SH
from rdflib.compare import isomorphic

from adapter import ROOT_VAR, matches, pattern, shapes
from extraire import INPUTS, PROJECT, ROOT, check, save

ENGINE = PROJECT / "essai-05-q2forge"
sys.path.insert(0, str(ENGINE))
from reconstruction import reconstruire, terme

rdflib.NORMALIZE_LITERALS = False
BUDGET = 2500
ORG = Namespace("http://www.w3.org/ns/org#")
N = Namespace("http://data.nobelprize.org/terms/")
RES = Namespace("http://data.nobelprize.org/resource/")
REFS = PROJECT / "essai-08-macos-nobel/reconstruction-nobel"


def load(path, fmt):
    return Graph().parse(path, format=fmt)


def serial(triples):
    return [[terme(term) for term in triple] for triple in triples]


def values(graph, node, edge):
    if edge.inverse:
        return set(graph.subjects(edge.path, node))
    return set(graph.objects(node, edge.path))


def estimate(graph, target, edges):
    bound = 0
    for node in set(graph.subjects(RDF.type, target)):
        sizes = [len(endpoints) if edge.constant is None else int(edge.constant in endpoints)
                 for edge in edges for endpoints in [values(graph, node, edge)]]
        bound += prod(sizes)
        if bound > BUDGET:
            break
    return bound


def query(triples, guards=None, limit=None):
    body = ["  " + " ".join(t.n3() for t in row) + " ." for row in triples]
    filters = []
    for term, edge in (guards or {}).items():
        if edge.datatype:
            filters.append(f"isLiteral({term.n3()}) && DATATYPE({term.n3()}) = {edge.datatype.n3()}")
        kinds = {"IRI": ("isIRI",), "Literal": ("isLiteral",), "BlankNode": ("isBlank",),
                 "BlankNodeOrIRI": ("isBlank", "isIRI"), "BlankNodeOrLiteral": ("isBlank", "isLiteral"),
                 "IRIOrLiteral": ("isIRI", "isLiteral")}
        if edge.kind:
            filters.append(" || ".join(f"{f}({term.n3()})" for f in kinds[str(edge.kind).split("#")[-1]]))
    body.extend(f"  FILTER ({test})" for test in filters)
    return "SELECT * WHERE {\n" + "\n".join(body) + "\n}\n" + (f"LIMIT {limit}\n" if limit else "")


def witness_only(graph, target, edges, triples, guards, reason):
    roots = sorted({node for node in graph.subjects(RDF.type, target) if isinstance(node, URIRef)})
    center = next((node for node in roots if all(any(
        (edge.constant is None or edge.constant == term) and edge.accepts(term)
        and (not edge.target_class or (term, RDF.type, edge.target_class) in graph)
        for term in values(graph, node, edge)) for edge in edges)), None)
    proofs = []
    executed = None
    if center is not None:
        focused = instantiate(triples, {ROOT_VAR: center})
        executed = query(focused, guards, limit=1)
        rows = list(graph.query(executed))
        proofs = [instantiate(focused, {Variable(k): v for k, v in row.asdict().items()}) for row in rows]
        assert proofs and all(t in graph for proof in proofs for t in proof)
    return {"statut": reason + ", témoin seulement", "liaisons": None,
            "liaisons_distinctes": None, "sous_graphes_distincts": None, "support_centres": None,
            "temoin_existe": True if proofs else None, "requete_temoin_executee": executed,
            "appartenance_triplets": True if proofs else None, "exemples": [serial(p) for p in proofs]}


def timeout(*_):
    raise TimeoutError("Budget de validation dépassé")


def bounded_validate(graph, target, edges):
    handler = signal.signal(signal.SIGALRM, timeout)
    signal.setitimer(signal.ITIMER_REAL, 1)
    try:
        return validate(graph, target, edges)
    except TimeoutError:
        triples, guards = pattern(target, edges)
        try:
            signal.setitimer(signal.ITIMER_REAL, 1)
            return query(triples, guards), witness_only(graph, target, edges, triples, guards, "délai dépassé")
        except TimeoutError:
            return query(triples, guards), {"statut": "délai dépassé, non évalué", "liaisons": None,
                                            "liaisons_distinctes": None, "sous_graphes_distincts": None,
                                            "support_centres": None, "temoin_existe": None, "exemples": []}
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, handler)


def validate(graph, target, edges):
    triples, guards = pattern(target, edges)
    guarded = query(triples, guards)
    bound = estimate(graph, target, edges)
    if bound > BUDGET:
        return guarded, witness_only(graph, target, edges, triples, guards, "budget dépassé")
    native = list(graph.query(guarded))
    result = reconstruire(graph, query(triples))
    selected = [(row, proof) for row, proof in result["solutions"]
                if all(edge.accepts(row[term] if isinstance(term, Variable) else term)
                       for term, edge in guards.items())]
    bag = Counter(frozenset(row.items()) for row, _ in selected)
    assert bag == Counter(frozenset((Variable(k), v) for k, v in row.asdict().items()) for row in native)
    distinct_proofs = {frozenset(proof) for _, proof in selected}
    def signature(item):
        return tuple(sorted(tuple(term.n3() for term in triple) for triple in item[1]))
    examples = sorted(selected, key=signature)[:3]
    return guarded, {
        "statut": "validé" if selected else "aucune instanciation",
        "liaisons": len(selected), "liaisons_distinctes": len(bag),
        "sous_graphes_distincts": len(distinct_proofs),
        "support_centres": len({r[ROOT_VAR] for r, _ in selected}),
        "appartenance_triplets": all(t in graph for _, proof in selected for t in proof),
        "variables_partagees_preservees": True,
        "exemples": [serial(proof) for _, proof in examples],
    }


def shape_candidates(edges):
    for item in edges:
        yield "branche", [item]
    counts = Counter((edge.path, edge.inverse) for edge, _ in edges if edge.path != RDF.type)
    star = [item for item in edges if item[0].path == RDF.type or counts[item[0].path, item[0].inverse] == 1]
    if sum(edge.path != RDF.type for edge, _ in star) >= 2:
        yield "etoile", star


def make_catalogue(folder, graph, cache):
    shacl = load(folder / "formes.ttl", "turtle")
    native = list(shapes(shacl))
    catalogue, rejected = [], []
    query_dir = ROOT / "requetes" / folder.name
    proof_dir = ROOT / "preuves" / folder.name
    query_dir.mkdir(exist_ok=True)
    proof_dir.mkdir(exist_ok=True)
    for shape, target, properties, errors in native:
        rejected.extend({"forme": str(shape), **error} for error in errors)
        for index, (kind, selected) in enumerate(shape_candidates(properties), 1):
            edges = [edge for edge, _ in selected]
            candidate = f"{str(shape).rsplit('/', 1)[-1]}-{index:02d}"
            triples, _ = pattern(target, edges)
            key = (target, tuple(edges))
            if key not in cache:
                cache[key] = bounded_validate(graph, target, edges)
            sparql, validation = cache[key]
            (query_dir / f"{candidate}.rq").write_text(sparql)
            save(proof_dir / f"{candidate}.json", validation["exemples"])
            catalogue.append({
                "id": f"{folder.name}/{candidate}", "forme": str(shape), "type_cible": str(target),
                "genre": kind, "motifs": serial(triples), "nombre_relations": sum(t[1] != RDF.type for t in triples),
                "types": sorted({str(o) for _, p, o in triples if p == RDF.type}),
                "statistiques_natives": [{"predicat": str(edge.path), "inverse": edge.inverse,
                                         "datatype": str(edge.datatype) if edge.datatype else None,
                                         "type_objet": str(edge.target_class) if edge.target_class else None,
                                         "node_kind": str(edge.kind) if edge.kind else None,
                                         "constante": terme(edge.constant), "annotations": stats}
                                        for edge, stats in selected],
                "references": [], **validation,
            })
    props = [prop for shape in shacl.subjects(RDF.type, SH.NodeShape) for prop in shacl.objects(shape, SH.property)]
    paths = {str(edge.path) for _, _, edges, _ in native for edge, _ in edges}
    summary = {
        "formes": len(set(shacl.subjects(RDF.type, SH.NodeShape))), "contraintes": len(props),
        "classes": sorted({str(c) for _, c, _, _ in native if c is not None}), "proprietes": len(paths),
        "predicats": sorted(paths), "non_convertibles": rejected,
        "relations_entre_formes": sorted({(str(shape), str(edge.path), str(edge.target_class), edge.inverse)
                                          for shape, _, edges, _ in native for edge, _ in edges if edge.target_class}),
        "datatypes": sorted({str(e.datatype) for _, _, edges, _ in native for e, _ in edges if e.datatype}),
        "directions_inverses": sum(e.inverse for _, _, edges, _ in native for e, _ in edges),
        "candidats": len(catalogue), "statuts": dict(Counter(c["statut"] for c in catalogue)),
    }
    return native, catalogue, summary


def decode(data):
    kind = data["type"]
    if kind == "literal":
        return Literal(data["value"], lang=data.get("xml:lang"),
                       datatype=data.get("datatype"), normalize=False)
    return {"uri": URIRef, "bnode": BNode, "variable": Variable}[kind](data["value"])


def instantiate(triples, binding):
    return [tuple(binding.get(term, term) for term in row) for row in triples]


def reference_cases(name, graph):
    if name.startswith("org"):
        archived = ENGINE / "requetes/reference.rq"
        pilot = json.loads((PROJECT / "essai-04-template-kgqa/charles.dataset.json").read_text())
        center, person, role, unit = map(Variable, ("affectation", "personne", "role", "departement"))
        motif = [(center, RDF.type, ORG.Membership), (center, ORG.member, person),
                 (center, ORG.role, role), (center, ORG.organization, unit)]
        params_file = PROJECT / "essai-04-template-kgqa/charles.json"
        known = json.loads(params_file.read_text())
        params = {role: URIRef(known["rôle"]["value"]), unit: URIRef(known["département"]["value"])}
        native = [{Variable(k): v for k, v in r.asdict().items()} | params for r in graph.query(archived.read_text())]
        if name == "org":
            assert len(native) == len(pilot["Answers"]) == 1
            reconstructed, independent = Graph(), Graph()
            for t in instantiate(motif, native[0]):
                reconstructed.add(t)
            answer = pilot["Answers"][0]
            for t in [answer["type"], *answer["role"], *answer["departement"]]:
                independent.add(tuple(map(decode, t)))
            assert isomorphic(reconstructed, independent)
        return {"ORG": (motif, native, params, {center: ORG.Membership})}
    cases = {}
    for label, reference in {"N01": "directe", "N02": "chaine", "N03": "etoile",
                             "N04": "conjonction", "parametre": "contraintes"}.items():
        doc = json.loads((REFS / "references" / f"{reference}.json").read_text())
        motif = [tuple(map(decode, t)) for t in doc["motif"]]
        rows = [{Variable(k): decode(v) for k, v in x["liaisons"].items()} for x in doc["cas"]]
        params = {Variable(k): decode(v) for k, v in doc["parametres"].items()}
        roots = {Variable("prix"): N.NobelPrize, Variable("attribution"): N.LaureateAward,
                 Variable("laureat"): N.Laureate}
        cases[label] = (motif, rows, params, roots)
    return cases


def compare_references(name, graph, native, catalogue):
    reports = {}
    for label, (motif, rows, params, roots) in reference_cases(name, graph).items():
        evidence = []
        for s, p, o in (t for t in motif if t[1] != RDF.type):
            options = set()
            for focus, end, inverse in ((s, o, False), (o, s, True)):
                for shape, target, edges, _ in native:
                    if target != roots.get(focus):
                        continue
                    for edge, _ in edges:
                        if edge.path != p or edge.inverse != inverse:
                            continue
                        if edge.constant is not None and params.get(end, end) != edge.constant:
                            continue
                        if any(not edge.accepts(row.get(end, end)) or (edge.target_class and (
                            row.get(end, end), RDF.type, edge.target_class) not in graph) for row in rows):
                            continue
                        options.add((str(shape), str(focus)))
            evidence.append({"triplet": serial([(s, p, o)])[0], "formes_et_centres": sorted(options)})
        type_controls = []
        for _, _, o in (t for t in motif if t[1] == RDF.type):
            targeting = [str(s) for s, target, _, _ in native if target == o]
            explicit = [str(s) for s, target, edges, _ in native if target == o and any(
                e.path == RDF.type and not e.inverse and e.constant == o for e, _ in edges)]
            type_controls.append({"type": str(o), "ciblage": targeting, "contrainte_explicite": explicit})
        matched, exact = [], []
        for c in catalogue:
            triples = [tuple(map(decode, t)) for t in c["motifs"]]
            if matches(motif, triples):
                matched.append(c["id"])
                c["references"].append(label)
                if len(motif) == len(triples):
                    exact.append(c["id"])
        types_present = all(t["ciblage"] or t["contrainte_explicite"] for t in type_controls)
        covering = [set(item["formes_et_centres"]) for item in evidence]
        if not rows:
            verdict = "non évaluable sur une instance de référence"
        elif exact and not params and any(not any(s["datatype"] or s["node_kind"] for s in c["statistiques_natives"])
                                                     for c in catalogue if c["id"] in exact):
            verdict = "motif exactement découvert"
        elif types_present and (matched or set.intersection(*covering)):
            verdict = "contenu dans une forme plus large ou à spécialiser"
        elif types_present and all(covering):
            verdict = "reconstructible en combinant plusieurs formes"
        else:
            verdict = "motif non retrouvé"
        assert all(t in graph for row in rows for t in instantiate(motif, row))
        reports[label] = {"verdict": verdict, "inclusions_bgp": matched, "egalites_bgp_avant_parametrage": exact,
                          "branches": evidence, "types": type_controls,
                          "parametres_externes": {str(k): terme(v) for k, v in params.items()},
                          "preuves_reference_verifiees": len(rows)}
    return reports


def controls(graphs):
    org, nobel = graphs["org-negatif"], graphs["nobel"]
    cases = {"org-jointure-negative": (org, ENGINE / "requetes/reference.rq"),
             "nobel-curie-jointure-negative": (nobel, REFS / "requetes/negatif-curie.rq")}
    reports = {}
    for name, (graph, path) in cases.items():
        source = path.read_text()
        (ROOT / "requetes" / f"{name}.rq").write_text(source)
        assert not list(graph.query(source)) and not reconstruire(graph, source)["solutions"]
        reports[name] = {"liaisons": 0, "preuves": 0}
    for name in ("role-seul", "departement-seul"):
        source = (ENGINE / "requetes" / f"{name}.rq").read_text()
        (ROOT / "requetes" / f"org-{name}.rq").write_text(source)
        reports["org-jointure-negative"][name] = len(list(org.query(source)))
    ungrounded = f"SELECT * WHERE {{ ?a a <{ORG.Membership}> ; <{ORG.member}> ?m ; <{ORG.role}> ?r ; <{ORG.organization}> ?d }}"
    reports["org-jointure-negative"]["structure_tous_parametres"] = len(list(org.query(ungrounded)))
    curie = RES["laureate/6"]
    chemistry = RES["category/Chemistry"]
    assignments = [{"attribution": str(a), "annees": sorted(t.n3() for t in nobel.objects(a, N.year)),
                    "categories": sorted(map(str, nobel.objects(a, N.category)))}
                   for a in sorted(nobel.subjects(N.laureate, curie)) if (a, RDF.type, N.LaureateAward) in nobel]
    reports["nobel-curie-jointure-negative"]["attributions_de_curie"] = assignments
    assert any(r["annees"] == [Literal(1903).n3()] for r in assignments)
    assert any(str(chemistry) in r["categories"] for r in assignments)
    source = f"""SELECT ?type ?categorie (COUNT(DISTINCT ?ressource) AS ?effectif) WHERE {{
        VALUES ?type {{ <{N.NobelPrize}> <{N.LaureateAward}> }}
        ?ressource a ?type ; <{N.category}> ?categorie .
    }} GROUP BY ?type ?categorie ORDER BY ?type ?categorie
    """
    (ROOT / "requetes/categories.rq").write_text(source)
    reports["categories"] = {name: [{"type": str(t), "categorie": str(c), "effectif": int(n)}
                                    for t, c, n in graphs[name].query(source)]
                              for name in ("nobel", "nobel-small")}
    for rows in reports["categories"].values():
        pairs = {(r["type"], r["categorie"]) for r in rows}
        assert (str(N.NobelPrize), str(N.Chemistry)) in pairs
        assert (str(N.LaureateAward), str(chemistry)) in pairs
    return reports


def replay_compositions(graphs):
    """Vérifie les compositions signalées a posteriori à l’aide des requêtes 08-C."""
    output = {}
    reference_dir = ROOT / "preuves" / "compositions"
    reference_dir.mkdir(exist_ok=True)
    for label, reference in (("N02", "chaine"), ("N04", "conjonction")):
        source = (REFS / "requetes" / f"{reference}.rq").read_text()
        (ROOT / "requetes" / f"composition-{label}.rq").write_text(source)
        output[label] = {}
        for name in ("nobel-small", "nobel"):
            graph = graphs[name]
            bindings = list(graph.query(source))
            proof = reconstruire(graph, source)["solutions"]
            motif, rows, _, _ = reference_cases(name, graph)[label]
            expected = Counter(frozenset(instantiate(motif, row)) for row in rows)
            assert len(bindings) == len(proof) == len(rows) == 3
            assert Counter(frozenset(triples) for _, triples in proof) == expected
            output[label][name] = {"liaisons": len(bindings), "preuves": len(proof),
                                   "egalite_reference": True}
            save(reference_dir / f"{name}-{label}.json", [serial(triples) for _, triples in proof])
    return output


def dot_native(name, native):
    def esc(value):
        return json.dumps(str(value), ensure_ascii=False)
    lines = set()
    for _, target, edges, _ in native:
        if target is None:
            continue
        lines.add(f"  {esc(target)} [shape=box];")
        for edge, _ in edges:
            if edge.target_class:
                s, o = (edge.target_class, target) if edge.inverse else (target, edge.target_class)
                lines.add(f"  {esc(s)} -> {esc(o)} [label={esc(edge.path)}];")
    (ROOT / "visualisations" / f"{name}.dot").write_text(
        "\n".join(["digraph formes {", "  rankdir=LR;", *sorted(lines), "}"]) + "\n")


def main():
    graphs = {}
    for name in INPUTS:
        path, fmt, count = check(name)
        graphs[name] = load(path, fmt)
        assert len(graphs[name]) == count
    experiments, candidates = {}, []
    caches = {name: {} for name in graphs}
    for folder in sorted((ROOT / "formes").iterdir()):
        if not folder.is_dir():
            continue
        measures = json.loads((folder / "mesures.json").read_text())
        key = measures["graphe"]
        native, catalogue, summary = make_catalogue(folder, graphs[key], caches[key])
        coverage = compare_references(key, graphs[key], native, catalogue)
        for label, item in coverage.items():
            implicated = {s for branch in item["branches"] for s, _ in branch["formes_et_centres"]}
            for candidate in catalogue:
                if candidate["forme"] in implicated and label not in candidate["references"]:
                    candidate.setdefault("references_forme_associee", []).append(label)
        if folder.name in {"org-0.25", "nobel-small-0.25", "nobel-0.25"}:
            dot_native(key, native)
        experiments[folder.name] = {**measures, **summary, "references": coverage}
        candidates.extend(catalogue)
        print(folder.name, summary["statuts"], flush=True)
    save(ROOT / "resultats.json", {
        "executions": experiments, "budget_majorant_liaisons": BUDGET,
        "delai_par_etape_secondes": 1,
        "controles": controls(graphs), "compositions_rejouees": replay_compositions(graphs),
        "catalogue": {
            "entrees": len(candidates), "statuts": dict(Counter(x["statut"] for x in candidates)),
            "hors_budget_avec_temoin": sum(x.get("temoin_existe") is True for x in candidates),
            "hors_budget_sans_temoin_etabli": sum(x["liaisons"] is None and x.get("temoin_existe") is None
                                                for x in candidates),
        },
        "ontologie_separee": {"statut": "non évalué", "motif": "Aucun paramètre dédié dans l’API Shaper"},
    })
    save(ROOT / "catalogue.json", candidates)
    lines = ["# Catalogue des motifs candidats", "",
             "Le support compte les centres distincts. Les cellules — signalent un comptage hors budget.", "",
             "| Identifiant | Forme | Genre | Relations | Support | Liaisons | Statut | Références |",
             "|---|---|---|---:|---:|---:|---|---|"]
    for c in candidates:
        ref = ", ".join(c["references"])
        context = ", ".join(c.get("references_forme_associee", []))
        ref += f" (forme liée à {context})" if context else ""
        support = c["support_centres"] if c["support_centres"] is not None else "—"
        bindings = c["liaisons"] if c["liaisons"] is not None else "—"
        lines.append(f"| [{c['id']}](requetes/{c['id']}.rq) | {c['forme'].rsplit('/', 1)[-1]} | {c['genre']} | {c['nombre_relations']} | {support} | {bindings} | {c['statut']} | {ref} |")
    (ROOT / "catalogue.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
