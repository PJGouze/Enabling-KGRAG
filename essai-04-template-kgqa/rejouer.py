"""Instancie le template et archive la question et les liaisons vérifiées."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

import rdflib
from rdflib import Graph, URIRef
from rdflib.compare import to_canonical_graph
from rdflib.namespace import RDFS

from answers import check_controls, make_answers, term_json

ROOT = Path(__file__).resolve().parent
GRAPH_PATH = Path("essai-02-queryfy-local/upstream/org.ttl")
REFERENCE_SHA256 = "011030d318ee20e5b98be3c6c4a95f8ddd8219f91d6e6008f37d03cb2f936297"


def write_json(path, item):
    path.write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def instantiate(template, variables, uris):
    projection = " ".join("?" + name for name in template["projection"])
    terms = " ".join(uri.n3() for uri in uris.values())
    return "\n".join([
        *template["prefixes"],
        f"SELECT {projection} WHERE {{",
        f"  VALUES ({' '.join(variables)}) {{ ({terms}) }}",
        *("  " + line for line in template["motif"]),
        "}",
        f"ORDER BY {projection}",
        "",
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cas", type=Path, help="Paramètres JSON du cas à rejouer")
    args = parser.parse_args()
    template = json.loads((ROOT / "template.json").read_text(encoding="utf-8"))
    bindings = json.loads(args.cas.read_text(encoding="utf-8"))
    graph_bytes = (ROOT.parent / GRAPH_PATH).read_bytes()
    graph = to_canonical_graph(Graph().parse(data=graph_bytes, format="turtle"))
    fingerprint = sha256(graph_bytes).hexdigest()
    if fingerprint != REFERENCE_SHA256 or len(graph) != 71:
        raise ValueError(f"Graphe différent de la référence : {fingerprint}, {len(graph)} triplets")

    uris, labels, variables = {}, {}, []
    for name, parameter in template["parametres"].items():
        binding = bindings[name]
        if binding["type"] != parameter["type"]:
            raise ValueError(f"Type RDF incorrect pour {name}")
        uri = URIRef(binding["value"])
        if ":" not in uri:
            raise ValueError(f"URI absolue requise pour {name}")
        uri.n3()
        if next(graph.predicate_objects(uri), None) is None:
            raise ValueError(f"Ressource absente du graphe pour {name}")
        label = min(graph.objects(uri, RDFS.label), key=lambda term: term.n3(), default=None)
        labels[name] = str(label) if label is not None else binding["libelle_si_absent"]
        uris[name] = uri
        variables.append("?" + parameter["variable"])

    query = instantiate(template, variables, uris)
    query_path = args.cas.with_suffix(".rq")
    if query_path.exists():
        archived_query = query_path.read_text(encoding="utf-8")
        if archived_query != query:
            raise ValueError("La requête archivée diffère du template instancié")
        query = archived_query
    result = graph.query(query)
    rows = list(result)
    targets = sorted({row.personne for row in rows})
    expected = bindings.get("cible_attendue")
    if not targets or (expected is not None and targets != [URIRef(expected)]):
        raise ValueError(f"Cible inattendue : {targets}")
    answers = make_answers(graph, rows, uris["rôle"], uris["département"])

    control_role = URIRef("https://abc.def/ghi/researcher")
    control_department = URIRef("https://abc.def/ghi/researchDep")
    control_query = instantiate(
        template, variables, {"rôle": control_role, "département": control_department}
    )
    multiple = make_answers(graph, graph.query(control_query), control_role, control_department)
    controls = check_controls(answers, multiple)

    record = {
        "question": template["question"].format(**labels),
        "parametres": {name: bindings[name] for name in uris},
        "graphe": {
            "chemin": GRAPH_PATH.as_posix(),
            "sha256": fingerprint,
            "triplets": len(graph),
            "rdflib": rdflib.__version__,
        },
        "resultat_sparql": json.loads(result.serialize(format="json")),
    }
    dataset = {
        "question": record["question"],
        "graphe": record["graphe"],
        "entites_cibles": [term_json(target) for target in targets],
        "Answers": answers,
        "controles": controls,
    }
    query_path.write_text(query, encoding="utf-8")
    write_json(args.cas.with_suffix(".resultat.json"), record)
    write_json(args.cas.with_suffix(".dataset.json"), dataset)


if __name__ == "__main__":
    main()
