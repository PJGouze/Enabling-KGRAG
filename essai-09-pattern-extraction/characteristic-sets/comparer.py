"""Analyse des graphes figés et comparaison des projections communes."""
import json
import resource
import signal
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from time import perf_counter

from rdflib import BNode, Graph, Literal, Namespace, RDF, URIRef, Variable

from enumerer import (BUDGET, PER_SIGNATURE, PER_WIDTH, THRESHOLDS, Arc, enumerate_stars,
                      normalize, pattern_id, query, support)
from extraire import (NOBEL, PROJECT, ROOT, SHEXER, Index, digest, feature, load_inputs, read, save)

ENGINE = PROJECT / "essai-05-q2forge"
REF = PROJECT / "essai-08-macos-nobel/reconstruction-nobel"
sys.path.append(str(ENGINE))
from reconstruction import reconstruire

N = Namespace("http://data.nobelprize.org/terms/")
ORG = Namespace("http://www.w3.org/ns/org#")


def timeout(*_):
    raise TimeoutError


def sparql_count(graph, source):
    old = signal.signal(signal.SIGALRM, timeout)
    signal.setitimer(signal.ITIMER_REAL, 1)
    try:
        row, = graph.query(source)
        return tuple(map(int, row))
    except TimeoutError:
        return None
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def decode(value):
    if value["type"] == "literal":
        return Literal(value["value"], datatype=value.get("datatype"), lang=value.get("xml:lang"), normalize=False)
    return {"uri": URIRef, "variable": Variable, "bnode": BNode}[value["type"]](value["value"])


def canonical_triples(motif, guards=()):
    """Canonise les variables d’un motif et celles portant les gardes, sans changer les constantes."""
    from rdflib.compare import to_canonical_graph

    schema = Namespace("urn:cs:canonical:")
    graph = Graph()
    terms = {}

    def term(value):
        if isinstance(value, Variable):
            if value not in terms:
                terms[value] = BNode()
                graph.add((terms[value], schema.kind, schema.Variable))
            return terms[value]
        return value

    for s, p, o in set(motif):
        record = BNode()
        for role, value in [(schema.subject, s), (schema.predicate, p), (schema.object, o)]:
            graph.add((record, role, term(value)))
    for guarded, code in guards:
        graph.add((term(guarded), schema.guard, Literal(code)))
    return sha256("\n".join(sorted(" ".join(t.n3() for t in triple) for triple in
                                   to_canonical_graph(graph))).encode()).hexdigest()


def structural(motif):
    edges = [t for t in motif if t[1] != RDF.type]
    centers = set.intersection(*(set((s, o)) for s, _, o in edges)) if edges else set()
    return [tuple(sorted((("out" if s == c else "in"), p) for s, p, _ in edges))
            for c in sorted(centers) if isinstance(c, Variable)]


def get_references(name, index, catalog, shexer_summary):
    if name.startswith("org"):
        anchor, person, role, unit = map(Variable, ("a", "p", "r", "u"))
        reference = {"ORG": [(anchor, RDF.type, ORG.Membership), (anchor, ORG.member, person),
                             (anchor, ORG.role, role), (anchor, ORG.organization, unit)]}
    elif not name.startswith("nobel"):
        return {}
    else:
        reference = {key: [tuple(map(decode, t)) for t in read(REF / "references" / f"{file}.json")["motif"]]
                     for key, file in (("N01", "directe"), ("N02", "chaine"), ("N03", "etoile"),
                                       ("N04", "conjonction"), ("parametre", "contraintes"))}
    result = {}
    for key, motif in reference.items():
        signatures = structural(motif)
        candidates = [catalog[pattern_id([Arc(d, p) for d, p in sig])]
                      for sig in signatures if pattern_id([Arc(d, p) for d, p in sig]) in catalog]
        candidates = [c for c in candidates if any(p["methode"] == "Characteristic Sets" for p in c["provenances"])]
        if not signatures:
            verdict = "hors périmètre, composition multi-centres nécessaire"
        elif any(x["support"]["support_exact_signature"] for x in candidates):
            verdict = "signature relationnelle exacte découverte"
        elif candidates:
            verdict = "découverte par sous-ensemble d’une signature plus large"
        elif any(all(index.postings.get(e) for e in sig) and set.intersection(*(index.postings[e] for e in sig))
                 for sig in signatures):
            verdict = "inclus dans les signatures, candidat écarté par le budget"
        else:
            verdict = "motif non retrouvé"
        typed_ids = []
        explicit_types = defaultdict(set)
        for s, p, o in motif:
            if p == RDF.type:
                explicit_types[s].add(str(o))
        for c in candidates:
            for item in catalog.values():
                if item.get("base_structurelle") == c["id"] and item["types_centre"] and any(
                    values.issubset(item["types_centre"]) for values in explicit_types.values()
                ):
                    typed_ids.append(item["id"])
        result[key] = {
            "verdict": verdict, "candidats": [x["id"] for x in candidates],
            "supports": [x["support"]["centres"] for x in candidates],
            "candidats_types_compatibles": sorted(set(typed_ids)),
            "referentiel_shexer": shexer_summary.get(key, {}).get("verdict"),
            "parametrage": "séparé, fourni par les références",
        }
    return result


def shexer_patterns(entries):
    """Périmètre commun relationnel. Archive aussi la déduplication native gardée."""
    common, native, excluded = defaultdict(set), defaultdict(list), []
    for c in entries:
        motif = [tuple(map(decode, t)) for t in c["motifs"]]
        stats = c["statistiques_natives"]
        guards = []
        for i, a in enumerate(stats, 1):
            guard = {k: a[k] for k in ("datatype", "node_kind") if a[k]}
            if guard:
                v = decode(a["constante"]) if a["constante"] else Variable(f"v{i}")
                guards.append((v, json.dumps(guard, sort_keys=True)))
        native[canonical_triples(motif, guards)].append(c)
        arcs = [Arc("in" if a["inverse"] else "out", URIRef(a["predicat"]))
                for a in stats if a["predicat"] != str(RDF.type)]
        if not (1 <= len(arcs) <= 4) or len(arcs) != len(set(arcs)):
            excluded.append(c["id"])
            continue
        arcs, _ = normalize(arcs)
        common[arcs].add(c["id"])
    statuses = Counter()
    for rows in native.values():
        status = "instanciable" if any(r["statut"] == "validé" for r in rows) else (
            "hors budget" if any(r["liaisons"] is None for r in rows) else "sans instanciation"
        )
        statuses[status] += 1
    return common, {"motifs_uniques_gardes": len(native), "statuts_natifs_dedupliques": dict(statuses),
                    "tailles_natives_uniques": dict(Counter(rows[0]["nombre_relations"] for rows in native.values())),
                    "entrees_hors_perimetre": excluded,
                    "motifs_uniques_hors_perimetre": sum(all(x["id"] in set(excluded) for x in rows)
                                                         for rows in native.values()),
                    "entrees_avec_contraintes_effacees": sum(any(
                        a["datatype"] or a["node_kind"] or a["type_objet"] or
                        (a["constante"] and a["predicat"] != str(RDF.type)) for a in c["statistiques_natives"]
                    ) or bool(c["types"]) for c in entries)}


def baseline_controls(name, index, entries):
    """Centre par classe, supports marginaux et conjoints recalculés."""
    by_shape = defaultdict(set)
    for c in entries:
        threshold = c["id"].split("/")[0].removeprefix(name + "-")
        for a in c["statistiques_natives"]:
            if a["predicat"] != str(RDF.type):
                by_shape[threshold, c["type_cible"]].add(Arc("in" if a["inverse"] else "out", URIRef(a["predicat"])))
    results = []
    for (threshold, target), arcs in sorted(by_shape.items()):
        types = (URIRef(target),)
        arcs = sorted(arcs, key=Arc.key)
        counts = [{"arc": a.json(), "centres": support(index, (a,), types, budget=0)["centres"]} for a in arcs]
        joint = support(index, tuple(arcs), types, budget=0)
        results.append({"seuil": threshold, "type": target, "marginaux": counts,
                        "centres_conjoints": joint["centres"], "liaisons_conjointes": joint["liaisons"],
                        "ecart_min_marginal": min(row["centres"] for row in counts) - joint["centres"]})
    return results


def enrich(index, structures):
    """Projette quelques témoins déterministes en gardes conjointes, sans référence."""
    for arcs in sorted(structures, key=lambda a: (-len(a), [e.key() for e in a]))[:24]:
        centers = set.intersection(*(index.postings[a.direction, a.predicate] for a in arcs))
        center = min(centers)
        typed = []
        for a in arcs:
            value = min(index.edges[center][a.direction, a.predicate])
            kind, datatype, language, types = feature(value, index.types)
            typed.append(Arc(a.direction, a.predicate, kind=kind, datatype=datatype, language=language,
                             neighbor_types=tuple(map(URIRef, types))))
        yield arcs, tuple(typed), tuple(sorted(index.types[center]))


def negative_controls(graphs):
    reports = {}
    for name, path in (("org-negatif", ENGINE / "requetes/reference.rq"),
                       ("nobel", REF / "requetes/negatif-curie.rq")):
        source = path.read_text()
        (ROOT / "requetes" / f"negatif-{name}.rq").write_text(source)
        graph = graphs[name]
        native = len(list(graph.query(source)))
        proofs = reconstruire(graph, source)["solutions"]
        assert native == len(proofs) == 0
        specs = ((ORG.Membership, [ORG.member, ORG.role, ORG.organization]) if name == "org-negatif"
                 else (N.LaureateAward, [N.laureate, N.year, N.category]))
        target, ps = specs
        index = Index(graph)
        generic = support(index, tuple(Arc("out", p) for p in ps), (target,))
        reports[name] = {"liaisons_parametrees": native, "preuves_parametrees": len(proofs),
                         "support_signature_generique": generic["centres"]}
    query_path = SHEXER / "requetes/categories.rq"
    source = query_path.read_text()
    (ROOT / "requetes/categories.rq").write_text(source)
    reports["categories"] = {name: [{"classe": str(t), "categorie": str(c), "centres": int(n)}
                                    for t, c, n in graphs[name].query(source)]
                              for name in ("nobel", "nobel-small")}
    categories = {row["categorie"] for row in reports["categories"]["nobel"]}
    assert str(N.Chemistry) in categories
    assert "http://data.nobelprize.org/resource/category/Chemistry" in categories
    for name in ("nobel", "nobel-small"):
        index = Index(graphs[name])
        arc = Arc("out", N.motivation)
        plain = support(index, (arc,), (N.LaureateAward,))
        guarded = support(index, (Arc("out", N.motivation, kind="literal",
                                     datatype="http://www.w3.org/2001/XMLSchema#string"),), (N.LaureateAward,))
        reports.setdefault("motivation", {})[name] = {
            "sans_garde": plain, "avec_garde_xsd_string": guarded,
            "langues": dict(Counter(t.language or "" for center in index.postings["out", N.motivation]
                                   if N.LaureateAward in index.types[center]
                                   for t in index.edges[center]["out", N.motivation] if isinstance(t, Literal))),
        }
        assert plain["centres"] and guarded["centres"] == 0
    return reports


def process_graph(name, graph, prior, native):
    start = perf_counter()
    index = Index(graph)
    variants = {}
    for variant in ("classique", "orientee", "typee", "sans-types"):
        groups = index.report(variant)
        save(ROOT / "signatures" / f"{name}-{variant}.json", groups, indent=None)
        variants[variant] = {"population": groups["population"], "signatures": len(groups["signatures"])}
    extraction = perf_counter() - start
    start = perf_counter()
    exact = Counter()
    exact_out = Counter()
    groups = index.groups("sans-types")
    for (keys, _, _), centers in groups.items():
        exact[frozenset(keys)] += len(centers)
        outgoing = frozenset(e for e in keys if e[0] == "out")
        if outgoing:
            exact_out[outgoing] += len(centers)
    classic, trimmed_classic = enumerate_stars(index.groups("classique"))
    oriented, trimmed_oriented = enumerate_stars(groups)
    catalogue = {}

    def insert(arcs, types, method, origin, base=None):
        arcs, types = normalize(arcs, types)
        pid = pattern_id(arcs, types)
        if pid not in catalogue:
            catalogue[pid] = {"id": pid, "graphe": name, "taille": len(arcs),
                              "arcs": [a.json() for a in arcs], "types_centre": list(map(str, types)),
                              "variables": ["centre", *[f"v{i}" for i, a in enumerate(arcs, 1) if a.constant is None]],
                              "provenances": [], "base_structurelle": base, "_pattern": (arcs, types)}
        catalogue[pid]["provenances"].append({"methode": method, "origine": origin})

    for patterns, flavor in ((classic, "classique"), (oriented, "orientee")):
        for pattern in patterns:
            insert([Arc(d, p) for d, p in pattern], (), "Characteristic Sets", flavor)
    cs_set = {c["_pattern"][0] for c in catalogue.values()}
    normalize_shexer = perf_counter()
    common, normalized = shexer_patterns(prior)
    normalize_shexer = perf_counter() - normalize_shexer
    for arcs, ids in sorted(common.items(), key=lambda x: tuple(a.key() for a in x[0])):
        for source in sorted(ids):
            insert(arcs, (), "sheXer, projection relationnelle", source)
    chosen_for_types = set()
    counts = Counter()
    for keys in [*classic, *oriented]:
        arcs, _ = normalize([Arc(d, p) for d, p in keys])
        if counts[len(arcs)] >= 120 or arcs in chosen_for_types:
            continue
        counts[len(arcs)] += 1
        chosen_for_types.add(arcs)
        centers = set.intersection(*(index.postings[a.direction, a.predicate] for a in arcs))
        profiles = {tuple(sorted(index.types[c])) for c in centers if index.types[c]}
        for types in sorted(profiles):
            insert(arcs, types, "Characteristic Sets", "type explicite du centre", pattern_id(arcs))
    for base, arcs, types in enrich(index, cs_set):
        insert(arcs, types, "Characteristic Sets", "profil sémantique d’un témoin", pattern_id(base))
    normalization = perf_counter() - start
    start = perf_counter()
    support_seconds = Counter()
    for c in catalogue.values():
        begun = perf_counter()
        arcs, types = c["_pattern"]
        signature = frozenset((a.direction, a.predicate) for a in arcs)
        result = support(index, arcs, types, exact=exact)
        result["support_exact_sortant"] = exact_out[signature] if all(a.direction == "out" for a in arcs) else None
        c["support"] = result
        c["seuils"] = [n for n in THRESHOLDS if result["centres"] >= n]
        duration = perf_counter() - begun
        for method in {p["methode"] for p in c["provenances"]}:
            support_seconds[method] += duration
    reference = get_references(name, index, catalogue, native)
    checks = {}
    relevant = {pid for item in reference.values() for pid in item["candidats"] + item["candidats_types_compatibles"]}
    for c in sorted(catalogue.values(), key=lambda c: (c["taille"], c["id"])):
        arcs, types = c["_pattern"]
        result = c["support"]
        group = (c["taille"], bool(types), any(a.kind or a.datatype for a in arcs))
        if c["id"] not in relevant and group in checks:
            continue
        if result["liaisons"] > BUDGET:
            continue
        source = query(arcs, types, count=True)
        (ROOT / "requetes" / f"{name}-{c['id']}.rq").write_text(source)
        observed = sparql_count(graph, source)
        expected = (result["centres"], result["liaisons"])
        if observed is not None:
            assert observed == expected, (c["id"], observed, expected)
        c["verification_sparql"] = {"statut": "concordant" if observed is not None else "délai dépassé",
                                   "observations": observed}
        checks[group] = True
    marginal = baseline_controls(name, index, prior)
    archive = {arc: catalogue[pattern_id(arc)] for arc in set(common) | cs_set}
    def summary(family):
        records = [archive[arcs] for arcs in family]
        statuses = Counter(("hors budget pour les preuves" if r["support"]["preuves_distinctes"] is None else
                            "instanciable" if r["support"]["centres"] else "sans instanciation") for r in records)
        return {"uniques": len(records), "predicats": len({str(a.predicate) for group in family for a in group}),
                "familles": dict(Counter("relation" if len(a) == 1 else "etoile" for a in family)),
                "tailles": dict(Counter(len(a) for a in family)),
                "statuts": dict(statuses),
                "support_centres": dict(Counter(r["support"]["centres"] for r in records))}
    comparisons = {
        "cs": summary(cs_set), "shexer": summary(common), "intersection": summary(cs_set & common.keys()),
        "union": summary(cs_set | common.keys()), "cs_seuls": summary(cs_set - common.keys()),
        "shexer_seuls": summary(common.keys() - cs_set), "shexer_natif": normalized,
        "seuils_cs": {str(n): sum(archive[a]["support"]["centres"] >= n for a in cs_set) for n in THRESHOLDS},
    }
    for c in catalogue.values():
        c.pop("_pattern")
    elapsed = perf_counter() - start
    return list(catalogue.values()), {
        "triplets": len(graph), "variants": variants, "enumeration_classique": trimmed_classic,
        "enumeration_orientee": trimmed_oriented, "comparaison": comparisons, "references": reference,
        "cooccurrences_shexer": marginal, "validation_sparql": dict(Counter(
            c["verification_sparql"]["statut"] for c in catalogue.values() if "verification_sparql" in c)),
        "secondes": {"extraction_index_et_profils": extraction, "normalisation_et_enumeration": normalization,
                     "validation_et_comparaison": elapsed, "normalisation_shexer_reprise": normalize_shexer,
                     "validation_index_par_methode_avec_partie_commune": dict(support_seconds)},
        "pic_rss_processus_octets": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }


def main():
    shexer = read(SHEXER / "catalogue.json")
    past = read(SHEXER / "resultats.json")["executions"]
    graphs = dict(load_inputs())
    graphs["sans-types"] = Graph().parse(ROOT / "controles/sans-types.ttl")
    results, all_catalogue = {}, []
    for name, graph in graphs.items():
        entries = [c for c in shexer if past[c["id"].split("/")[0]]["graphe"] == name]
        native = past.get(name + "-0.25", {})
        candidates, report = process_graph(name, graph, entries, native.get("references", {}))
        report["chronos_shexer_natifs"] = [{k: v[k] for k in
                                            ("seuil", "inverse", "secondes_extraction_et_shex", "pic_rss_octets")}
                                           for v in past.values() if v["graphe"] == name]
        all_catalogue.extend(candidates)
        results[name] = report
        print(name, len(candidates), report["validation_sparql"], flush=True)
    controls = negative_controls(graphs)
    controls["rejeu_references_nobel"] = {}
    for name in ("nobel", "nobel-small"):
        graph = graphs[name]
        controls["rejeu_references_nobel"][name] = {}
        for reference in ("directe", "chaine", "etoile", "conjonction", "contraintes"):
            source = (REF / "requetes" / f"{reference}.rq").read_text()
            (ROOT / "requetes" / f"reference-{reference}.rq").write_text(source)
            proofs = reconstruire(graph, source)["solutions"]
            native = len(list(graph.query(source)))
            assert len(proofs) == native == 3
            controls["rejeu_references_nobel"][name][reference] = native
    index = Index(graphs["sans-types"])
    arcs = tuple(Arc("out", URIRef(f"urn:cs:{p}")) for p in "pqr")
    query_text = query(arcs, count=True)
    (ROOT / "requetes/cooccurrence-synthetique.rq").write_text(query_text)
    observed = sparql_count(index.graph, query_text)
    counts = [support(index, (a,))["centres"] for a in arcs]
    assert counts == [2, 2, 2] and observed == (0, 0)
    controls["cooccurrence_synthetique"] = {"marginaux": counts, "joint": observed}
    save(ROOT / "resultats.json", {"graphes": results, "controles": controls,
                                  "budgets": {"par_signature_taille": PER_SIGNATURE, "par_taille": PER_WIDTH,
                                              "liaisons_preuves": BUDGET, "secondes_sparql": 1}})
    save(ROOT / "catalogue.json", all_catalogue, indent=None)
    lines = ["# Catalogue normalisé", "", "La taille compte les arcs relationnels. Les détails RDF et témoins figurent dans le JSON.", "",
             "| Graphe | Pattern ID | Taille | Directions et prédicats | Types du centre | Centres | Validation | Provenances |",
             "|---|---|---:|---|---|---:|---|---|"]
    for c in all_catalogue:
        ps = ", ".join(a["direction"] + " " + a["predicat"] for a in c["arcs"])
        methods = ", ".join(sorted({row["methode"] for row in c["provenances"]}))
        lines.append(f"| {c['graphe']} | {c['id']} | {c['taille']} | {ps} | {', '.join(c['types_centre'])} | {c['support']['centres']} | {c.get('verification_sparql', c['support'])['statut']} | {methods} |")
    (ROOT / "catalogue.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
