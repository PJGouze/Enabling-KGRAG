"""Check exact archived inputs, renderable structures and catalogue load cost."""
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

from rdflib import RDF, URIRef, Variable

from enabling_kgrag import Pattern, load_kg, pattern_query, validate_witness
from enabling_kgrag.explorer.catalogue_view import directed_cycle, index_catalogue, matches_kg, read_catalogue
from enabling_kgrag.explorer.evidence_view import witness_view
from enabling_kgrag.explorer.graph_view import elements
from enabling_kgrag.patterns.model import decode_term

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
INTEGRATION = ROOT / "essai-09-pattern-extraction/integration"
INPUTS = json.loads((INTEGRATION / "manifest.json").read_text())
REFS = json.loads((INTEGRATION / "resultats.json").read_text())
RESULT = {}


def inspect(catalogue, kg, identifier):
    entry = catalogue.inspect(identifier)
    pattern = catalogue.pattern(identifier)
    example = entry["evidence"][0]
    binding = {Variable(k): decode_term(v) for k, v in example["binding"].items()}
    proof = validate_witness(kg, pattern, binding)
    assert proof["status"] == "verified"
    assert set(proof["triples"]) == {tuple(map(decode_term, t)) for t in example["triples"]}
    data = elements(entry["graph"])
    relation_edges = [e["data"] for e in data if e["data"].get("kind") == "relation"]
    proof_edges = [e["data"] for e in elements(witness_view(example)) if "source" in e["data"]]
    assert len(relation_edges) == len(pattern.triples) and len(proof_edges) == len(proof["triples"])
    node_terms = {n["id"]: decode_term(n["term"]) for n in entry["graph"]["nodes"]}
    assert {(node_terms[e["source"]], URIRef(e["predicate"]), node_terms[e["target"]]) for e in relation_edges} == set(pattern.triples)
    return {"id": identifier, "arcs": len(relation_edges), "proof_verified": True,
            "directed_cycle": directed_cycle(entry["graph"]), "family": entry["topology"]["family"],
            "bgp": pattern_query(pattern)}


for name, source in INPUTS["entrees"].items():
    path = INTEGRATION / "catalogues" / f"{name}.json.gz"
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == INPUTS["fichiers_experimentaux_sha256"][path.relative_to(INTEGRATION).as_posix()]
    start = perf_counter()
    catalogue = read_catalogue(raw)
    load_time = perf_counter() - start
    indexed = index_catalogue(catalogue)
    index_time = perf_counter() - start - load_time
    kg = load_kg(ROOT / source["fichier_relatif_au_depot"])
    assert kg.metadata["file_sha256"] == source["sha256"] and matches_kg(catalogue, kg)
    controls = {key: inspect(catalogue, kg, ref["id"]) for key, ref in REFS["graphs"][name]["references"].items()
                if "id" in ref}
    if name.startswith("nobel"):
        extended = catalogue.pattern(controls["N04"]["id"])
        omits = {"http://data.nobelprize.org/terms/year", "http://data.nobelprize.org/terms/category"}
        triangle = Pattern(tuple(t for t in extended.triples if str(t[1]) not in omits))
        controls["N04-triangle"] = inspect(catalogue, kg, triangle.ids()["structural_pattern_id"])
        assert controls["N04-triangle"]["arcs"] == 3 and not controls["N04-triangle"]["directed_cycle"]
        for field, value in (("datatype", "http://www.w3.org/2001/XMLSchema#integer"), ("language", "en")):
            match = next(r for r in indexed if any(
                n.get("term", {}).get(field) == value for n in r["record"]["observed_profiles"].values()))
            controls[field] = inspect(catalogue, kg, match["identifier"])
            controls[field]["term"] = value
    RESULT[name] = {"catalogue_sha256": sha256(raw).hexdigest(), "catalogue_load_validate_seconds": load_time,
                    "catalogue_index_seconds": index_time, "patterns": len(indexed), "controls": controls}
    print(name, RESULT[name]["patterns"], round(load_time, 3), round(index_time, 3), flush=True)

for name, tag in (("boucle", "loop"), ("paralleles", "parallel")):
    kg = load_kg(ROOT / "essai-09-pattern-extraction/multicentres/controles" / f"{name}.nt")
    catalogue = read_catalogue((INTEGRATION / "catalogues" / f"{name}.json.gz").read_bytes())
    target = next(r for r in catalogue.document["patterns"] if tag in r["topology"]["tags"])
    RESULT[name] = inspect(catalogue, kg, target["identifiers"]["structural_pattern_id"])

(HERE / "controles/audit.json").write_text(json.dumps(RESULT, indent=2) + "\n")
