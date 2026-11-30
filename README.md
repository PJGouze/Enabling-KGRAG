# Enabling-KGRAG

Enabling-KGRAG builds and evaluates formal RDF query templates for evidence-grounded KGQA. A template can be instantiated against a local graph to obtain distinct RDF answers and the concrete bindings and subgraphs that support them.

## Implemented pipeline

- **Instance-grounded RDF pattern discovery** combines oriented Characteristic Sets and bounded multi-center composition over Turtle or N-Triples.
- **Semantic pattern catalogues** preserve structural and semantic identities, observed profiles, explicit constraints and witnesses. [Catalogue contract](docs/catalogue.md)
- **Visual pattern exploration** offers local Streamlit and Cytoscape.js browsing, inspection and support checks. [Semantic Pattern Explorer](docs/explorer.md)
- **Controlled structural sampling** uses reproducible selections, weights and structural quotas in the Dataset Composer. [Sampling and Composer](docs/sampling.md)
- **Formal question templates and SPARQL compilation** model answer, parameter and existential roles, distinguish canonical orientations and produce separate answer and evidence projections. [Template model](docs/question-templates.md)
- **Automatic role assignment** enumerates canonical orientations under deterministic budgets and offers exhaustive_bounded, anchored and ranked policies. [Role assignment](docs/question-role-assignment.md)
- **Template instantiation** discovers correlated RDF parameter tuples, measures formal and portable capacity, deduplicates answers, and groups reconstructed evidence by exact RDF answer. [Instantiation and evidence](docs/template-instantiation.md)

- **Benchmark evaluation** reports formal KGQA metrics with explicit completeness and denominators. [Evaluation engine and schema](docs/benchmark-evaluation.md)
- **Capacity-aware composition** uses observed family capacity and remaining exploration budgets in the API, CLI and visual Composer. [Composer documentation](docs/sampling.md#capacity-aware-formal-benchmark-composition)
- **Canonical verbalisation** creates deterministic English question candidates from formal contracts and local labels, with traceable frames and explicit abstentions. [Verbalisation documentation](docs/canonical-verbalisation.md)

## Installation and local use

Use Python **3.12.3**, Poetry **2.5.2**, and the locked RDFLib **7.6.0** environment.

~~~sh
poetry env use /path/to/python3.12
poetry check --lock
poetry install
poetry run enabling-kgrag --help
poetry run python -m enabling_kgrag.templates.instantiate_cli --help
~~~

Install with the optional explorer group for the graphical interface and JSON Schema replay. The historical inference-locale group is separate from the formal pipeline.

~~~sh
poetry install --with explorer
poetry run enabling-kgrag explore \
  --kg essai-02-queryfy-local/upstream/org.ttl \
  --catalogue essai-09-pattern-extraction/integration/catalogues/org.json.gz
~~~

## Validated checkpoints

- [30 November 2026 through 12-D](docs/checkpoints/2026-11-30.md) covers 136 distinct tests, benchmark evaluation, paired sensitivity experiments, capacity-aware composition and the canonical verbalisation pilot.
- [27 November 2026 through 12-C](docs/checkpoints/2026-11-27.md) covers 119 tests and the formal workflow from templates through graph-scoped instances, answers and proofs.
- [26 November 2026 through experiment 11](docs/checkpoints/2026-11-26.md) records four archived graphs, pattern discovery, the explorer and 16 structural plans.
- [Historical Nobel pilot](essai-08-macos-nobel/reconstruction-nobel/COMPTE-RENDU.md) documents the reference reconstruction experiments.

## Next research stages

The question candidates await independent human assessment of naturalness and semantic fidelity. Paraphrasing, textual entailment, semantic parsing and validated KGQA dataset release remain outside this checkpoint.
