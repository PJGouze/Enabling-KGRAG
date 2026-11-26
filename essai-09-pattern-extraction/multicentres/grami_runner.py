"""Exécution isolée du sous-graphe orienté GraMi, comparaison après décodage."""
import argparse
import gzip
import json
import os
import re
import signal
import subprocess
import tempfile
from pathlib import Path
from time import perf_counter

from rdflib import Variable, URIRef

from canonicaliser import canonical
from fixtures import CASES, graph_for, motif
from grami_io import collapse, decode, encode, parse_lines

import sys
sys.path.append(str(Path(__file__).resolve().parents[1] / "characteristic-sets"))
from extraire import load_inputs, save

ROOT = Path(__file__).resolve().parent
DURATION = 3
HEAP = "384m"


def patterns(output, meta):
    sections = re.split(r"(?m)^\d+:\s*$", output)
    header = sections[0].splitlines()
    if len(header) < 2 or not header[1].strip().isdigit():
        raise ValueError("En-tête de sortie incomplet")
    found = set()
    incomplete, wider = 0, 0
    for section in sections[1:]:
        labels, edges = parse_lines(section)
        try:
            triples = collapse(labels, edges, meta["mode"])
        except ValueError:
            incomplete += 1
            continue
        if not (1 <= len(triples) <= 5):
            wider += 1
            continue
        decoded = [(Variable(f"n{s}"), URIRef(meta["predicats"][str(p)]), Variable(f"n{o}")) for s, p, o in triples]
        found.add(canonical(decoded)[0])
    if int(header[1]) != len(sections) - 1:
        raise ValueError("Nombre de motifs incomplet")
    return found, {"motifs_bruts": int(header[1]), "secondes_natives": float(header[0]),
                   "incidences_incompletes": incomplete, "hors_taille_rdf": wider}


def run(classes, name, source, meta, threshold):
    label = f"{name}-{meta['mode']}-s{threshold}"
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        (temp / "graphe.lg").write_text(source)
        argv = ["/usr/bin/time", "-l", "java", "-Xms32m", f"-Xmx{HEAP}", "-cp", str(classes),
                "Dijkstra.main", f"freq={threshold}", "filename=graphe.lg", f"datasetFolder={temp}/",
                "approximate=1", "limitedtime=false", "distinct=false", "maxLabelAppearance=-1"]
        start = perf_counter()
        with (ROOT / "grami" / f"{label}.log").open("w") as log:
            p = subprocess.Popen(argv, cwd=temp, stdout=log, stderr=log, start_new_session=True)
            try:
                code = p.wait(timeout=DURATION)
                status = "sortie produite" if code == 0 else "échec JVM"
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGTERM)
                try:
                    p.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    os.killpg(p.pid, signal.SIGKILL)
                    p.wait()
                status = "hors délai"
        elapsed = perf_counter() - start
        outfile = temp / "Output.txt"
        statistics, result = {}, set()
        if outfile.exists():
            raw = outfile.read_text()
            (ROOT / "grami" / f"{label}.sortie.txt").write_text(raw)
            if status == "sortie produite":
                try:
                    result, statistics = patterns(raw, meta)
                except ValueError as error:
                    status = str(error)
        elif status == "sortie produite":
            status = "sortie absente malgré code 0"
        log_body = (ROOT / "grami" / f"{label}.log").read_text()
        match = re.search(r"(\d+)\s+maximum resident set size", log_body)
        return result, {"statut": status, "secondes_mur": elapsed,
                        "rss_octets": int(match[1]) if match else None,
                        "seuil_mni": threshold, "taille_rdf_filtree_apres_fouille": [1, 5],
                        "argv": argv, **statistics}


def archive_projection(name, source, meta):
    prefix = ROOT / "grami" / f"{name}-{meta['mode']}"
    (prefix.with_suffix(".lg.gz")).write_bytes(gzip.compress(source.encode(), mtime=0))
    (prefix.with_suffix(".termes.json.gz")).write_bytes(
        gzip.compress(json.dumps(meta, ensure_ascii=False, sort_keys=True).encode(), mtime=0))


def recorded_run(classes, name, source, meta, threshold, records, decoded):
    key = f"{name}-{meta['mode']}-s{threshold}"
    result, record = run(classes, name, source, meta, threshold)
    records[key] = record
    decoded[key] = [[[x.n3() for x in t] for t in pattern] for pattern in sorted(result)]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("classes", type=Path)
    args = parser.parse_args()
    classes = args.classes.resolve()
    records, decoded = {}, {}
    graphs = {name: graph_for(name) for name in CASES}
    for name, graph in graphs.items():
        for mode in ("direct", "incidence"):
            source, meta = encode(graph, mode)
            assert set(decode(source, meta)) == set(graph)
            (ROOT / "grami" / f"{name}-{mode}.lg").write_text(source)
            save(ROOT / "grami" / f"{name}-{mode}.termes.json", meta)
            result, report = run(classes, name, source, meta, 1)
            key = f"{name}-{mode}-s1"
            records[key] = {**report, "motif_attendu_present": canonical(motif(CASES[name]))[0] in result}
            decoded[key] = [[[x.n3() for x in t] for t in pattern] for pattern in sorted(result)]
    for name, graph in load_inputs():
        if name not in {"org", "nobel-small", "nobel"}:
            continue
        mode = "incidence"
        source, meta = encode(graph, mode)
        assert set(decode(source, meta)) == set(graph)
        archive_projection(name, source, meta)
        save(ROOT / "grami" / f"{name}-projection.json", {k: v for k, v in meta.items()
                                                          if k not in {"termes", "predicats", "sommets_rdf_actifs", "types_ecartes"}})
        for threshold in (5, 2, 1):
            key = f"{name}-{mode}-s{threshold}"
            if name == "nobel" and records.get("nobel-small-incidence-s5", {}).get("statut") != "sortie produite":
                records[key] = {"statut": "non exécuté, seuil 5 hors budget sur l’extrait", "seuil_mni": threshold}
                continue
            recorded_run(classes, name, source, meta, threshold, records, decoded)
        if name == "org":
            source, meta = encode(graph)
            assert meta["paires_paralleles"] == meta["boucles"] == 0
            archive_projection(name, source, meta)
            for threshold in (5, 2, 1):
                recorded_run(classes, name, source, meta, threshold, records, decoded)
    save(ROOT / "grami/executions.json", records)
    save(ROOT / "grami/motifs.json", decoded)


if __name__ == "__main__":
    main()
