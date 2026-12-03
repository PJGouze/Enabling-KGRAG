# KGQA system evaluation framework

The 14-E manifest authenticates the supervision and evaluation inputs before any predictions. Their hashes are verified again after execution. The evaluator checks the public projection against the frozen supervision on its side of the boundary. Prediction inputs have exactly three fields: question, role-labelled parameters and a local RDF graph. Oracle EL uses the supplied parameters. End-to-end uses the output of the public lexical linker. The evaluator alone sees the native reference template, Ga, Ea, structural keys and answerability.

A Python adapter implements `predict(EvaluationInput)` and returns a status plus RDF answer tuples and evidence triples. The graph uses the snapshot's canonical blank-node labels. External adapters must use these same labels or explicitly align their blank nodes to the supplied graph before scoring. Blank-node identities are compared within one snapshot, and unaligned identifiers receive no credit. The reference contract is re-executed independently using RDFLib's BGP oracle against only source-valid predicted evidence. The two baseline implementations construct their own query structures.

The experiment evaluates both progressive contexts of each formulation and the full KG once per formulation. Downstream algorithms, input graphs and budgets match across EL conditions. The end-to-end linker may consult a public lexical index of the whole named snapshot. The downstream lexical baseline builds its own index exclusively from the supplied search graph and parameter terms. Mechanism B receives predicates and explicit classes from the search graph, limited to 80 each. Its SPARQL executor supports local SELECT/BGP and at most one single-row VALUES table. No network SPARQL forms, named datasets, property paths, filters, subqueries or update statements are executed. Generation is offered only for a model already in the local loopback Ollama inventory.

## Replay from the repository root

```bash
study=essai-14-formal-framework-alignment/14-F-kgqa-system-evaluation
PYTHONPATH=src .venv/bin/python "$study/controles/test_f13.py" \
  --output /tmp/14f-diagnostics.json -v
PYTHONPATH=src .venv/bin/python "$study/controles/experiment.py" \
  --output /tmp/14f-replay --ollama http://127.0.0.1:11434 --model gemma3:4b
PYTHONPATH=/usr/lib/python3/dist-packages .venv/bin/python "$study/controles/plot_metrics.py" /tmp/14f-replay
```

The model probe requires permission to access loopback in a restricted environment. Omit `--ollama` for the deterministic baseline alone. Use `--skip-full` for a context-only experiment. The frozen extended dataset is selected by default. Override with `--dataset` for a compatible 14-E bundle with a verified manifest and local source snapshots. Prediction records are local artifacts, ignored by Git. This run uses the lexical baseline without fitting or fine-tuning on dataset partitions. The frozen partition audit is archived as a descriptive check.

The prior-control driver uses the restored Nobel inputs, a compatible Poetry executable on PATH and existing backend packages for PyYAML and JSON Schema. The two Explorer checks that never invoke Streamlit are run separately with the local system Pillow installation.

```bash
backend="$PWD/essai-05-q2forge/.venv-backend/lib/python3.12/site-packages"
AUDIT_YAML_PATH="$backend" PYTHONPATH="$PWD/src:$backend" \
PATH="$HOME/.local/share/enabling-kgrag/poetry/bin:$PATH" \
  .venv/bin/python "$study/controles/replay.py"
```
