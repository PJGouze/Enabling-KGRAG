"""Contrôles RDF, similarité MiniLM et recherche BigCQ bornée."""
import argparse
import ast
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "adaptateur"))
from preparer import BASE, GRAPHS, ROOT, save

PAIRS = [
    ("B-ORG", "C-ORG-branche"), ("B-ORG", "C-ORG-jointure"),
    ("B-ORG", "B-ORG-role"), ("B-N-YC", "C-N-categorie"),
    ("B-N-YC", "C-N-annee"), ("C-N-alias-1037", "C-N-alias-247"),
]
# Paires diagnostiques rédigées à la main, indépendantes des sorties du T5.
MANUAL = [
    ("Which member is Chief Research Officer in the Research Department under the same membership?",
     "Which member is in the Research Department?"),
    ("Which member is Chief Research Officer in the Research Department under the same membership?",
     "Which member is in the Research Department and is Chief Research Officer under a separate membership?"),
    ("Who was a Nobel laureate in Chemistry in 2014?", "Who was a Nobel laureate in 2014?"),
    ("Who was a Nobel laureate in Chemistry in 2014?", "Who was a Nobel laureate in Chemistry?"),
]


def upstream_functions(path, names, scope):
    body = [node for node in ast.parse(path.read_text()).body
            if isinstance(node, ast.FunctionDef) and node.name in names]
    if {node.name for node in body} != set(names):
        raise ValueError("Fonctions RevOnt introuvables")
    exec(compile(ast.Module(body=body, type_ignores=[]), str(path), "exec"), scope)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("minilm", type=Path)
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    from rdflib import Graph
    from rdflib.plugins.sparql import prepareQuery
    import torch
    import torch.nn.functional as functional
    from transformers import AutoModel, AutoTokenizer

    cases = {c["id"]: c for c in json.loads((BASE / "entrees/cas.json").read_text())}
    outputs = {r["id"]: r["question_brute"] for r in
               json.loads((BASE / "sorties/brutes.json").read_text())["generations"]}
    org = Graph().parse(ROOT / GRAPHS["org-negatif"])
    conjunction = list(org.query(cases["B-ORG"]["requete_verification"]))
    split = list(org.query(cases["C-ORG-jointure"]["requete_verification"]))
    assert len(conjunction) == 0 and len(split) == 1
    torch.set_num_threads(2)
    scope = dict(torch=torch, F=functional,
                 TOKENIZER=AutoTokenizer.from_pretrained(args.minilm, local_files_only=True),
                 MODEL=AutoModel.from_pretrained(args.minilm, local_files_only=True).eval())
    upstream_functions(args.upstream / "Scripts/functions.py", ["mean_pooling", "sentenceEmbedding"], scope)
    embed = scope["sentenceEmbedding"]

    def comparison(a, b):
        rows = embed([a, b])
        return dict(textes=[a, b], identiques=a == b, cosinus=round(float(rows[0] @ rows[1]), 6))

    source = args.upstream / "Data/BigCQ_dataset/query_templates_to_cq_template_mappings"
    scope = {"torch": torch}
    upstream_functions(args.upstream / "Scripts/questionMapping.py", ["finding_cloests_query"], scope)
    corpus = []
    for i in (1, 2, 3):
        path = source / f"query_to_cqs_{i}.json"
        item = json.loads(path.read_text())
        corpus.append(dict(Vectors=embed(item["cqs"]), query=item["query"]))
    raw = outputs["B-N04"]
    text = raw.removeprefix("<pad> question: ").removesuffix("</s>")
    selected = scope["finding_cloests_query"](embed(text), corpus)
    error = None
    try:
        query = prepareQuery(selected, initNs=dict(rdfs="http://www.w3.org/2000/01/rdf-schema#",
                                                  owl="http://www.w3.org/2002/07/owl#",
                                                  rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"))
        rows = list(Graph().parse(ROOT / GRAPHS["nobel-small"]).query(query))
        nb = len(rows)
        bindings = [{key: value.n3() for key, value in row.asdict().items()} for row in rows]
    except Exception as exc:
        error, nb, bindings = str(exc), None, None
    save(BASE / "controles/resultats.json", dict(
        org_negatif=dict(liaisons_meme_affectation=len(conjunction), liaisons_affectations_distinctes=len(split)),
        modele_minilm=args.minilm.name,
        comparaison_sorties=[dict(paire=[a, b], **comparison(outputs[a], outputs[b])) for a, b in PAIRS],
        comparaison_paires_manuelles=[comparison(a, b) for a, b in MANUAL],
        bigcq=dict(taille_catalogue=len(list(source.glob("*.json"))), indices=[1, 2, 3],
                   question=text, question_brute=raw, template=selected, resultats_nobel=nb, liaisons_nobel=bindings, erreur=error),
    ))


if __name__ == "__main__":
    main()
