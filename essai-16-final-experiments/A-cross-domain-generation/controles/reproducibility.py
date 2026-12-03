"""Compare two local generation runs, excluding measured timings and RSS."""
import argparse
import json
from pathlib import Path


def readings(root, label):
    result = json.loads((root / label / "result.json").read_bytes())
    result.pop("costs")
    result["capacity"].pop("verified_reference_cost_seconds")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("replay", type=Path)
    args = parser.parse_args()
    for label in ("nobel", "wikidata", "opencitations"):
        assert readings(args.original, label) == readings(args.replay, label), label
        manifests = sorted(p.relative_to(args.original)
                           for p in (args.original / label).glob("*/manifest.json"))
        for manifest in manifests:
            assert (args.original / manifest).read_bytes() == (args.replay / manifest).read_bytes(), manifest
        print(f"{label}: stable substantive result and {len(manifests)} byte-identical bundle manifests.")


if __name__ == "__main__":
    main()
