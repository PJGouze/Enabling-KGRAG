# Enabling-KGRAG

Enabling-KGRAG discovers small structural patterns in a local RDF graph and verifies concrete witnesses. The current Python package combines oriented characteristic sets and bounded composition. It can count support or reconstruct proofs for a selected pattern. RDF types, lexical labels and datatype observations stay separate from effective constraints.

## Requirements and installation

The tested configuration is CPython 3.12.3, Poetry 2.5.2 and RDFLib 7.6.0. The lock file is shared with the archived experiments. From the project checkout:

```sh
poetry env use /path/to/python3.12
poetry check --lock
poetry install
```

With the existing virtual environment and dependencies already installed, `poetry install --only-root` installs the package and command without fetching dependencies. The core imports neither Java tools nor sheXer. The optional SHACL adapter reads a local sheXer export using RDFLib.

## Reproduce a minimal example

Use the locally generated triangle fixture already in the checkout. All data processing is local.

```sh
poetry run enabling-kgrag extract \
  --kg essai-09-pattern-extraction/multicentres/controles/triangle.nt \
  --output catalogue.json
```

Each pattern has a `structural_pattern_id`. Copy one from the catalogue to inspect its graph or recalculate its support.

```sh
poetry run enabling-kgrag inspect --catalogue catalogue.json --pattern "$pattern_id" --dot motif.dot
poetry run enabling-kgrag validate --catalogue catalogue.json --pattern "$pattern_id" \
  --kg essai-09-pattern-extraction/multicentres/controles/triangle.nt --states 16000
dot -Tpng motif.dot -o motif.png
```

The last command requires Graphviz. A catalogue file ending in `.json.gz` is written and read as gzip JSON. `extract` accepts `--format turtle|nt`, `--ontology`, `--profile deterministic|09b|09c`, `--config`, `--no-composition` and `--shexer-shacl`. The validation command checks the graph fingerprint and accepts separate binding, state and time limits.

## Python API

```python
from enabling_kgrag import (
    Catalogue, ExtractionConfig, ValidationBudget, export_dot, extract_patterns,
    graph_view, load_kg, recompute_support, reconstruct_proofs, validate_witness,
    verify_sparql,
)
from enabling_kgrag.patterns.model import decode_term
from rdflib import Variable

kg = load_kg("essai-09-pattern-extraction/multicentres/controles/triangle.nt")
catalogue = extract_patterns(kg, ExtractionConfig.profile("deterministic"))
catalogue.export("catalogue.json.gz")
catalogue = Catalogue.load("catalogue.json.gz")

entry = next(p for p in catalogue.document["patterns"]
             if p["topology"]["family"] == "triangle")
identifier = entry["identifiers"]["structural_pattern_id"]
pattern = catalogue.pattern(identifier)
binding = {Variable(v): decode_term(t) for v, t in entry["evidence"][0]["binding"].items()}
assert validate_witness(kg, pattern, binding)["status"] == "verified"
stats = recompute_support(kg, pattern, ValidationBudget(states=16000))
proofs = reconstruct_proofs(kg, pattern)
assert verify_sparql(kg, pattern)["status"] == "verified"
export_dot(graph_view(pattern), "triangle.dot")
```

`load_kg` takes a file or an RDFLib `Graph`. A second `ontology` input is kept in a separate graph and never used to infer instance triples. Both paths support Turtle and N-Triples. The API copies the graph into an internal representation with canonical blank identifiers. Bindings must use terms from that internal graph or from its catalogue.

Use `Pattern(triples, types, guards, root)` to evaluate effective type or RDF guards explicitly. A pattern expression uses RDFLib variables and terms. In the current model, an anonymous motif placeholder is a variable. Blank nodes in concrete witnesses remain RDF blank nodes. See the [catalogue contract](catalogue.md) for roots, term encoding and statuses.

## Budgets and reproducibility

The default profile uses deterministic limits of operations, retained candidates and degrees. The `09b` profile disables composition. The `09c` profile enables a 10-second composition deadline and a 45-ms on-demand validation deadline. These are compatibility profiles. They reuse the numeric settings of the experiments where applicable and still use the common integration logic. A run that reaches a wall-clock deadline can retain different final candidates.

Discovery validates a witness for each motif. An exact number of distinct centers is calculated for each supported characteristic-set root. Global support for the abstract BGP starts as unknown. Recompute support on demand using the indexed bounded matcher. The historical RDFLib proof engine and the direct SPARQL check run after a preflight to limit large result sets. This preflight does not provide an independent hard timeout for RDFLib query planning. The recorded operation and result limits are distinct from elapsed time.

File parsing disables RDFLib literal normalization for the duration of the parse, then restores the prior setting. The setting is process-global in RDFLib. Package parsing calls are serialized, and code outside the package that parses concurrently should coordinate with them. An already-constructed graph is taken as supplied and cannot recover lexical forms previously normalized by its caller. Parse warnings, including ill-formed typed dates, are recorded. The fast canonicalization path handles independent blank nodes. Graphs with edges between blank nodes use RDFLib canonicalization, which can become expensive on highly symmetric graphs. Pattern canonicalization is exact within the limit of eight variables.

## Release preparation

The first wheel and source archive have been built locally. The wheel contains package code and the JSON Schema. The runtime dependencies in the lock are RDFLib 7.6.0 (BSD-3-Clause) and pyparsing 3.3.3 (MIT). Build uses Poetry Core 2.5.0. The historical reconstruction code comes from the project's experiment 05. The oriented index, composition, bounded matcher and canonicalization are adaptations of the project's experiments 09-B and 09-C. These sources require project-level rights and attribution review before release. No project license has been chosen.

sheXer, reviewed separately under Apache-2.0, and GraMi, reviewed separately under LGPL terms, are external experimental tools. Neither is distributed with the core. Review dataset permissions separately before publishing RDF sources, ontologies or artefacts that quote their contents. Preserve the original experiment manifests when preparing the Resources Track artefact. The present document describes a local prototype, with question generation, resampling and the graphical explorer reserved for later work.
