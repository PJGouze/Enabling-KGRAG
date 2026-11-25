"""Rejoue le scénario 5 sur D en anglais avec un budget fixe par modèle."""
import argparse
import json
import shutil
import subprocess
import sys
from hashlib import sha256
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import yaml
from rdflib import Graph

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "essai-06-q2forge-ontology"
sys.path.insert(0, str(OLD))
from experimenter import Endpoint, QUESTIONS, SOURCES, charger, save, subprocess_trace

MODELS = ("llama3.2:1b", "llama3.2:3b", "qwen2.5:3b")
BUDGET = 200


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", type=Path)
    parser.add_argument("cache_d", type=Path, help="Répertoire donnees-D produit à l’essai 06")
    parser.add_argument("modeles", nargs="+", choices=MODELS)
    args = parser.parse_args()
    backend = args.backend.resolve()
    manifest = json.loads((OLD / "manifest.json").read_text())
    assert subprocess.check_output(["git", "-C", str(backend), "rev-parse", "HEAD"],
                                   text=True).strip() == manifest["backend"]["commit"]
    instances = OLD / "configurations/org-label.ttl"
    assert sha256(instances.read_bytes()).hexdigest() == manifest["instances_annotees"]["sha256"]
    expected_cache = json.loads((ROOT / "manifest.json").read_text())["cache_D_sha256"]
    observed_cache = {
        str(path.relative_to(args.cache_d)): sha256(path.read_bytes()).hexdigest()
        for path in args.cache_d.rglob("*") if path.is_file()
    }
    if observed_cache != expected_cache:
        parser.error("Le cache D diffère de celui archivé dans le manifeste")
    schema = Graph()
    inventory = json.loads((OLD / "ontologies/inventaire.json").read_text())
    for name, (fmt, url, _) in SOURCES.items():
        file = OLD / "ontologies" / name
        assert sha256(file.read_bytes()).hexdigest() == inventory[name]["sha256"]
        schema.parse(file, format=fmt, publicID=url)

    config_base = yaml.safe_load((OLD / "configurations/D.yml").read_text())
    results = {}
    with TemporaryDirectory(prefix="enabling-kgrag-07-") as tmp, (
        ROOT / "traces/endpoints.jsonl"
    ).open("w", encoding="utf-8", buffering=1) as http_trace:
        work = Path(tmp)
        (work / "backend").symlink_to(backend, target_is_directory=True)
        for kind, graph in (("instances", charger(instances)), ("schema", schema)):
            key = "kg_sparql_endpoint_url" if kind == "instances" else "ontologies_sparql_endpoint_url"
            port = int(config_base[key].split(":")[2].split("/")[0])
            server = ThreadingHTTPServer(("127.0.0.1", port), Endpoint)
            server.kind, server.graph, server.trace = kind, graph, http_trace
            Thread(target=server.serve_forever, daemon=True).start()

        for model in args.modeles:
            tag = model.replace(":", "-")
            print(f"Scénario 5 · {model}", flush=True)
            config = yaml.safe_load((OLD / "configurations/D.yml").read_text())
            config["seq2seq_models"]["llama-local"]["id"] = model
            storage = work / tag
            shutil.copytree(args.cache_d, storage / "donnees")
            config["data_directory"] = str(storage / "donnees")
            config["temp_directory"] = str(storage / "tmp")
            params = ROOT / "traces" / f"{tag}.yml"
            params.write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding="utf-8")
            trace = ROOT / "traces" / f"{tag}.log"
            run = subprocess_trace(
                [sys.executable, str(OLD / "scenario.py"), str(params), QUESTIONS["en"]],
                work, trace, BUDGET,
            )
            events = [json.loads(line) for line in trace.read_text().splitlines()
                      if line.startswith('{"type":')]
            run.update(trace=str(trace.relative_to(ROOT)), question=QUESTIONS["en"],
                       noeuds=[event["donnees"] for event in events if event["type"] == "noeud"],
                       scores=[event["donnees"] for event in events if event["type"] == "similarite"])
            results[model] = run
            save(ROOT / "traces/modeles.json", results)


if __name__ == "__main__":
    main()
