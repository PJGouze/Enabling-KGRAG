"""Rejoue la fonction RevOnt get_question seule, avec les poids locaux."""
import argparse
import ast
import json
import os
import resource
from pathlib import Path
from time import perf_counter

from preparer import BASE, save


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("weights", type=Path)
    parser.add_argument("--sortie", type=Path, default=BASE / "sorties/brutes.json")
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"

    import torch
    from transformers import AutoModelWithLMHead, AutoTokenizer

    cfg = json.loads((BASE / "configurations/t5.json").read_text())
    cases = json.loads((BASE / "entrees/cas.json").read_text())
    torch.set_num_threads(cfg["threads"])
    start = perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(args.weights, local_files_only=True)
    model = AutoModelWithLMHead.from_pretrained(
        args.weights, local_files_only=True, use_safetensors=True
    ).to(cfg["appareil"]).eval()
    # Force un stockage aligné pour les noyaux BLAS ARM64.
    model._apply(lambda tensor: tensor.clone())
    elapsed_load = perf_counter() - start
    source = args.upstream / "Scripts/questionGeneration.py"
    original = ast.parse(source.read_text(), filename=str(source))
    function = next(node for node in original.body
                    if isinstance(node, ast.FunctionDef) and node.name == "get_question")
    scope = {"model": model, "tokenizer": tokenizer}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(source), "exec"), scope)
    rows = []
    with torch.inference_mode():
        for case in cases:
            question = error = None
            start = perf_counter()
            try:
                question = scope["get_question"](
                    case["reponse_designee"]["texte"], case["verbalisation"], cfg["max_length"]
                )
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
            rows.append(dict(
                id=case["id"], question_brute=question, question_corrigee=None,
                temps_secondes=perf_counter() - start, erreur=error,
            ))
    save(args.sortie, dict(
        configuration=cfg, generation_config=model.generation_config.to_dict(),
        chargement_secondes=elapsed_load, pic_rss_octets=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        generations=rows,
    ))


if __name__ == "__main__":
    main()
