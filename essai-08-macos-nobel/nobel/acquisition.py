"""Acquisition SPARQL et conversion fidèle des termes du graphe nommé."""
import argparse
import json
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from rdflib import BNode, Graph, Literal, URIRef

from echantillonner import canonicalize
from inventorier import ROOT, save

ENDPOINT = "https://data.nobelprize.org/store/sparql"
PLAN = {
    "sources/instances-select.json": ("sources/instances-select.rq", "application/sparql-results+json"),
    "sources/graphe-7.json": ("sources/graphe-7.rq", "application/sparql-results+json"),
    "traces/count.json": ("sources/count.rq", "application/sparql-results+json"),
    "traces/graphes.json": ("sources/graphes.rq", "application/sparql-results+json"),
    "ontologies/nobel.rdf": (None, "application/rdf+xml"),
}


def download(destination):
    destination.mkdir(parents=True, exist_ok=True)
    if any((destination / path).exists() for path in (*PLAN, "traces/acquisition.json")):
        raise FileExistsError("Choisir un répertoire sans capture existante")
    records = {}
    for path, (query, media) in PLAN.items():
        url = ENDPOINT + "?" + urlencode({"query": (ROOT / query).read_text()}) if query else "https://data.nobelprize.org/terms"
        with urlopen(Request(url, headers={"Accept": media}), timeout=90) as response:
            if response.headers.get_content_type() != media:
                raise ValueError(f"Type inattendu pour {url}: {response.headers.get_content_type()}")
            data = response.read()
            records[path] = {"url_source": url, "url_finale": response.url, "format_http": media,
                             "date": datetime.now(ZoneInfo("Europe/Paris")).isoformat()}
        target = destination / path
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(data)
    save(destination / "traces/acquisition.json", records)


def term(binding, nodes):
    kind, value = binding["type"], binding["value"]
    if kind == "uri":
        return URIRef(value)
    if kind == "bnode":
        if value not in nodes:
            nodes[value] = BNode(f"n{len(nodes)}")
        return nodes[value]
    if kind in {"literal", "typed-literal"}:
        datatype = binding.get("datatype")
        return Literal(value, lang=binding.get("xml:lang"),
                       datatype=URIRef(datatype) if datatype else None, normalize=False)
    raise ValueError(f"Type SPARQL inconnu: {kind}")


def graph_from_bindings(path, expected):
    parsed = json.loads(path.read_text())
    rows = parsed["results"]["bindings"]
    nodes = {}
    graph = Graph()
    for row in rows:
        graph.add(tuple(term(row[key], nodes) for key in ("s", "p", "o")))
    if len(rows) != expected or len(graph) != expected:
        raise ValueError(f"Compte attendu {expected}, reçu {len(rows)} lignes et {len(graph)} triplets distincts")
    return graph


def convert(root):
    counts = {r["g"]["value"]: int(r["triplets"]["value"]) for r in
              json.loads((root / "traces/graphes.json").read_text())["results"]["bindings"]}
    total = int(json.loads((root / "traces/count.json").read_text())["results"]["bindings"][0]["triplets"]["value"])
    if total != sum(counts.values()):
        raise ValueError(f"Compteurs du service incohérents: {counts}, total {total}")
    graph = graph_from_bindings(root / "sources/instances-select.json", counts["https://data.nobelprize.org/store/6"])
    graph_from_bindings(root / "sources/graphe-7.json", counts["https://data.nobelprize.org/store/7"])
    write_nt(canonicalize(graph), root / "sources/nobel.nt")


def write_nt(graph, path):
    path.write_text("\n".join(sorted(graph.serialize(format="nt").rstrip("\n").split("\n"))) + "\n",
                    encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--racine", type=Path, default=ROOT)
    parser.add_argument("--telecharger", action="store_true")
    args = parser.parse_args()
    if args.telecharger:
        download(args.racine)
    convert(args.racine)
