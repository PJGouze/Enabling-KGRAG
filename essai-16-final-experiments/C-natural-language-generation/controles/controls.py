"""Small authored semantic challenge set. No model or historical regeneration."""
from rdflib import Graph, Literal, Namespace, RDF, RDFS, Variable

from enabling_kgrag import load_kg
from enabling_kgrag.patterns.model import Guard, Pattern
from enabling_kgrag.templates import Template
from enabling_kgrag.templates.reference import instantiate_reference
from enabling_kgrag.verbalisation.controlled_language import render
from enabling_kgrag.verbalisation.lexicon import Lexicon
from enabling_kgrag.verbalisation.pipeline import prepare, validate

E = Namespace("urn:16c:")


def fixture(*, negative=False, opaque=False, literal_unit=False, cycle=False):
    m, member, responsibility, unit, office = map(Variable, ("m", "member", "role", "unit", "office"))
    graph = Graph()
    unit_value = Literal("Research Hub", lang="en") if literal_unit else E.res
    for row in (
        (E.record, E.hasMember, E.alice), (E.record, E.hasRole, Literal("Editor", lang="en")),
        (E.record, E.hasUnit, unit_value), (E.record, E.hasOffice, E.admin), (E.record, RDF.type, E.Assignment),
        (E.other, E.hasUnit, E.admin), (E.other, E.hasOffice, E.res),
        (E.res, RDFS.label, Literal("Research Hub")), (E.admin, RDFS.label, Literal("Administrative Office")),
        (E.alias, RDFS.label, Literal("award reference aabbccddee")),
    ):
        graph.add(row)
    site = Variable("site")
    extra = ((m, E.hasSite, site), (member, E.locatedAt, office)) if cycle else ()
    if cycle:
        graph.add((E.record, E.hasSite, E.campus))
        graph.add((E.alice, E.locatedAt, E.admin))
    kg = load_kg(graph)
    motif = Pattern(((m, E.hasMember, member), (m, E.hasRole, responsibility), (m, E.hasUnit, unit),
                     (m, E.hasOffice, office), *extra), ((m, RDF.type, E.Assignment),),
                    (Guard(responsibility, "language", "en"),))
    columns = (member, responsibility, site) if cycle else (member, responsibility)
    template = Template(motif, columns, (unit, office), (m,),
                        type_provenance=("fixture",), guard_provenance=("fixture",))
    ref = instantiate_reference(kg, template, {unit: E.alias if opaque else E.admin if negative else unit_value,
                                              office: E.res if negative else E.admin})
    assert ref["answerability"] == ("verified_negative" if negative or opaque else "positive")
    lexicon = Lexicon(kg.graph)
    frame, lexical, expected, context = prepare(template, ref, lexicon)
    return frame, lexical, expected, context, ref, lexicon


def new_cases():
    import re
    pos = fixture()
    neg = fixture(negative=True)
    opaque = fixture(opaque=True)
    literal = fixture(literal_unit=True)
    ternary_negative = fixture(negative=True, cycle=True)
    ternary = fixture(cycle=True)
    literal_question = render(*literal[:2])
    good = render(*pos[:2])
    answer, second = pos[0]["answer_variables"]
    parameter = next(o["variable"] for o in pos[0]["obligations"] if o["kind"] == "parameter")
    exist = pos[0]["existential_variables"][0]
    head = f"{answer} and {second}"
    template_roles = good.replace(head, f"{parameter} and {second}", 1)
    scope_roles = re.sub(rf'{parameter} is the value ', f'{exist} is the value ', good)
    swapped = good.replace('"Research Hub"', '"X-placeholder"').replace(
        '"Administrative Office"', '"Research Hub"').replace('"X-placeholder"', '"Administrative Office"')
    missed_guard = re.sub(r'; [^;]* satisfies RDF condition "[^"]+"', "", good)
    changed_guard = good.replace("language:en", "language:fr")
    cases = [
        ("anchored_pair_valid", good, True, pos),
        ("parameter_to_answer", template_roles, False, pos),
        ("parameter_to_existential", scope_roles, False, pos),
        ("swap_bound_parameter_values", swapped, False, pos),
        ("guard_omission", missed_guard, False, pos),
        ("literal_language_change", changed_guard, False, pos),
        ("free_valid",
         "For each Assignment in the Research Hub and the Administrative Office, "
         "who is its member, and what is that same assignment's English-language role value, in that order?", True, pos),
        ("free_wrong_attachment",
         "For each Assignment in the Research Hub and the Administrative Office, "
         "who is its member, and what is another assignment's English-language role value, in that order?", False, pos),
        ("free_ambiguous_attachment",
         "For an Assignment in the Research Hub and the Administrative Office, who is its member and what is its role?",
         None, pos),
        ("negative_faithful", render(*neg[:2]), True, neg),
        ("negative_existence_claim", render(*neg[:2])[:-1] + ", where at least one exists?", False, neg),
        ("opaque_alias_negative_faithful", render(*opaque[:2]), True, opaque),
        ("literal_anchor_faithful", literal_question, True, literal),
        ("literal_anchor_language_changed", literal_question.replace("@en", "@fr"), False, literal),
        ("ternary_cycle_negative_faithful", render(*ternary_negative[:2]), True, ternary_negative),
        ("ternary_cycle_drop_third_column", render(*ternary[:2]).replace(
            " and " + ternary[0]["answer_variables"][2] + " satisfy", " satisfy", 1), False, ternary),
    ]
    assert missed_guard != good and changed_guard != good and template_roles != good and scope_roles != good
    return cases


def evaluate():
    return [{"case": name, "question": text, "expected_valid": expected, "baseline": validate(text, *inputs)}
            for name, text, expected, inputs in new_cases()]
