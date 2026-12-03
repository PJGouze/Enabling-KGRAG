"""Read the three 16-A selections without reallocating formal references."""
from hashlib import sha256
import gzip
import json
from pathlib import Path

from rdflib import URIRef

from enabling_kgrag.patterns.model import decode_term
from enabling_kgrag.templates import Template

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
PRIOR = HERE.parent / "A-cross-domain-generation"
KGS = ("nobel", "wikidata", "opencitations")


def frozen(name):
    folder = PRIOR / "exports" / name
    manifest = json.loads((PRIOR / "manifest.json").read_bytes())
    for file in ("result.json", "capacity.json", "templates.json.gz"):
        path = folder / file
        if sha256(path.read_bytes()).hexdigest() != manifest["deliverable_sha256"][str(path.relative_to(ROOT))]:
            raise ValueError(f"Frozen file changed: {path}")
    result = json.loads((folder / "result.json").read_bytes())
    population = json.loads((folder / "capacity.json").read_bytes())
    templates = {row["template"]["template_id"]: Template.from_document(row["template"])
                 for row in json.loads(gzip.decompress((folder / "templates.json.gz").read_bytes()))["templates"]}
    profiles = {row["instance"]["instance_id"]: row for p in population["profiles"] for row in p["records"]}
    selected = {i for arm in result["experiments"].values() for i in arm["selected_ids"]}
    refs = {i: {k: v for k, v in profiles[i]["instance"].items() if k != "costs"} for i in sorted(selected)}
    return result, refs, templates, profiles


def public_iris(refs, templates):
    return {str(t) for r in refs.values() for triple in templates[r["template_id"]].triples
            for t in triple if isinstance(t, URIRef)} | {
        str(decode_term(term)) for r in refs.values() for term in r["parameters"].values() if term["kind"] == "iri"}
