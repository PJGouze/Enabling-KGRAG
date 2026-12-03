"""Reconstruct the original Nobel-full file from the tracked lossless projection."""
from hashlib import sha256
import gzip
import json
import logging
from pathlib import Path
import sys

from enabling_kgrag import load_kg

ROOT = Path.cwd()
MULTICENTRE = ROOT / "essai-09-pattern-extraction/multicentres"
NOBEL = ROOT / "essai-08-macos-nobel/nobel"
sys.path.insert(0, str(MULTICENTRE))
from grami_io import decode

GRAPH_SHA256 = "e71af612908af612b6adee0cef9f224ee4eaeb81598ddaed3b720403ddc12e7d"


def main():
    logging.getLogger("rdflib.term").setLevel(logging.ERROR)
    manifest = json.loads((NOBEL / "manifest.json").read_bytes())["ressources"]
    expected = manifest["sources/nobel.nt"]
    projection = MULTICENTRE / "grami/nobel-incidence"
    source = gzip.decompress(projection.with_suffix(".lg.gz").read_bytes()).decode()
    metadata = json.loads(gzip.decompress(projection.with_suffix(".termes.json.gz").read_bytes()))
    graph = decode(source, metadata)
    encoded = graph.serialize(format="nt")
    payload = ("\n".join(sorted(encoded.rstrip("\n").split("\n"))) + "\n").encode()
    file_sha = sha256(payload).hexdigest()
    if (len(graph), len(payload), file_sha) != (expected["triplets"], expected["octets"], expected["sha256"]):
        raise ValueError("Reconstructed snapshot differs from the original capture")
    graph_sha = load_kg(graph).metadata["graph_sha256"]
    if graph_sha != GRAPH_SHA256:
        raise ValueError("Unexpected graph fingerprint")
    output = NOBEL / "sources/nobel.nt"
    if output.exists():
        if output.read_bytes() != payload:
            raise ValueError("Existing snapshot differs from the original")
    else:
        with output.open("xb") as file:
            file.write(payload)
    print(json.dumps({"bytes": len(payload), "triples": len(graph),
                      "file_sha256": file_sha, "graph_sha256": graph_sha}, indent=2))


if __name__ == "__main__":
    main()
