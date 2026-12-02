# Canonical question verbalisation

The 12-D baseline builds one English question candidate per supported formal grounding. It uses a deterministic grammar and local RDF lexical evidence. It leaves the question field empty when a contract or lexical choice cannot be realized reliably.

## Use the CLI

```sh
poetry run enabling-kgrag verbalise \
  --kg graph.ttl --ontology vocab.rdf \
  --instances instances.jsonl --output verbalised.jsonl
```

Pass `--template template.json` repeatedly to supply native template documents. The ontology is optional and can be local Turtle, N-Triples or RDF/XML. The CLI checks the snapshot fingerprint and portable SELECT/VALUES binding. An input line may be a projected grounding or an archived instance. The file adapter projects the grounding before calling the verbalizer.

```python
from enabling_kgrag import load_kg
from enabling_kgrag.verbalisation import Grounding, Lexicon, verbalise

kg = load_kg("graph.ttl")
grounding = Grounding.from_instance(archived_instance)
result = verbalise(grounding, Lexicon(kg.graph))
```

The grounding contains the instance and template IDs, graph fingerprint, answer variable, parameter terms and optionally the compiled SELECT. Reference answer values, answer counts and proof data are outside this API. With the native template, the frame preserves guard and type provenance. Compatible archived SELECT/VALUES records provide the portable fragment. Other query forms require a native contract or receive `unsupported`.

## Lexicalization and frames

The lexicon distinguishes graph labels, ontology annotations, readable IRI-local names, RDF literal forms and formal fallback renderings. It indexes English and untagged labels, including aliases for collision detection, and preserves RDF identity. It abstains on ambiguous selected labels. Ontology annotations provide words. They add no triple constraints or entailment. Local IRI morphology and noun-role phrases are baseline linguistic heuristics.

Each frame identifies the projected variable, grounded inputs, existential variables and directed relation triples. It lists effective RDF types and guards and records each repeated variable's triple-position occurrences. Two separate existential variables may coincide unless the formal contract requires inequality. A type chosen in a template is a semantic obligation. An RDF representation guard stays explicit in the frame and blocks generation when the grammar cannot express it.

The grammar supports rooted trees with directed noun-role clauses and coordinated branches. A fixed unambiguous named resource can be repeated where a cycle reconnects to it. A cycle or parallel arc needing an unnamed repeated referent, dynamic predicates, or disconnected components can receive `unsupported`. A generated result contains a trace from obligations to construction fragments. Fragment tracking measures implementation coverage. Human judgment of the final wording is separate.

## Results and statuses

The [JSON Schema](../src/enabling_kgrag/verbalisation/schema.json) distinguishes `generated`, `ambiguous`, `insufficient_lexicalisation`, `unsupported` and `error`. A formal description uses RDF terms and conjunction syntax and remains in its own field. Generated questions carry `linguistic_validation: "not_evaluated"`. The [pilot report](../essai-12-competency-questions/12-D-canonical-verbalisation/COMPTE-RENDU.md) documents lexical attrition, the independent frame check and the two-reviewer annotation sheet. See the [scientific metrics](benchmark-evaluation/METRICS.md) for linguistic evaluation definitions.

## Verified multivariable workflow (14-D)

The historical canonical command remains available. The separate
`enabling-kgrag validate-questions` command consumes 0.3.0 references or the
`selected` entries of a verified Composer report. Pass `--kg`, `--instances`,
one or more `--template` paths, `--config` and `--output`. A template path may
contain an individual template or a template catalogue. Optional `--ontology`
adds local lexical annotations. The corresponding Python API is
`verbalisation.workflow.generate`.

The config contains a `pipeline` object with `mode`, `formulations`,
`max_attempts` and `seed`, and a `backend` object. The default backend produces
controlled English. A cached Ollama model can be selected with
`{"kind":"ollama","model":"gemma3:1b","endpoint":"http://127.0.0.1:11434"}`.
Only loopback is accepted. The adapter checks the locally listed model before
generation and never pulls it. The generator receives the answer-blind frame,
authorized lexical context and sanitized repair diagnostics.

The independent parser sees the question and a public label context.
The validator compares the reconstructed contract with the native contract
and reports canonical identity, demonstrated equivalence, semantic difference
or an indeterminate outcome. The textual obligation check is defined for the
controlled surface grammar. Free-text acceptance is deliberately conservative.

In the verified Composer panel, a formal selection exposes **Question generation
and review**. Choose automatic, semi-automatic or systematic mode. Human review
records naturalness before displaying the frame, then records fidelity and an
independent decision. A correction is revalidated and queued as a new variant.
The CLI equivalent is `review-questions`, using the same KG, instances and
templates plus a prior report and an action JSON. The action records instance
and variant IDs, reviewer and role, decision, ratings and active person-time.
