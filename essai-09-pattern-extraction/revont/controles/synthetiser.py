"""Assemble les observations, les diagnostics préliminaires et les mesures."""
import json
import statistics
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((BASE / path).read_text())


def main():
    annotations = read("controles/annotations.json")
    initial = read("sorties/brutes.json")
    repeated = read("sorties/repetition.json")
    cases = read("entrees/cas.json")
    rows = []
    for case, output, repeat in zip(cases, initial["generations"], repeated["generations"], strict=True):
        if case["id"] != output["id"] or output["id"] != repeat["id"]:
            raise ValueError("Identifiants désalignés")
        indexes, inventions, answerability, faithful, note = annotations[case["id"]]
        expected = case["contraintes_attendues"]
        rows.append({
            **case, **output,
            "modele": initial["configuration"]["modele"],
            "revision_modele": initial["configuration"]["revision"],
            "parametres_generation": {"max_length": initial["configuration"]["max_length"],
                                      "do_sample": initial["generation_config"]["do_sample"],
                                      "num_beams": initial["generation_config"]["num_beams"],
                                      "device": initial["configuration"]["appareil"]},
            "contraintes_exprimees": [value for i, value in enumerate(expected) if i in indexes],
            "contraintes_omises_ou_ambigues": [value for i, value in enumerate(expected) if i not in indexes],
            "contraintes_inventees": inventions,
            "repondabilite": answerability,
            "structurellement_fidele": faithful,
            "diagnostic_codex": note,
            "revue_humaine_necessaire": not faithful,
            "repetition": repeat,
            "sortie_identique_au_rejeu": repeat["question_brute"] == output["question_brute"],
        })
    metrics = []
    for run in (initial, repeated):
        times = [r["temps_secondes"] for r in run["generations"]]
        metrics.append(dict(chargement_secondes=run["chargement_secondes"], pic_rss_octets=run["pic_rss_octets"],
                            generation_min=min(times), generation_mediane=statistics.median(times),
                            generation_max=max(times),
                            questions=sum(r["question_brute"] is not None for r in run["generations"]),
                            echecs=sum(r["erreur"] is not None for r in run["generations"])))
    payload = dict(
        annotations="Diagnostics Codex préliminaires, sans validation humaine indépendante.",
        mesures=metrics, sorties_identiques=sum(r["sortie_identique_au_rejeu"] for r in rows),
        structurellement_fideles=sum(r["structurellement_fidele"] for r in rows),
        revue_humaine=sum(r["revue_humaine_necessaire"] for r in rows), generations=rows,
    )
    (BASE / "resultats.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    lines = ["# Résultats par entrée", "",
             "| Cas | Question brute, sans marqueurs du tokenizer | Réponses BGP | Fidèle | Diagnostic Codex |",
             "| --- | --- | ---: | :---: | --- |"]
    for row in rows:
        raw = (row["question_brute"] or "").removeprefix("<pad> question: ").removesuffix("</s>")
        answers = len(row["reponses_reference"]) if "reponses_reference" in row else "—"
        faithful = "oui" if row["structurellement_fidele"] else "non"
        lines.append(f"| {row['id']} | {raw} | {answers} | {faithful} | {row['diagnostic_codex']} |")
    lines += ["", "Le nombre de réponses porte sur le BGP de référence. Les diagnostics portent sur la question visible et sont préliminaires."]
    (BASE / "TABLEAU.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
