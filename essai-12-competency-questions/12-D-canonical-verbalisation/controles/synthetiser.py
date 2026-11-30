"""Publish the pilot table and pin inputs and outputs by checksum."""

from hashlib import sha256
from importlib.metadata import version
import platform

from rejouer import HERE, ROOT, read, write


def main():
    results = read(HERE / "resultats.json")
    with (HERE / "TABLEAU.md").open("w", encoding="utf-8") as table:
        table.write("# Pilote de verbalisation canonique\n\n"
                    "| Famille | Avant | Après | Rétention | Part avant | Part après |\n"
                    "|---|---:|---:|---:|---:|---:|\n")
        for key, row in results["pilot"]["by_family"].items():
            table.write(f"| {key} | {row['before']} | {row['after']} | {row['retention']:.1%} | "
                        f"{row['share_before']:.1%} | {row['share_after']:.1%} |\n")
        table.write("\nLa colonne « Après » compte uniquement les questions produites. "
                    "Les statuts par template, orientation, cardinalité et origine figurent dans "
                    "[resultats.json](resultats.json).\n")
    sources = read(HERE / "controles/entrees.json")
    for relative, digest in sources["sha256"].items():
        assert sha256((ROOT / relative).read_bytes()).hexdigest() == digest, relative
    audit = read(HERE / "controles/audit-frames.json")
    files = [p for p in HERE.rglob("*") if p.is_file() and p.name != "manifest.json" and "__pycache__" not in p.parts]
    write(HERE / "manifest.json", {
        "schema_version": "0.1.0", "environment": {"python": platform.python_version(),
                                                   "rdflib": version("rdflib")},
        "inputs": sources, "frame_audit": audit, "linguistic_validation": "not_evaluated",
        "artifacts": {str(path.relative_to(HERE)): sha256(path.read_bytes()).hexdigest()
                      for path in sorted(files)},
    })


if __name__ == "__main__":
    main()
