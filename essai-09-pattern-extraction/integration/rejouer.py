"""Compare frozen experimental outputs against the installed public package."""
import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from rdflib import BNode, Literal, RDF, URIRef, Variable
from rdflib.util import from_n3

from enabling_kgrag import (Catalogue, ExtractionConfig, Pattern, export_dot, load_kg, recompute_support,
                            reconstruct_proofs, validate_witness, verify_sparql)
from enabling_kgrag.evidence.reconstruction import reconstruire
from enabling_kgrag.patterns.model import decode_term

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
MULTI = HERE.parent / "multicentres"
CS = HERE.parent / "characteristic-sets"
REF = PROJECT / "essai-08-macos-nobel/reconstruction-nobel"
ENGINE = PROJECT / "essai-05-q2forge"


def read(path):
    return json.loads(path.read_text())


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def historical_term(term):
    kind, value = term["type"], term["value"]
    if kind == "literal":
        return Literal(value, lang=term.get("xml:lang"), datatype=term.get("datatype"), normalize=False)
    return {"uri": URIRef, "variable": Variable, "bnode": BNode}[kind](value)


def key(triples):
    return Pattern(tuple(triples)).ids()["structural_pattern_id"]


def archived_stars():
    groups = {}
    for row in read(CS / "catalogue.json"):
        if row["types_centre"] or row["base_structurelle"] is not None:
            continue
        center = Variable("centre")
        triples = []
        for i, arc in enumerate(row["arcs"]):
            end = Variable(f"v{i}")
            source, target = (end, center) if arc["direction"] == "in" else (center, end)
            triples.append((source, URIRef(arc["predicat"]), target))
        groups.setdefault(row["graphe"], set()).add(key(triples))
    return groups


def archived_composition(name):
    return {key(tuple(tuple(Variable(t[1:]) if t.startswith("?") else from_n3(t) for t in triple)
                      for triple in row["motif"]))
            for row in read(MULTI / "controles" / f"decouverte-{name}.json")["motifs"]}


def check_evidence(kg, catalogue):
    for entry in catalogue.document["patterns"]:
        from enabling_kgrag.catalogue import pattern_from_view
        pattern = pattern_from_view(entry["graph"])
        for evidence in entry["evidence"]:
            binding = {Variable(v): decode_term(t) for v, t in evidence["binding"].items()}
            status = validate_witness(kg, pattern, binding)
            assert status["status"] == "verified"
            assert set(status["triples"]) == {tuple(map(decode_term, triple)) for triple in evidence["triples"]}
        node_ids = {n["id"] for n in entry["graph"]["nodes"]}
        assert all({e["source"], e["target"]} <= node_ids for e in entry["graph"]["edges"])
        assert all(set(r["node_ids"]) <= node_ids for r in entry["possible_roots"])


def replay(kg, name, current):
    controls = {}
    if name.startswith("org"):
        query = (ENGINE / "requetes/reference.rq").read_text()
        expected = 0 if name == "org-negatif" else 1
        result = reconstruire(kg.graph, query)
        assert len(result["solutions"]) == expected
        a, person, role, unit = map(Variable, ("a", "person", "role", "unit"))
        org = "http://www.w3.org/ns/org#"
        pattern = Pattern(((a, URIRef(org + "member"), person), (a, URIRef(org + "role"), role),
                           (a, URIRef(org + "organization"), unit)))
        pattern_id = pattern.ids()["structural_pattern_id"]
        assert pattern_id in current
        controls["ORG"] = {"discovered": True, "id": pattern_id, "bindings": expected}
    else:
        for label, ref in (("N01", "directe"), ("N02", "chaine"), ("N03", "etoile"),
                           ("N04", "conjonction"), ("year-category", "contraintes")):
            doc = read(REF / "references" / f"{ref}.json")
            rows = [tuple(map(historical_term, triple)) for triple in doc["motif"]]
            pattern_id = key(t for t in rows if t[1] != RDF.type)
            expected = {frozenset(tuple(map(historical_term, t)) for t in case["preuve_attendue"])
                        for case in doc["cas"]}
            result = reconstruire(kg.graph, (REF / "requetes" / f"{ref}.rq").read_text())
            proofs = {frozenset(p) for _, p in result["solutions"]}
            assert proofs == expected and len(result["solutions"]) == 3
            assert pattern_id in current, (name, label, pattern_id)
            controls[label] = {"discovered": True, "id": pattern_id, "bindings": 3,
                               "proof_sizes": sorted(map(len, proofs))}
        if name == "nobel":
            negative = (REF / "requetes/negatif-curie.rq").read_text()
            assert not reconstruire(kg.graph, negative)["solutions"]
            controls["negative-curie"] = {"bindings": 0}
    return controls


def main():
    inputs = read(MULTI / "manifest.json")["entrees"]
    stars = archived_stars()
    reports = {}
    for name, source in inputs.items():
        catalogue = Catalogue.load(HERE / "catalogues" / f"{name}.json.gz")
        kg = load_kg(PROJECT / source["fichier_relatif_au_depot"])
        assert kg.metadata["file_sha256"] == catalogue.document["kg"]["file_sha256"] == source["sha256"]
        assert kg.metadata["triples"] == source["triplets"]
        current = {e["identifiers"]["structural_pattern_id"] for e in catalogue.document["patterns"]}
        composed = archived_composition(name)
        old = stars[name] | composed
        sides = {method: {e["identifiers"]["structural_pattern_id"] for e in catalogue.document["patterns"]
                          if any(p["method"] == method for p in e["provenance"])}
                 for method in ("characteristic_sets", "composition")}
        assert sides["characteristic_sets"] == stars[name], name
        assert current == sides["characteristic_sets"] | sides["composition"]
        check_evidence(kg, catalogue)
        controls = replay(kg, name, current)
        target = controls["ORG" if name.startswith("org") else "N04"]["id"]
        selected = catalogue.pattern(target)
        if not name.startswith("org"):
            reference = read(REF / "references/conjonction.json")
            source_pattern = [tuple(map(historical_term, t)) for t in reference["motif"]]
            params = {Variable(v): historical_term(t) for v, t in reference["parametres"].items()}
            rows = [tuple(params.get(t, t) for t in row) for row in source_pattern]
            selected = Pattern(tuple(t for t in rows if t[1] != RDF.type),
                               tuple(t for t in rows if t[1] == RDF.type))
        support = recompute_support(kg, selected)
        assert support["status"] == "exact"
        sparql = verify_sparql(kg, selected)
        assert sparql["status"] == "verified"
        assert len(reconstruct_proofs(kg, selected)["solutions"]) == support["distinct_bindings"]
        save(HERE / "controles" / f"{name}-support.json", {"indexed": support, "sparql": sparql})
        if name in {"org", "nobel-small"}:
            export_dot(catalogue.inspect(target)["graph"], HERE / "visualisations" / f"{name}.dot")
        reports[name] = {"kg": kg.metadata, "unified": len(current), "previous_union": len(old),
                         "intersection": len(current & old), "new": len(current - old), "missing": len(old - current),
                         "stars": len(stars[name]), "composition": len(sides["composition"]),
                         "multiprovenance": len(set.intersection(*sides.values())),
                         "old_composition": len(composed), "topologies": catalogue.document["statistics"]["topologies"],
                         "references": controls, "truncation": catalogue.document["limits"]["truncation"]}
        print(name, len(current), "previous", len(old), "intersection", len(current & old), flush=True)

    synthetic = {}
    for name, expected in read(MULTI / "controles/attendus.json").items():
        kg = load_kg(MULTI / "controles" / f"{name}.nt")
        catalogue = Catalogue.load(HERE / "catalogues" / f"{name}.json.gz")
        check_evidence(kg, catalogue)
        rows = tuple(tuple(Variable(t[1:]) if t.startswith("?") else from_n3(t) for t in triple)
                     for triple in expected["motif_bgp"])
        support = recompute_support(kg, Pattern(rows))
        assert support["status"] == "exact"
        assert support["distinct_bindings"] == expected["liaisons_bgp"]
        assert support["injective_mni"] == expected["mni_injectif"]
        synthetic[name] = {k: support[k] for k in ("distinct_bindings", "distinct_proofs", "injective_mni")}
    save(HERE / "resultats.json", {"graphs": reports, "synthetic_controls": synthetic})
    for profile in ("deterministic", "09b", "09c"):
        save(HERE / "configurations" / f"{profile}.json", asdict(ExtractionConfig.profile(profile)))


if __name__ == "__main__":
    main()
