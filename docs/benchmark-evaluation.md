# Benchmark evaluation

The evaluation engine describes annotated KGQA instances on one frozen RDF snapshot at a time. The scientific cards and experimental design live in the [benchmark specification](benchmark-evaluation/METRICS.md). The [evaluation report schema](../src/enabling_kgrag/evaluation/schema.json) and the [28-metric registry](../essai-12-C-bis-benchmark-evaluation/A-metrics/metric-registry.json) are versioned independently of the input archive.

## Run the evaluator

```sh
poetry run enabling-kgrag evaluate \
  --kg graph.ttl \
  --instances portfolio-a.jsonl \
  --instances portfolio-b.jsonl \
  --annotations evaluation.json \
  --capacities capacity-a.json \
  --output report.json
```

The annotation and capacity files are optional. Each `--instances` file holds one object per line. Each `--capacities` file holds a JSON array of 12-C capacity observations. The same path can be used with Python.

```python
from enabling_kgrag import load_kg
from enabling_kgrag.evaluation import evaluate, load_instances

kg = load_kg("graph.ttl")
report = evaluate(kg, load_instances("portfolio-a.jsonl"), annotations={
    "oracle": {
        "version": "catalogue-1",
        "type": "catalogue",
        "field": "template_id",
        "keys": ["template-x", "template-y"],
    },
    "eligibility_field": "accepted",
    "distribution": {
        "field": "stratum",
        "target": {"direct": "1/2", "chain": "1/2"},
        "allocated": {"direct": 50, "chain": 50},
        "capacity_by_stratum": {"chain": {"status": "exact", "value": 40}},
        "reference": {
            "id": "stress-test-v1",
            "kind": "uniform",
            "shares": {"direct": "1/2", "chain": "1/2"},
        },
    },
})
```

## Annotation contract

- Every row needs a stable `instance_id` and a `graph_fingerprint` equal to the snapshot fingerprint from `load_kg`. Duplicate records are grouped within that snapshot. One coherent representative is selected by answer, search and export completeness, exported binding count and stable lexical ordering. Divergent completeness flags remain visible in the report.
- `answer_query` supports local simple SELECT with BGP and VALUES. Supply `template_id`, `structural_pattern_id`, `topology_id` and optional `domains` for richness. Supply `gp_rooted_class` only for a class compatible with the GrailQA++ convention. `EKA-M03` abstracts relation labels and preserves direction, multiplicities, type edges, the answer root and input positions. It distinguishes constants from variables, abstracts constant identities, and is limited to eight endpoint nodes.
- Supply RDF `answers` and their completeness. The built-in exclusive type scheme is RDF term kind, including empty, mixed and unknown. For M18 supply `answer_variable`, `parameters`, and `evidence_by_answer` with per-answer counts, witnesses and binding references. Use the [12-C instance schema](../src/enabling_kgrag/templates/instance.schema.json) as the exchange convention, including graph-scoped blank node IDs. Witnesses are checked against the same RDF snapshot with a common assignment. An alternative satisfying assignment can establish joint validity.
- The M14 oracle must be frozen independently. Supported universe types are `exhaustive_oracle`, `catalogue`, `eligible_population` and `targeted_reference_contracts`. The denominator is the number of distinct declared keys. Missing item keys may yield a lower bound.
- M15 and M16 require a common stratum field and counting unit. Supply exact rational shares or decimal strings summing to one. Declare `requested_quotas` if the original quota differs from `allocated`; otherwise the allocated counts define Q. Optional `capacity_by_stratum` distinguishes exact infeasibility from unresolved deficit. Reference kinds are `uniform`, `catalogue`, `eligible_instances` and `user_workload`; keep the unknown/other labels in the same vocabulary where applicable. A workload claim requires workload observations. The evaluator reports empirical TV; uncertainty for a sampled reference belongs to its sampling analysis.
- M20 accepts `stages` with `stage`, `unit`, `entered` and mutually exclusive `dispositions`, including `pass`, `rejected` and `unresolved`. Additional disposition keys record other failures such as timeouts. Entries with `kind: "expansion"` report their parent and child counts separately. The archive adapter measures retention of observed raw tuples by template traversal.

Reports distinguish `exact`, `lower_bound`, `unknown`, `not_applicable`, `unsupported`, `incompatible` and `error`. Missing values use JSON null. Composite metric cards can contain independently qualified subresults. M18 reports the assessed-witness rate and indicates whether it describes every exported annotation. Exact search counts can coexist with a truncated export. The engine reports snapshots individually and issues no aggregate quality score.

See the [experiment report](../essai-12-C-bis-benchmark-evaluation/A-metrics/COMPTE-RENDU.md) for archived inputs, the replay commands and the remaining scientific limitations.
