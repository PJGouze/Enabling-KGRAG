"""Approved bounded acquisition. Rebuild local extracts offline from the raw captures."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from time import sleep
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import rdflib
from rdflib import Graph, Literal, RDF, RDFS, URIRef

from enabling_kgrag import load_kg
from enabling_kgrag.validation import triple_order

WIKI_SEEDS = ("Q90", "Q84", "Q60", "Q64", "Q220", "Q1490", "Q13371", "Q34433", "Q35794",
              "Q937", "Q7186", "Q7259")
OC_SEEDS = ("06101801781", "06180334099", "062501777134")
WD = "http://www.wikidata.org/entity/"
WDT = "http://www.wikidata.org/prop/direct/"
BR = "https://w3id.org/oc/meta/br/"
CITING = "http://purl.org/spar/cito/hasCitingEntity"
CITED = "http://purl.org/spar/cito/hasCitedEntity"
TITLE = "http://purl.org/dc/terms/title"
MIB = 1024**2
LIMITS = {"wikidata": 24 * MIB, "opencitations": 12 * MIB}
MAX_TRIPLES = 4000
ACCEPT = "application/n-triples, text/turtle;q=0.9"


def write(path, document):
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")


class Capture:
    def __init__(self, path, source, contact):
        path.mkdir(parents=True, exist_ok=False)
        self.path, self.source, self.contact = path, source, contact
        self.bytes = 0
        self.rows = []

    def get(self, url, key, *, accept=ACCEPT):
        if len(self.rows) >= 48 or self.bytes >= LIMITS[self.source]:
            raise RuntimeError("approved acquisition cap reached")
        request = Request(url, headers={"Accept": accept, "User-Agent": f"Enabling-KGRAG-16A/1.0 ({self.contact})"})
        record = {"key": key, "request": url}
        self.rows.append(record)
        try:
            with urlopen(request, timeout=18) as response:
                remaining = LIMITS[self.source] - self.bytes
                amount = response.headers.get("Content-Length")
                if amount and int(amount) > remaining:
                    raise RuntimeError("response would exceed approved byte cap")
                data = response.read(remaining)
                self.bytes += len(data)
                if len(data) == remaining and not amount:
                    raise RuntimeError("response reached the approved byte cap")
                media = response.headers.get_content_type()
                raw = f"{len(self.rows):02d}.raw"
                (self.path / raw).write_bytes(data)
                record.update(file=raw, sha256=sha256(data).hexdigest(), bytes=len(data), media=media,
                              url=response.url, last_modified=response.headers.get("Last-Modified"),
                              etag=response.headers.get("ETag"), status=response.status)
                return data, media
        except (RuntimeError, ValueError, OSError, URLError) as error:
            record["error"] = str(error)
            raise
        finally:
            write(self.path / "capture.json", {"source": self.source, "bytes": self.bytes, "requests": self.rows})
            sleep(0.35)


def rdf(data, media):
    if media not in ("application/n-triples", "text/plain", "text/turtle", "application/rdf+xml"):
        raise ValueError(f"Unexpected RDF media type: {media}")
    previous = rdflib.NORMALIZE_LITERALS
    rdflib.NORMALIZE_LITERALS = False
    try:
        return Graph().parse(data=data, format={"application/n-triples": "nt", "text/plain": "nt",
                                                "application/rdf+xml": "xml", "text/turtle": "turtle"}[media])
    finally:
        rdflib.NORMALIZE_LITERALS = previous


def wiki_response(capture, ident):
    blob, media = capture.get(f"https://www.wikidata.org/wiki/Special:EntityData/{ident}.ttl?flavor=dump",
                              ident, accept="text/turtle")
    graph = rdf(blob, media)
    versions = sorted(str(o) for _, p, o in graph if str(p) in ("http://schema.org/version", "https://schema.org/version"))
    capture.rows[-1]["revisions"] = versions
    return graph


def wikidata(capture):
    seed_graphs = [wiki_response(capture, ident) for ident in WIKI_SEEDS]
    frontier = Counter(str(o)[len(WD):] for g in seed_graphs for _, p, o in g
                       if str(p).startswith(WDT) and str(o).startswith(WD + "Q") and str(o)[len(WD):] not in WIKI_SEEDS)
    # Prefer identifiers shared by more seed responses, with a stable numeric tie break.
    follow = sorted(frontier, key=lambda q: (-frontier[q], int(q[1:])))[:36]
    for ident in follow:
        wiki_response(capture, ident)


def cite_query(identifier):
    return f"""CONSTRUCT {{ ?citation <{CITING}> ?a ; <{CITED}> ?b . }}
WHERE {{ {{ SELECT DISTINCT ?citation ?a ?b WHERE {{
  {{ ?citation <{CITING}> <{BR}{identifier}> ; <{CITED}> ?b . BIND(<{BR}{identifier}> AS ?a) }}
  UNION {{ ?citation <{CITED}> <{BR}{identifier}> ; <{CITING}> ?a . BIND(<{BR}{identifier}> AS ?b) }}
}} ORDER BY ?citation ?a ?b LIMIT 48 }} }}"""


def opencitations(capture):
    frontier = list(OC_SEEDS)
    used = set()
    discovered = set()
    for _ in range(24):
        if not frontier:
            break
        ident = frontier.pop(0)
        used.add(ident)
        query = cite_query(ident)
        data, media = capture.get("https://w3id.org/oc/index/sparql?" + urlencode({"query": query}), "index:" + ident)
        graph = rdf(data, media)
        discovered.update(str(o)[len(BR):] for _, p, o in graph if str(p) in (CITING, CITED) and str(o).startswith(BR))
        frontier = sorted(discovered - used)
    values = sorted(discovered)[:240]
    for i in range(0, len(values), 20):
        iris = " ".join(f"<{BR}{ident}>" for ident in values[i:i + 20])
        query = f"""CONSTRUCT {{ ?work ?p ?o }} WHERE {{
  VALUES ?work {{ {iris} }} VALUES ?p {{ <{TITLE}> <{RDF.type}> <http://prismstandard.org/namespaces/basic/2.0/publicationDate> }}
  ?work ?p ?o .
}}"""
        capture.get("https://w3id.org/oc/meta/sparql?" + urlencode({"query": query}), f"meta:{i}")


def select(source, capture):
    document = json.loads((capture / "capture.json").read_bytes())
    groups = []
    for row in document["requests"]:
        if "file" not in row:
            continue
        data = (capture / row["file"]).read_bytes()
        if sha256(data).hexdigest() != row["sha256"]:
            raise ValueError("Raw capture changed")
        graph = rdf(data, row["media"])
        if source == "wikidata":
            focus = URIRef(WD + row["key"])
            group = [t for t in graph if t[0] == focus and (
                str(t[1]).startswith(WDT) or t[1] == RDF.type or
                t[1] == RDFS.label and isinstance(t[2], Literal) and t[2].language == "en"
            )]
            groups.extend(([t] for t in sorted(group, key=triple_order)))
        elif row["key"].startswith("index:"):
            for resource in sorted(set(graph.subjects())):
                pair = [t for t in graph.triples((resource, None, None)) if str(t[1]) in (CITING, CITED)]
                if {str(t[1]) for t in pair} == {CITING, CITED}:
                    groups.append(sorted(pair, key=triple_order))
        else:
            groups.extend(([t] for t in sorted(graph, key=triple_order)))
    selected = set()
    for rows in groups:
        if len(selected | set(rows)) <= MAX_TRIPLES:
            selected.update(rows)
    if not selected:
        raise ValueError("No RDF source rows acquired")
    graph = Graph()
    for row in selected:
        graph.add(row)
    data = graph.serialize(format="nt", encoding="utf-8")
    target = capture / "source.nt"
    target.write_bytes(b"\n".join(sorted(data.splitlines())) + b"\n")
    kg = load_kg(target)
    return {"triples": len(kg.graph), "sha256": sha256(target.read_bytes()).hexdigest(),
            "graph_sha256": kg.metadata["graph_sha256"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=LIMITS)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--approved", action="store_true")
    parser.add_argument("--contact", default="local research replay; single requests")
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    if args.rebuild:
        print(json.dumps(select(args.source, args.directory)))
        return
    if not args.approved:
        parser.error("Acquisition requires explicit user approval")
    capture = Capture(args.directory, args.source, args.contact)
    error = None
    try:
        {"wikidata": wikidata, "opencitations": opencitations}[args.source](capture)
    except (RuntimeError, ValueError, OSError) as exc:
        error = str(exc)
    finally:
        write(capture.path / "capture.json", {"source": args.source, "bytes": capture.bytes, "requests": capture.rows,
                                            "interruption": error})
    result = select(args.source, args.directory) if any("file" in r for r in capture.rows) else {}
    print(json.dumps({"source": args.source, "bytes": capture.bytes, "requests": len(capture.rows),
                      "interruption": error, **result}))
    if error:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
