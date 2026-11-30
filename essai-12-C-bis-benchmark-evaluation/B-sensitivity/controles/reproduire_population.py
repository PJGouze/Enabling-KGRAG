"""Regenerate development and control pools without replacing archived inputs."""

import gzip
import json
import sys

import population


def verify(path, value):
    encoded = (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
    if path.suffix == ".gz":
        encoded = gzip.compress(encoded, mtime=0)
    assert encoded == path.read_bytes(), f"Replayed artefact differs: {path.name}"


if __name__ == "__main__":
    population.dump = verify
    for graph in sys.argv[1:] or ("nobel-small", "org", "org-negatif"):
        population.generate(graph)
        print(graph, "population, capacities, configuration and metadata byte-identical", flush=True)
