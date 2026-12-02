# Formal question templates

A question template records an explicit RDF query contract before wording. The template API lives in `enabling_kgrag.templates`. It uses the same RDFLib terms, motifs, guards and witness engine as the rest of Enabling-KGRAG. It is independent of the interface and language models.

## Definition and variable roles

Write a template as **T = (P, A, I, Z, C)**. Here P is a finite directed basic graph pattern with exact RDF predicate IRIs. The implementation keeps relational arcs and explicitly selected type triples in separate fields of `Pattern`. A is the singleton answer-variable set, I is the set of input parameters, and Z contains the remaining existential variables. Together they partition every variable in the triples and constraints. An empty I denotes a global template. Each nonempty I requires one complete assignment for evaluation. C contains additional unary guards. An explicit type statement or guard inherited from the motif is recorded at its original location with provenance, outside C.

For ORG Membership, take `?membership org:member ?person`, `?membership org:role ?role` and `?membership org:organization ?department`, plus the explicitly selected `?membership a org:Membership`. Choosing A = {`?person`}, I = {`?role`, `?department`} and Z = {`?membership`} preserves the identity of the membership across all four statements. Swapping the answer from person to role or department creates a different contract. The ORG fixtures derive these assignments manually.

A formal answer may be an IRI, a literal or a graph-local blank node. RDFLib's lexical form, datatype and language are retained in term records. Existentials may resolve to blank nodes and remain visible in the evidence projection. Blank node answers carry the `graph-local-bnode` status. Blank node parameters are usable in matching on the same loaded graph, with explicit graph-local status. The compiler refuses to write them into `VALUES`. A blank node in an abstract pattern is represented by an existential variable. Its matched value need not be blank unless an explicit `blank` guard applies.

## Effective constraints and identity

Explicit class restrictions are triple patterns with `rdf:type` and a class IRI. Type observations and lexical annotations have no formal effect. Each explicit type and guard carries a source. Patterns may also interrogate a class through an object variable in an `rdf:type` arc. The unary guards `iri`, `blank`, `literal`, `datatype` and `language` use the package's internal RDF semantics. They are outside the historical SPARQL proof fragment. A guard may target only a declared, triple-bound variable. The model rejects duplicate effective restrictions and unsupported operators.

`template_id` hashes an exact canonical form of effective triples, RDF constants, variable roles and guards. Canonicalization refines variable colors by their occurrences and role and enumerates the remaining bounded permutations. The existing canonicalizer provides the search. The template opts into a lexical tie-break for RDFLib terms that order equally but have different lexical forms, such as two integer spellings. The default catalogue identity path is preserved. Renaming variables, reordering conjunctions, changing a display root or label, changing provenance or binding a parameter leaves the template identity unchanged. Symmetric choices yield the same ID exactly when an isomorphism preserves the role-colored and guarded pattern. RDF expression equivalence and joins that happen to be redundant on a particular graph are outside this equivalence. Runtime solutions are BGP homomorphisms and may assign distinct variables the same RDF term.

The structural ID is the relation-only pattern ID. The semantic pattern ID describes the selected `Pattern`, including its own types and guards. The template ID additionally includes guards stored in C and all roles. Neither ID identifies an eventual generated KGQA record or a particular parameter assignment. Semantic obligations expose canonical references to the answer, parameters, arcs, selected types, constants, variable sharing and guards. The references are stable as a set. Symmetric occurrences do not acquire individually distinguished source identities, and the API assigns no linguistic obligation weight.

## JSON and validation

[`templates/schema.json`](../src/enabling_kgrag/templates/schema.json) is a JSON Schema Draft 2020-12 contract at version 0.1.0. It defines term records, provenance, role lists, constraints and compatibility fields. Python additionally enforces RDF position rules, absolute IRI and variable syntax, cross-list role disjointness and coverage, declared guard targets, provenance presence, constraint and triple uniqueness, and the consistency of recomputed IDs and status fields. v0.1 uses ASCII SPARQL variable names. Metadata fields contain JSON objects.

A reusable template stores static validation and compilation statuses. A source compatibility check compares directed predicates, constants, joint variable positions and inherited restrictions in a common variable namespace. The replay aligns catalogued motifs to the historical reference namespace before that check. Added effective constraints require explicit provenance. Evaluations record the graph SHA-256 separately, along with parameter terms, answers, evidence and whether a witness was found. With a bounded internal search, exhaustion without a match yields `no_solution`, while reaching a budget before finding a match yields `unknown`. A verified witness does not certify exhaustive support or responses to other parameter assignments. Linguistic feasibility is `not_evaluated`.

## Compilation and evidence

The historical evaluator accepts a plain local `SELECT` and a nonempty BGP, joins of BGPs and `VALUES` tables, and optional `ORDER BY` on variables only. A property path or syntactic blank node in a BGP, a dataset clause, expression projection, filters, union, optional joins, aggregates, subqueries, `DISTINCT`, `LIMIT`, `OFFSET` and `SERVICE` are outside this fragment. The template compiler emits plain local SELECT, RDF literals and IRIs, and at most one concrete row of `VALUES`. It checks that RDFLib parsed the expected RDF terms and rejects serialization it cannot preserve, including some literals containing raw Unicode-escape spellings under RDFLib 7.6.0.

Two query strings use the same BGP and parameter row. The answer projection includes just A. The evidence projection includes A, I and Z. `reconstruct_template` returns one answer tuple per distinct RDF result plus the complete evidence bindings and instantiated proof triples. For Nobel N03, three distinct prize-to-award links produce three proofs and one integer answer (`2014`). N04 has five relational arcs, three reference-selected type triples and three separate eight-triple proofs for the 2014 Chemistry prize. The category URI in that prize structure is `http://data.nobelprize.org/terms/Chemistry`. The tested LaureateAward structure instead uses `http://data.nobelprize.org/resource/category/Chemistry`.

## Worked example

```python
from rdflib import RDF, URIRef, Variable
from enabling_kgrag import Pattern
from enabling_kgrag.templates import Template, compile_template, reconstruct_template

m, person, role, department = map(Variable, ("m", "person", "role", "department"))
org = "http://www.w3.org/ns/org#"
pattern = Pattern(
    ((m, URIRef(org + "member"), person),
     (m, URIRef(org + "role"), role),
     (m, URIRef(org + "organization"), department)),
    ((m, RDF.type, URIRef(org + "Membership")),),
)
template = Template(pattern, (person,), (role, department), (m,),
                    type_provenance=("ORG historical reference query",))
reloaded = Template.from_document(template.to_document())
parameters = {
    role: URIRef("https://abc.def/ghi/chiefResearchOfficer"),
    department: URIRef("https://abc.def/ghi/researchDep"),
}
queries = compile_template(reloaded, parameters)
# With the archived ORG graph loaded as kg:
# evidence = reconstruct_template(kg.graph, reloaded, parameters)
```

## Deferred extensions

The Composer's plan schema 0.1.0 reserves `templates` as an empty array, and the allocation validator rebuilds that empty array. This experiment keeps all sixteen archived plans at their current version. A future version can reference external contracts by template and pattern IDs, explicitly map structural quotas to per-template quotas, and define whether a quota counts parameter bindings, answer groups or linguistic variants. It needs a versioned plan validator and an explicit migration.

Future template model extensions may include richer constraints with a corresponding executable semantics, graph-portable replacements for local blank node parameters, and a distinct identity for parameterized question instances. Automatic role assignment, language generation and linguistic validation are separate experiments.

## Multivariable contracts (14-A)

The role sets partition the variables in the motif. The answer role is nonempty
and may contain several variables. The input role may be empty. For two or more
answer variables, the model orders the columns by role-aware canonical variable
names. Automorphic columns may exchange names under an automorphism. Consumers
use the declared column list when reading each tuple.

The 0.2.0 template format uses the `tpl-v2-` identity prefix and stores the
versioned topology identifiers alongside the existing pattern identifiers. The
portable answer query has SELECT DISTINCT over all answer columns. The
independent evidence query preserves full assignments and their multiplicities.
The historical 0.1.0 template and its one-column query keep their original
serialization. See [instantiation](template-instantiation.md#multivariable-instance-exchange-14-a).
