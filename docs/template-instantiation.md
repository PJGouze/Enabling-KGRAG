# Template instantiation, answers and evidence

12-C consumes the [12-A template contract](question-templates.md) and [12-B catalogues](question-role-assignment.md) using local RDF terms.

## Satisfiable parameter assignments

For T = (P, A, I, Z, C), let W be the complete bindings whose grounded triples are in G and whose guards hold. Theta is the set of projections of W onto I. Every recorded tuple comes from a full binding. A Cartesian product of independent variable images could violate a join.

Formal capacity counts distinct RDF tuples in Theta. It counts neither answers nor witnesses. A global template has capacity one as soon as a witness exists, zero after an exhausted search without witnesses, and unknown otherwise. A global template can have exact formal capacity while its answer set remains incomplete.

Portable capacity requires a supported query, parameters that preserve RDF identity through SPARQL binding, and a complete, nonempty answer set consisting entirely of portable terms. Mixed answer sets remain intact and are ineligible. Blank nodes can occur in internal parameters, answers or evidence. An existential blank node does not prevent a portable instance. Its identity is scoped by the graph fingerprint. The engine never rewrites blank nodes into portable terms.

Counts expose a numeric value only when exact. A positive observed lower bound remains informative when traversal stops. A lower bound of zero does not establish emptiness. An internal-only guard makes portable capacity zero under this compiler, even when formal capacity is positive.

## Queries and proof groups

Discovery reuses Matcher, RDF instantiation and the package's existing RDF guards. It retains projected tuples and observed answers. A second independently bounded search uses the selected parameter terms in the triple indexes. Guards remain internal. The 12-A compiler emits the answer SELECT and a proof SELECT over the same BGP and concrete VALUES row. It preserves the historical operator boundary.

For compatible tuples, once internal search is exhaustive, the engine executes the answer projection in RDFLib and replays the proof query through the historical engine. It compares answer multiplicities, complete bindings and grounded proof subgraphs. Empty results for observed tuples are diagnosed. If the bound search stops early, the instance retains observed results and marks SPARQL replay unknown. RDFLib has no dependable internal time or memory cutoff for joins. A LIMIT on the output would not supply one.

One answer can have multiple bindings. Several bindings can reference one proof index in the same answer group. The counters distinguish answer rows, distinct RDF answers, full bindings, distinct proofs and the number of triples in their union. Individual proofs are kept separately. Their independence or logical minimality is outside this validation.

## Instance identity and exchange

The identifier depends on the template ID, graph fingerprint and role-constrained canonical form with bound parameter terms. An automorphism can exchange two parameter variables. Symmetric tuples can share an ID while remaining separate records with their original assignments. Capacity reports separate raw tuples and the symmetry quotient. This defines structural identity, with no general query-equivalence claim. Datasets preserve numeric lexical forms, datatypes and language tags. Case differences in language tags follow RDF term identity.

The [Draft 2020-12 schema](../src/enabling_kgrag/templates/instance.schema.json) records exact terms, answers, proof groups, provenance, statuses and optional SPARQL projections. Its proof indexes are local to each answer group. The contract is an intermediate formal artifact.

## Bounded execution and sampling

Discovery has branch and binding limits. Its tuple limit stops on the first additional distinct tuple. The per-tuple proof search has independent branch and binding limits. Retention limits cap templates, instances per template, total instances, evidence bindings per instance, and serialized instance NDJSON bytes. A proof retention limit can leave exact calculated counts with an incomplete evidence export. Capacity summaries are separate from the byte-limited instance payload. A wall-time option applies to the internal matcher only. Explicit batches of template IDs support progressive processing. There is no cursor for resuming a partially executed match.

Deterministic selection uses canonical RDF term order. Seeded selection draws distinct observed tuples without replacement. Its population is complete when discovery exhausts. On a prefix it inherits the traversal bias. Sampling full bindings instead would weight a tuple by its witness multiplicity.

## Worked example and API

Archived ORG Membership yields Charles for Chief Research Officer and Research Department under one membership. The relational proof has three triples. Explicitly selecting the Membership type adds a fourth. The negative graph separates the roles across memberships, yielding no response to that specific tuple while retaining other satisfiable tuples.

~~~python
from enabling_kgrag import load_kg
from enabling_kgrag.templates.catalogue import TemplateCatalogue
from enabling_kgrag.templates.instantiation import InstantiationConfig, instantiate_catalogue

kg = load_kg("essai-02-queryfy-local/upstream/org.ttl")
templates = TemplateCatalogue.load(
    "essai-12-competency-questions/12-B-role-assignment/controles/"
    "org-exhaustive_bounded-references.json.gz"
)
for result in instantiate_catalogue(kg, templates, config=InstantiationConfig(max_templates=2)):
    print(result["formal"], result["portable"])
~~~

The API also exposes discover_parameters, instantiate_parameter and instantiate_template. Passing emit_limit=0 measures capacity without emitting instances. The instance_model module provides single-document loading and saving. The local module CLI writes instance and capacity NDJSON.

## Dataset Composer

Future quota allocation needs capacity observations indexed by template, motif, graph and portable profile, together with count completeness and the orientation distribution. Exhaustive deficits can support redistribution. Incomplete observations require an explicit unknown or lower-bound status. Shared instance IDs should be deduplicated before redistributing quota across provenances. This experiment leaves the sixteen plans and their schema intact. Formal capacity does not guarantee surface questions.

## Multivariable instance exchange (14-A)

A 0.2.0 instance stores ordered `answer_variables` and an `answers` array of
RDF-term tuples. Each entry in `evidence_by_answer` uses that same tuple shape
and retains binding and witness counts. `answer_cardinality` counts distinct
tuples, while `answer_rows_before_deduplication` counts complete bindings in
the observed search. `distinct_evidence_count` counts distinct witness graphs.
Search and retention limits remain independently visible.

The existing instantiation CLI accepts 0.1.0 and 0.2.0 template catalogues.
`answer_columns(record)` and `answer_terms(answer)` give Python consumers a
uniform column/tuple view, including one-column records. Canonical verbalisation
reports multivariable inputs as `unsupported`. The intrinsic evaluator adds
`adaptations.answer_tuple_profile_v1` for tuple counts and checks exported
witnesses against all answer positions. The historical scalar M04 definition is
unchanged.

Multicolumn instance identities preserve the declared answer positions when
canonicalizing bound inputs. An automorphism that transposes the projected
columns cannot merge two bindings for a fixed serialized template.

## Exhaustive reference records (14-B)

Use `enabling-kgrag reference --kg GRAPH --template TEMPLATE --job JOB --output FILE`
to materialize one reference, or `enabling-kgrag negatives` with the same options
to run finite substitutions. A reference job supplies a `parameters` map and
optional `budget` object. A negative job supplies a `parents` array of parameter
maps and optional `policy`, `universe`, and `budget` objects. Terms use the
existing JSON RDF term representation. For example, a global reference job can
be `{"parameters": {}, "budget": {"max_retained_bindings": 0}}`. Set `--measure`
to include timing and process peak RSS.

The Python entry points are `templates.reference.instantiate_reference` and
`templates.negatives.generate_negatives`. Legacy instance generation and schemas
remain available. The separate 0.3.0 schema represents every answer as an ordered
tuple, including one-column answers. It carries snapshot-scoped Ga, a bounded
diagnostic witness index, separate completeness fields and stop reasons, and an
independent RDFLib verification result. `answer_graph.triple_count` and
`answer_graph.exhaustive` are available to Explorer consumers without changing
Composer quotas. A record is eligible as an exhaustive reference only when
`reference_complete` is true.

The initial negative policy substitutes observed RDF terms compatible with their
individual roles. Search then verifies the joint contract. The report distinguishes
all dispositions and qualifies capacity against the finite configured universe.
A historical record containing retained witnesses cannot be upgraded to an
exhaustive reference without replay against its source.
