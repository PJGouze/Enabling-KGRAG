# Dataset schema and interchange

Version 1.0.0 represents a record `(q, Eq, Ea, Ga, Gq)`. `Eq` maps parameter roles to RDF terms. `Ea` is a set of correlated tuples with position labels in `metadata.answer_columns`. `Ga` is the exhaustive evidence set. Missing `Gq` selects the full snapshot setting. An explicit `Gq: []` represents an empty supplied graph. The generator produces nonempty contexts for verified negatives. The import representation can express an explicit empty graph.

An RDF term has `kind` and `value`, with optional `datatype` or `language` on literals. A blank node identifier denotes the pair `(snapshot, value)`. Blank nodes from different snapshots remain distinct. The JSON Schema describes individual records and the Python validator additionally checks unique IDs and triples, tuple arity, completeness, evaluation field separation, evidence inclusion and distractor provenance when present.

Supervision metadata carries the frozen reference digest, formal template and instance IDs, motif and topology identities, ordered answer variables, portable SPARQL if available, lexical alias dictionary, semantic validation dispositions, related positive parents, context sampling provenance and the source snapshot identity. Verified negatives have empty Ea and Ga with exact completeness. Incomplete references appear in an exclusion archive. Language accepted automatically has `human_validated: false`.

## RDF vocabulary

The namespace is `urn:enabling-kgrag:dataset:v1:`. The dataset resource has role `Supervision` or `Evaluation` and `member` links to records. Records use the same fields as JSON. `Eq`, `Ea`, `Ga` and `Gq` link to collections of member rows. Row `position` is a parameter role for Eq or a zero-based integer for other collections. RDF container membership properties `rdf:_1`, `rdf:_2` and so on preserve column order. Each term descriptor has type `iri`, `literal` or `bnode` and `rdf:value`. IRIs are URI values. Lexical text is plain text, with `datatype` or `language` as separate properties to preserve lexical form even when RDFLib would normalize a native typed literal. Blank-node descriptors carry `snapshot`. Empty collections still have a collection link. Metadata uses an `rdf:JSON` literal. This is an RDF record vocabulary. A consumer reconstructs each KG graph by decoding its triple collection.

## Replay

Run from the repository root with the existing environment.

```bash
study=essai-14-formal-framework-alignment/14-E-contexts-export-and-splitting
PYTHONPATH=src .venv/bin/python "$study/controles/test_dataset.py" -v
PYTHONHASHSEED=0 PYTHONPATH=src .venv/bin/python "$study/controles/study.py" --output /tmp/14e-local
PYTHONPATH=src .venv/bin/python -m enabling_kgrag.cli dataset-validate \
  /tmp/14e-local/dataset/evaluation.nt --format nt --evaluation
```

For a single-snapshot bundle, save a JSON array with one `{template, reference, report}` object per formal instance. Use the template document, exact reference and accepted-question report. Optional `report.related_parents` lists additional verified positive parent IDs available from negative-generation provenance. The config has `contexts` (`sizes`, `weights`, `depth`, `min_distractor_fraction`, `seed`), `formats` (any of `json`, `jsonl`, `nt`) and an optional `split` argument object for `partition`. Omit `sizes` to omit Gq. Omit `split` to export the population without partitions.

```bash
PYTHONPATH=src .venv/bin/python -m enabling_kgrag.cli dataset-build \
  --kg source.nt --job job.json --config config.json --output /tmp/dataset-bundle
```

The Python entry point `enabling_kgrag.dataset.compose(kg, job, configuration)` returns file bytes and a split report. Dataset Composer accepts the same job with its loaded KG and presents equivalent controls. The experimental multi-snapshot driver can take `--reports path/to/controlled-replay.json --nobel-full path/to/nobel.nt` once an accepted 14-D bis replay and the original snapshot are available. Generated exports in `dataset/` are ignored by Git and kept local.

To repeat regression checks, run the replay driver with a compatible Poetry executable on PATH and an existing PyYAML package directory in `AUDIT_YAML_PATH`. The current run used the installed Q2Forge backend package path for YAML and JSON Schema.

```bash
backend="$PWD/essai-05-q2forge/.venv-backend/lib/python3.12/site-packages"
AUDIT_YAML_PATH="$backend" PYTHONPATH="$PWD/src:$backend" \
  .venv/bin/python "$study/controles/replay_prior.py"
PYTHONPATH=src .venv/bin/python \
  essai-14-formal-framework-alignment/14-D-bis-free-form-validation/controles/test_free_form.py -v
```
