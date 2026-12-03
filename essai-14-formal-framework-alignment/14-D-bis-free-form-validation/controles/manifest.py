"""Write the version matrix and content fingerprints for the local record."""
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import subprocess

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
PREVIOUS = next(HERE.parent.glob("14-D-verbalisation-*"))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def hashes(paths):
    return {str(path.relative_to(ROOT)): sha256(path.read_bytes()).hexdigest() for path in sorted(paths)}


def main():
    matrix = json.loads((PREVIOUS / "IMPLEMENTATION-MATRIX-v5.json").read_text())
    updates = {
        "F9.06": ("semantic.py; lexicon.py",
                   "Versioned namespace qualifier resolves the sampled Nobel category ambiguity.",
                   "78/78 revalidated on three snapshots. Nobel-full remains blocked."),
        "F9.07": ("pipeline.py; free_form.py",
                   "Model payload contains public labels and semantic obligations. Parser receives question only.",
                   "Payload boundary test passes. Alias patterns correlate with answerability in this population."),
        "F10.02": ("backends.py; free_form.py",
                   "Direct and controlled-to-free paraphrase arms use a common budget and local inventory.",
                   "Model comparison blocked by unavailable Ollama endpoint."),
        "F10.03": ("controlled_language.py; free_form.py",
                   "Two directional model judgments and a separate experimental disposition.",
                   "Deterministic controls replayed. Model calibration and human agreement remain open."),
        "F10.04": ("controlled_language.py; free_form.py",
                   "Structured question-only model parse with public RDF resolution and a bounded fragment.",
                   "Independent-parser contract tests pass. No empirical model accuracy available."),
        "F10.05": ("semantic.py; free_form.py",
                   "Canonical contract identity and bounded equivalence consume structured model output.",
                   "Synthetic extra-type control rejects a model proposal despite positive entailment votes."),
        "F10.08": ("pipeline.py; free_form.py",
                   "Controlled release gate preserved and model votes recorded experimentally.",
                   "156 automatically accepted formulations on available snapshots. Free-form calibration is pending."),
        "F10.10": ("review.py",
                   "Blinded 210-row annotation worksheet and coordinator key prepared.",
                   "No human judgments collected."),
    }
    source = ROOT / "src/enabling_kgrag/verbalisation"
    for row in matrix:
        identifier = row["Requirement ID"]
        if identifier in updates:
            files, implementation, gap = updates[identifier]
            row["Source location"] = "; ".join(str((source / file).relative_to(ROOT)) for file in files.split("; "))
            row["Test evidence"] = "14-D bis resultats.json, outputs/validator-cases.json, outputs/validation-tests.log"
            row["Gap"] = implementation + " " + gap
    write(HERE / "IMPLEMENTATION-MATRIX-v6.json", matrix)

    results = json.loads((HERE / "resultats.json").read_text())
    inputs = [
        PREVIOUS / "IMPLEMENTATION-MATRIX-v5.json",
        PREVIOUS / "controles/experiment.py",
        PREVIOUS / "outputs/adversarial.json",
        PREVIOUS / "outputs/study.json.gz",
        PREVIOUS / "outputs/study-ollama.json.gz",
        next(HERE.parent.glob("14-A-*/outputs/instances.jsonl")),
        next(HERE.parent.glob("14-C-*/outputs/study.json.gz")),
        ROOT / "docs/FORMAL-FRAMEWORK.md",
        ROOT / "essai-12-competency-questions/12-A-template-model/templates/year-category.json",
    ]
    inputs.extend(ROOT / f["path"] for f in results["fixtures"].values()
                  if f["status"] == "replayed" and (ROOT / f["path"]).is_relative_to(ROOT))
    deliverables = [p for p in HERE.rglob("*")
                    if p.is_file() and p.name != "manifest.json" and "__pycache__" not in p.parts]
    write(HERE / "manifest.json", {
        "schema_version": "1.0.0",
        "experiment": "14-D-bis",
        "base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "environment": {"python": platform.python_version(), "rdflib": version("rdflib"),
                        "platform": platform.system()},
        "configuration": results["configuration"],
        "models": results["model_statuses"],
        "fixtures": results["fixtures"],
        "controls": json.loads((HERE / "outputs/regression-summary.json").read_text()),
        "input_sha256": hashes(inputs),
        "code_sha256": hashes(source.glob("*.py")),
        "deliverable_sha256": hashes(deliverables),
    })


if __name__ == "__main__":
    main()
