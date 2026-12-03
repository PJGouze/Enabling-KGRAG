"""Fetch only authorized lexical resources derived from frozen inputs and contracts."""
import argparse
import importlib.util
import json
import logging
from pathlib import Path
import re
from urllib.parse import urlencode

from frozen import PRIOR, frozen, public_iris

spec = importlib.util.spec_from_file_location("source_capture", PRIOR / "controles/acquire.py")
external = importlib.util.module_from_spec(spec)
spec.loader.exec_module(external)
BOUNDS = {"wikidata": (23, 12 * 1024**2), "opencitations": (2, 1024**2)}
BR = "https://w3id.org/oc/meta/br/"


def acquire(name, output, *, retry_meta=False):
    count, max_bytes = BOUNDS[name]
    _, refs, templates, _ = frozen(name)
    iris = public_iris(refs, templates)
    if name == "wikidata":
        pattern = re.compile(r"http://www.wikidata.org/(?:entity/|prop/direct/)([QP][0-9]+)")
        items = sorted({m[1] for iri in iris if (m := pattern.fullmatch(iri))})
        queries = [
            (item, f"https://www.wikidata.org/wiki/Special:EntityData/{item}.ttl?flavor=dump", "text/turtle")
            for item in items
        ]
    else:
        works = sorted(iri for iri in iris if re.fullmatch(re.escape(BR) + r"[0-9]+", iri))
        queries = []
        for i in range(0, len(works), 10):
            values = " ".join(f"<{term}>" for term in works[i:i + 10])
            query = f"""PREFIX dct: <http://purl.org/dc/terms/>
PREFIX datacite: <http://purl.org/spar/datacite/>
PREFIX literal: <http://www.essepuntato.it/2010/06/literalreification/>
CONSTRUCT {{ ?work ?p ?o . ?work datacite:hasIdentifier ?id .
?id literal:hasLiteralValue ?value ; datacite:usesIdentifierScheme ?scheme . }}
WHERE {{ VALUES ?work {{ {values} }}
  {{ VALUES ?p {{ dct:title dct:description <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> }}
     ?work ?p ?o }}
  UNION {{ ?work datacite:hasIdentifier ?id . ?id literal:hasLiteralValue ?value .
           OPTIONAL {{ ?id datacite:usesIdentifierScheme ?scheme }} }}
}}"""
            queries.append((f"metadata-{i}", "https://w3id.org/oc/meta/sparql?" + urlencode({"query": query}),
                            external.ACCEPT))
    if len(queries) > count:
        raise ValueError("Proposed calls exceed the approved scope")
    external.LIMITS[name] = max_bytes
    if retry_meta:
        if name != "opencitations":
            raise ValueError("This retry is restricted to the approved Meta budget")
        previous = json.loads((output / "capture.json").read_bytes())
        if previous["source"] != name or len(previous["requests"]) != 1 or previous["requests"][0].get("triples"):
            raise ValueError("No unused approved retry for a failed Meta request")
        capture = external.Capture.__new__(external.Capture)
        capture.path, capture.source = output, name
        capture.contact = "local scientific reproducibility study"
        capture.bytes, capture.rows = previous["bytes"], previous["requests"]
        works = sorted(iri for iri in iris if re.fullmatch(re.escape(BR) + r"[0-9]+", iri))
        values = " ".join(f"<{term}>" for term in works)
        query = f"""PREFIX dct: <http://purl.org/dc/terms/>
PREFIX datacite: <http://purl.org/spar/datacite/>
PREFIX literal: <http://www.essepuntato.it/2010/06/literalreification/>
CONSTRUCT {{ ?work ?p ?o . ?work datacite:hasIdentifier ?id . ?id literal:hasLiteralValue ?v . }}
WHERE {{
  {{ VALUES ?work {{ {values} }} VALUES ?p {{ dct:title dct:description <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> }}
     ?work ?p ?o }}
  UNION {{ VALUES ?work {{ {values} }} ?work datacite:hasIdentifier ?id . ?id literal:hasLiteralValue ?v . }}
}}"""
        queries = [("metadata-retry", "https://w3id.org/oc/meta/sparql?" + urlencode({"query": query}),
                    external.ACCEPT)]
    else:
        capture = external.Capture(output, name, "local scientific reproducibility study")
    if len(capture.rows) + len(queries) > count:
        raise ValueError("Proposed calls exceed the approved scope")
    for key, url, accept in queries:
        try:
            blob, media = capture.get(url, key, accept=accept)
            graph = external.rdf(blob, media)
            capture.rows[-1]["triples"] = len(graph)
            if name == "wikidata":
                capture.rows[-1]["revisions"] = sorted({str(o) for _, p, o in graph
                                                        if str(p) in ("http://schema.org/version", "https://schema.org/version")})
        except (OSError, RuntimeError, ValueError) as error:
            capture.rows[-1]["error"] = str(error)
            # Finish with available data unless the next request would exceed the cap.
            if capture.bytes >= max_bytes or "cap" in str(error):
                break
    external.write(output / "capture.json", {"source": name, "bytes": capture.bytes, "requests": capture.rows})
    print(json.dumps({"source": name, "bytes": capture.bytes, "requests": len(capture.rows),
                      "successful": sum("triples" in row for row in capture.rows)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=BOUNDS)
    parser.add_argument("output", type=Path)
    parser.add_argument("--approved", action="store_true")
    parser.add_argument("--retry-meta", action="store_true")
    args = parser.parse_args()
    if not args.approved:
        parser.error("Explicit authorization is required")
    logging.getLogger("rdflib.term").setLevel(logging.ERROR)
    acquire(args.source, args.output, retry_meta=args.retry_meta)
