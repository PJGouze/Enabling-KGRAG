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

- [27 November 2026 through 12-C](docs/checkpoints/2026-11-27.md) covers 119 tests and the formal workflow from templates through graph-scoped instances, answers and proofs.
- [26 November 2026 through experiment 11](docs/checkpoints/2026-11-26.md) records four archived graphs, pattern discovery, the explorer and 16 structural plans.
- [Historical Nobel pilot](essai-08-macos-nobel/reconstruction-nobel/COMPTE-RENDU.md) documents the reference reconstruction experiments.

## Next research stages

Experiment **12-D — Canonical Question Verbalisation** is next. Linguistic validation, textual entailment, independent semantic parsing, full integration of template quotas into the Dataset Composer, and final KGQA dataset export are scheduled for later work. The integrated pipeline currently produces formal instances. Experimental RevOnt generations are recorded separately as baseline observations.
