"""Vérifie une sortie JSON contenant Answers et imprime son verdict."""
import argparse
import json
from pathlib import Path

from answers import check_extraction


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("sortie", type=Path)
    args = parser.parse_args()
    reference = json.loads(args.reference.read_text(encoding="utf-8"))["Answers"]
    try:
        candidate = json.loads(args.sortie.read_text(encoding="utf-8"))["Answers"]
        check_extraction(reference, candidate)
    except (KeyError, TypeError, ValueError) as exc:
        print(json.dumps({"verdict": "rejeté", "motif": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps({"verdict": "accepté"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
