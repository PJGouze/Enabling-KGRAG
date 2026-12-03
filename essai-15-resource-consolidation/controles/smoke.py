"""Small synthetic RDF-to-evaluation replay for an installed distribution."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from rdflib import URIRef
from enabling_kgrag import load_kg, extract_patterns
from enabling_kgrag.dataset import evaluation_inputs, loads
from enabling_kgrag.evaluation.kgqa import model_input, score
from enabling_kgrag.evaluation.kgqa_baselines import NeighborhoodBaseline
from enabling_kgrag.templates import Template
from enabling_kgrag.templates.catalogue import generate_template_catalogue
from enabling_kgrag.templates.reference import instantiate_reference
from enabling_kgrag.templates.role_assignment import RoleConfig
from enabling_kgrag.verbalisation.backends import ControlledBackend
from enabling_kgrag.verbalisation.lexicon import Lexicon
from enabling_kgrag.verbalisation.pipeline import run_instance

FIXTURE = """@prefix ex: <https://example.org/kgrag-smoke/> .
ex:alice ex:visits ex:library .
ex:bob ex:visits ex:museum .
ex:library ex:locatedIn ex:town .
ex:museum ex:locatedIn ex:town .
ex:absent ex:note "Unrelated anchor." .
"""


class BoundaryBackend(ControlledBackend):
    def generate(self, payload, **options):
        assert set(payload) == {"frame", "lexical_context", "diagnostics"}
        assert not {"answers", "answer_graph", "instance_id", "answerability", "graph_fingerprint"} & payload["frame"].keys()
        return super().generate(payload, **options)


def main():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        graph_path = root / "source.ttl"
        graph_path.write_text(FIXTURE)
        kg = load_kg(graph_path)
        catalogue = extract_patterns(kg)
        templates = generate_template_catalogue(catalogue, config=RoleConfig(multivariable=True, max_parameters=1))
        vocabulary = Lexicon(kg.graph)
        job = []
        for entry in templates.document["templates"]:
            template = Template.from_document(entry["template"])
            if len(template.parameter_variables) != 1 or len(template.triples) != 1:
                continue
            variable, = template.parameter_variables
            for name in ("alice", "absent"):
                source = URIRef("https://example.org/kgrag-smoke/" + name)
                ref = instantiate_reference(kg, template, {variable: source})
                frozen = json.dumps(ref, sort_keys=True)
                report = run_instance(template, ref, vocabulary, BoundaryBackend())
                assert json.dumps(ref, sort_keys=True) == frozen
                job.append({"template": template.to_document(), "reference": ref, "report": report})
            if job[0]["reference"]["answerability"] == "positive":
                break
            job.clear()
        if len(job) != 2:
            raise ValueError("Fixture generation failed")
        for name, value in (("job.json", job), ("config.json", {"contexts": {"sizes": [3, 4]}})):
            (root / name).write_text(json.dumps(value))
        output = root / "bundle"
        cli = [sys.executable, "-I", "-m", "enabling_kgrag.cli"]
        subprocess.run([*cli, "dataset-build", "--kg", str(graph_path), "--job", str(root / "job.json"),
                        "--config", str(root / "config.json"), "--output", str(output)], check=True)
        subprocess.run([*cli, "dataset-validate", str(output / "evaluation.nt"), "--format", "nt",
                        "--evaluation"], check=True, stdout=subprocess.DEVNULL)
        refs = loads((output / "supervision.jsonl").read_bytes(), "jsonl")
        blind = loads((output / "evaluation.jsonl").read_bytes(), "jsonl", evaluation=True)
        assert blind == evaluation_inputs(refs) and len(blind) == 8
        baseline = NeighborhoodBaseline()
        scores = []
        for ref, row in zip(refs, blind, strict=True):
            inp = model_input(row, kg.graph)
            assert set(vars(inp)) == {"question", "parameters", "graph"}
            predicted = baseline.predict(inp)
            scores.append(score(ref, predicted, inp.graph))
        assert all(r["exact_match"] for r in scores)
        print(json.dumps({"catalogue_patterns": len(catalogue.document["patterns"]),
                          "templates_discovered": len(templates.document["templates"]),
                          "positive_instances": 1, "verified_negative_instances": 1,
                          "exported_records": len(blind), "formats": ["json", "jsonl", "nt"],
                          "exact_evaluations": sum(r["exact_match"] for r in scores)}))


if __name__ == "__main__":
    main()
