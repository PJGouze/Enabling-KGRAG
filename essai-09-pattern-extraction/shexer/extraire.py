"""Extraction native à partir des seules instances et mesure par processus."""
import argparse
import json
import resource
import sys
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[1]
NOBEL = PROJECT / "essai-08-macos-nobel/nobel"
INPUTS = {
    "org": (PROJECT / "essai-02-queryfy-local/upstream/org.ttl", "turtle", 71,
            "011030d318ee20e5b98be3c6c4a95f8ddd8219f91d6e6008f37d03cb2f936297"),
    "org-negatif": (PROJECT / "essai-05-q2forge/org-jointure-negative.ttl", "turtle", 75,
                    "1eb439b495de31d19be5ca5860aca40ed993c6806b4763183649e0a2c92be6c2"),
    "nobel-small": (NOBEL / "extraits/nobel-small.nt", "nt", 3997,
                    "0a655318c7ef8a0f4441f4a9dd5bbf11392059cfa122d82eeb992a46837c0ea0"),
    "nobel": (NOBEL / "sources/nobel.nt", "nt", 43881,
              "65318db066dcb0ce62094679f064102b3eff9149fcf98ba93614543a6685b5d5"),
}
THRESHOLDS = (0.25, 0.50, 0.75, 1.00)


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def check(name):
    path, fmt, count, digest = INPUTS[name]
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Empreinte inattendue : {path}")
    return path, fmt, count


def run(name, threshold, inverse):
    from shexer.consts import SHACL_TURTLE
    from shexer.shaper import AbstractProfileSerializer, Shaper
    from shexer.io.uml.uml_serializer import UMLSerializer

    path, fmt, _ = check(name)
    folder = ROOT / "formes" / f"{name}-{threshold:.2f}"
    if inverse:
        folder = folder.with_name(folder.name + "-inverse")
    folder.mkdir(exist_ok=True)
    start = perf_counter()
    shaper = Shaper(graph_file_input=str(path), input_format=fmt, all_classes_mode=True,
                    inverse_paths=inverse, all_instances_are_compliant_mode=False,
                    infer_numeric_types_for_untyped_literals=False, generate_annotations=True)
    shaper.shex_graph(output_file=str(folder / "formes.shex"), acceptance_threshold=threshold)
    extraction = perf_counter() - start
    shaper.shex_graph(output_file=str(folder / "formes.ttl"), output_format=SHACL_TURTLE,
                      acceptance_threshold=threshold)
    profile_error = None
    try:
        shaper.profile_graph(output_file=str(folder / "profil.txt"))
    except TypeError as error:
        profile_error = str(error)
        AbstractProfileSerializer(shaper._profile).write_profile_to_file(str(folder / "profil.txt"))
    if threshold == 0.25 and not inverse and name != "org-negatif":
        destination = ROOT / "visualisations" / f"{name}.puml"
        with patch.object(UMLSerializer, "_init_server_connection", return_value=None), patch.object(
            UMLSerializer, "_send_diagram_to_server", lambda serializer: serializer._diagram.encode()
        ):
            shaper.shex_graph(to_uml_path=str(destination), acceptance_threshold=threshold)
    if name == "org" and threshold == 0.25 and not inverse:
        mapping = (ROOT / "formes/groupe-org.smap").read_text()
        group = Shaper(graph_file_input=str(path), input_format=fmt, shape_map_raw=mapping)
        group.shex_graph(output_file=str(ROOT / "formes/groupe-org.shex"), acceptance_threshold=threshold)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    save(folder / "mesures.json", {"graphe": name, "seuil": threshold, "inverse": inverse,
                                 "secondes_extraction_et_shex": extraction,
                                 "secondes_avec_shacl_et_profil": perf_counter() - start,
                                 "erreur_api_profil": profile_error, "pic_rss_octets": rss if sys.platform == "darwin" else 1024 * rss})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graphe", choices=INPUTS)
    parser.add_argument("seuil", type=float, choices=THRESHOLDS)
    parser.add_argument("--inverse", action="store_true")
    args = parser.parse_args()
    run(args.graphe, args.seuil, args.inverse)
