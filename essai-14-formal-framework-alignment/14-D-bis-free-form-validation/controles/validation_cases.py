"""Reserved question cases and local evaluation of the archived adversarial suite."""
import json
from pathlib import Path

from rdflib import Graph, Literal, Namespace, RDF, RDFS, Variable

from enabling_kgrag import load_kg
from enabling_kgrag.patterns.model import Pattern
from enabling_kgrag.templates import Template
from enabling_kgrag.templates.reference import instantiate_reference
from enabling_kgrag.verbalisation.controlled_language import CONDITIONAL_HEAD, CONDITIONAL_TAIL, HEADS, TAIL
from enabling_kgrag.verbalisation.free_form import assess
from enabling_kgrag.verbalisation.lexicon import Lexicon
from enabling_kgrag.verbalisation.pipeline import prepare, validate

PRIOR = next(Path(__file__).resolve().parents[2].glob("14-D-verbalisation-*"))


def fixture():
    e = Namespace("urn:14d:")
    graph = Graph()
    graph.add((e.assignment, e.hasMember, e.alice))
    graph.add((e.assignment, e.hasRole, e.director))
    graph.add((e.assignment, e.hasDepartment, e.research))
    graph.add((e.assignment, RDF.type, e.Membership))
    graph.add((e.assignment, RDF.type, e.Record))
    graph.add((e.alice, RDFS.label, Literal("Alice Founder")))
    graph.add((e.research, RDFS.label, Literal("Research Hub")))
    graph.add((e.instanceOne, RDFS.label, Literal("Alex")))
    graph.add((e.instanceTwo, RDFS.label, Literal("Alex")))
    kg = load_kg(graph)
    m, member, role, department = map(Variable, ("m", "member", "role", "department"))
    motif = Pattern(((m, e.hasMember, member), (m, e.hasRole, role), (m, e.hasDepartment, department)),
                    ((m, RDF.type, e.Membership),))
    template = Template(motif, (member, role), (department,), (m,), type_provenance=("fixture",))
    reference = instantiate_reference(kg, template, {department: e.research})
    lexicon = Lexicon(kg.graph)
    frame, lexical, expected, context = prepare(template, reference, lexicon)
    return frame, lexical, expected, context, reference, lexicon


def evaluate(model=None, *, seed=14):
    inputs = fixture()
    prior = json.loads((PRIOR / "outputs/adversarial.json").read_text())
    known = prior[0]["question"]
    projected = CONDITIONAL_HEAD + known[len(HEADS[0]):].replace(TAIL, CONDITIONAL_TAIL, 1)
    held_out = [
        ("alternate_projection", projected, True, "accept"),
        ("wrong_parameter", projected.replace('"Research Hub"', '"Unknown Department"'), False, "reject"),
        ("swapped_columns", projected.replace("item C and item D", "item D and item C", 1), False, "reject"),
        ("existential_claim", projected[:-1] + ", where at least one exists?", False, "reject"),
        ("unsupported_valid_paraphrase",
         "For a Membership with has department equal to Research Hub, what are its has member "
         "and has role values, in that order?", True, "undetermined"),
    ]
    outputs = {"14-D": [], "held_out_14-D-bis": []}
    for split, cases in (
        ("14-D", [(r["case"], r["question"], r["valid"], r["validation"]["decision"]) for r in prior]),
        ("held_out_14-D-bis", held_out),
    ):
        for name, question, valid, disposition in cases:
            baseline = validate(question, *inputs)
            assert baseline["decision"] == disposition, (name, baseline)
            model_result = assess(question, *inputs, model, seed=seed) if model else None
            outputs[split].append({"case": name, "question": question, "valid": valid,
                                   "baseline": baseline, "model": model_result})
    return outputs
