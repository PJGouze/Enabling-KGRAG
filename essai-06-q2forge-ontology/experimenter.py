"""Rejoue les quatre variantes avec des endpoints et caches distincts."""
import argparse
import json
import os
import subprocess
import sys
from hashlib import sha256
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from time import monotonic
from urllib.request import Request, urlopen

import yaml
from rdflib import Graph, Literal, URIRef

ROOT = Path(__file__).resolve().parent
ESSAI05 = ROOT.parent / "essai-05-q2forge"
sys.path.insert(0, str(ESSAI05))
from endpoint import Sparql
from rejouer import EX, SHA256, SOURCE, charger
from rdflib.namespace import RDFS
from rdflib.compare import isomorphic

QUESTIONS = {
    "fr": "Qui occupe le rôle chief research officer dans le département Research Department ?",
    "en": "Who holds the role of chief research officer in the Research Department?",
}
PORTS = dict(original=8061, lexical=8062, schema=8063)
SOURCES = {
    "org.ttl": ("turtle", "https://www.w3.org/ns/org.ttl", "http://www.w3.org/ns/org#"),
    "foaf.rdf": ("xml", "https://xmlns.com/foaf/spec/index.rdf", "http://xmlns.com/foaf/0.1/"),
    "vcard.rdf": ("xml", "https://www.w3.org/2006/vcard/ns.rdf", "http://www.w3.org/2006/vcard/ns#"),
}
LABEL = (EX.chiefResearchOfficer, RDFS.label, Literal("chief research officer"))
ENV = {
    "OLLAMA_HOST": "http://127.0.0.1:11434", "LANGSMITH_TRACING": "false",
    "LANGCHAIN_TRACING_V2": "false", "LANGFUSE_TRACING_ENABLED": "false",
    "ANONYMIZED_TELEMETRY": "false", "PYTHONHASHSEED": "0",
}


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class Endpoint(Sparql):
    def answer(self, text):
        print(json.dumps({"endpoint": self.server.kind, "requete": text}, ensure_ascii=False),
              file=self.server.trace, flush=True)
        super().answer(text)

    def log_message(self, *_):
        pass


def endpoint_url(kind):
    return f"http://127.0.0.1:{PORTS[kind]}/sparql"


def graphs():
    original = charger(SOURCE)
    assert len(original) == 71 and sha256(SOURCE.read_bytes()).hexdigest() == SHA256
    lexical_path = ROOT / "configurations/org-label.ttl"
    lexical_path.write_bytes(SOURCE.read_bytes() + ("\n" + " ".join(t.n3() for t in LABEL) + " .\n").encode())
    lexical = charger(lexical_path)
    copy = Graph()
    copy += lexical
    copy.remove(LABEL)
    assert len(lexical) == 72 and isomorphic(copy, original)
    schema = Graph()
    for name, (fmt, url, _) in SOURCES.items():
        schema.parse(ROOT / "ontologies" / name, format=fmt, publicID=url)
    return dict(original=original, lexical=lexical, schema=schema)


def configuration(case, instances, schema, work):
    path = ROOT / "configurations" / f"{case}.yml"
    config = yaml.safe_load((ESSAI05 / "params-org.yml").read_text())
    config.update(
        kg_sparql_endpoint_url=endpoint_url(instances),
        ontologies_sparql_endpoint_url=endpoint_url(schema),
        data_directory=str(work / f"donnees-{case}"),
        temp_directory=str(work / f"tmp-{case}"),
    )
    path.write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


def request(kind, source):
    with urlopen(Request(endpoint_url(kind), data=source.encode(),
                         headers={"Content-Type": "application/sparql-query"}), timeout=60) as response:
        return json.load(response)


def subprocess_trace(command, work, trace, timeout):
    start = monotonic()
    with trace.open("w", encoding="utf-8") as output:
        try:
            result = subprocess.run(command, cwd=work, stdout=output, stderr=subprocess.STDOUT,
                                    env=os.environ | ENV | {"PYTHONPATH": str(work / "backend")},
                                    timeout=timeout, check=False)
            status = result.returncode
        except subprocess.TimeoutExpired:
            output.write("\nDélai maximal dépassé\n")
            status = 124
    return {"secondes": round(monotonic() - start, 3), "code": status}


def archive_preprocessing(data, temp, dest):
    files = {
        **{path.name: path for path in (data / "org/preprocessing").glob("*.txt")},
        **{path.name: path for path in temp.glob("*.txt")},
    }
    counts = {}
    for name, path in files.items():
        payload = path.read_bytes()
        (dest / name).write_bytes(payload)
        counts[name] = len(payload.splitlines())
    indexes = list(data.rglob("*.faiss"))
    if indexes:
        import faiss

        counts["documents_indexes"] = sum(faiss.read_index(str(path)).ntotal for path in indexes)
    return counts


def run_case(case, config, work, repeats):
    python = str(Path(sys.executable))
    dest = ROOT / "traces" / case
    dest.mkdir(exist_ok=True)
    stages = {}
    for step, options in (
        ("gen_descriptions", []),
        ("compute_embeddings", ["--model", "nomic-local", "--classes", "classes_with_instances_description.txt"]),
    ):
        stages[step] = subprocess_trace(
            [python, "-m", f"app.preprocessing.{step}", "-p", str(config), *options],
            work, dest / f"{step}.log", 180,
        )
    counts = archive_preprocessing(work / f"donnees-{case}", work / f"tmp-{case}", dest)
    runs = {}
    if all(item["code"] == 0 for item in stages.values()):
        for language, question in QUESTIONS.items():
            runs[language] = []
            for repeat in range(1, repeats + 1):
                tag = f"{case}-{language}-{repeat}"
                trace = dest / f"{tag}.log"
                run = subprocess_trace([python, str(ROOT / "scenario.py"), str(config), question],
                                       work, trace, 200)
                events = [json.loads(line) for line in trace.read_text().splitlines()
                          if line.startswith('{"type":')]
                nodes = [event["donnees"] for event in events if event["type"] == "noeud"]
                run.update(trace=str(trace.relative_to(ROOT)), question=question, noeuds=nodes,
                           scores=[event["donnees"] for event in events if event["type"] == "similarite"])
                runs[language].append(run)
                save(dest / f"{tag}.json", run)
                if counts.get("documents_indexes") == 0:
                    break
    return {"pretraitement": stages, "comptages": counts, "executions": runs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", type=Path)
    parser.add_argument("--repetitions", type=int, default=3, choices=(1, 2, 3))
    args = parser.parse_args()
    expected = json.loads((ESSAI05 / "manifest.json").read_text())["backend"]["commit"]
    revision = subprocess.check_output(["git", "-C", str(args.backend), "rev-parse", "HEAD"], text=True).strip()
    if revision != expected:
        parser.error(f"Commit backend attendu {expected}, observé {revision}")
    import tempfile
    work_root = ROOT / ".travail"
    work_root.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=work_root))
    (work / "backend").symlink_to(args.backend.resolve(), target_is_directory=True)
    os.symlink(work / "backend/app", work / "app", target_is_directory=True)
    cache_log = (ROOT / "traces/endpoints.jsonl").open("w", encoding="utf-8", buffering=1)
    for kind, graph in graphs().items():
        server = ThreadingHTTPServer(("127.0.0.1", PORTS[kind]), Endpoint)
        server.kind, server.graph, server.trace = kind, graph, cache_log
        Thread(target=server.serve_forever, daemon=True).start()

    result = {}
    control = (ROOT / "requetes/controle-reference.rq").read_text()
    assert control == (ESSAI05 / "requetes/reference.rq").read_text()
    for case, instances, schema in (
        ("A", "original", "original"), ("C", "lexical", "lexical"),
        ("B", "original", "schema"), ("D", "lexical", "schema"),
    ):
        print(f"Configuration {case}", flush=True)
        config = configuration(case, instances, schema, work)
        check = request(instances, control)
        rows = check["results"]["bindings"]
        assert len(rows) == 1 and rows[0]["personne"]["value"] == str(EX.charles)
        instance_file = SOURCE if instances == "original" else ROOT / "configurations/org-label.ttl"
        result[case] = {"controle": check, "triplets": 71 if instances == "original" else 72,
                        "sha256": sha256(instance_file.read_bytes()).hexdigest()}
        result[case].update(run_case(case, config, work, args.repetitions))
        save(ROOT / "resultats.json", result)


if __name__ == "__main__":
    main()
