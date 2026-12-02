# Structural sampling and generation plans

The Dataset Composer allocates structural quotas for a prospective KGQA dataset. Question generation requires templates, parameter binding rules and question validation. Those stages have yet to establish a capacity.

## Units

| Unit | Identity and use |
| --- | --- |
| Primary topology family | One catalogue classification per motif, based on the relation graph. The catalogue stores tags independently of the primary family. |
| Canonical topology | `topology_id` identifies a canonical topology with directed relation structure. |
| Relational motif | `structural_pattern_id` identifies the canonical relation triples with RDF predicates, constants and shared variables. Each selection entry occupies one slot at this level. |
| Semantic motif | `semantic_pattern_id` incorporates effective type triples and term guards. Observed profiles describe evidence. |
| Rooted motif | A semantic motif with a distinguished variable or root orbit. Catalogue alternatives live in `possible_roots`. |
| RDF instantiation | One complete assignment to the variables in the effective BGP, with a grounded witness. Two assignments can produce the same set of RDF triples. |
| Question template | A future specification of the form, answer and parameters of a competency question. |
| Template parameterization | A future assignment of values to a particular template's parameters. |
| Validated question | A future generated item that has passed question and answer validation. |

A center count is the number of distinct terms assigned to a designated root. A binding count is the number of distinct complete variable assignments. A proof count is the number of distinct sets of grounded triples. The question fields `known_capacity`, `capacity_lower_bound`, `feasible_quota` and `unfulfilled_quota` remain null in version 0.1.0. `generated` is zero. `templates` is empty and reserved for a subsequent schema version.

Family and canonical topology use the archived catalogue labels and identities. Arc count uses relation edges. Variable count uses all effective graph variables. Predicate and observed class strata use exact sorted sets, so a motif contributes once to an axis. Local file IRIs appearing in predicate or class strata use digest labels in portable plans. Effective constraints use the SHA-256 of the sorted-key JSON of the recorded types and guards. Booleans detect self-loops, multiple relation arcs on the same ordered node pair, directed cycles, and cycles in the undirected projection. The projection coalesces parallel and reciprocal arcs and retains self-loops. These graph features have no inherent interpretation as cognitive difficulty or hop count.

## Weights and quotas

| Strategy | Rule |
| --- | --- |
| `uniform` | Each selected motif receives weight one. Rounding proceeds by the chosen stratum, then by motif within each stratum. |
| `family-balanced` | Every nonempty selected family receives equal mass, shared equally by its selected motifs. |
| `catalogue-proportional` | Each family receives mass proportional to its count of selected motifs. The complete selection represents frequency in the catalogue. |
| `support` | Each motif receives weight from a single exact support measure. Rounding proceeds by the chosen stratum, then by motif. |
| `custom` | Family weights determine group mass. Motif weights determine the relative shares within each family. Missing entries default to one. Zero family mass suppresses the family. A family whose motif weights sum to zero contributes zero mass. |

The family-based strategies round by primary family first. The plan also aggregates those allocations by the chosen reporting axis. Each allocation stage uses Hamilton's largest remainder method with exact arithmetic. It first assigns floors, then allocates the remaining units by descending remainder, breaking ties by lexical key order. Normalized weights and requested shares use JSON strings encoding exact rational numbers. A positive target requires positive total mass. A zero target permits an empty selection and yields zero quotas. Custom weights must be finite and nonnegative.

Exact supports can come from the catalogue or an explicit recount observation. Center recounts use the lexically first rooted identity, with the first member of that root orbit stored by the catalogue. The plan records the representative root with its measurement. BGP and proof recounts use the whole semantic motif. An unknown, partial or failed support blocks a support-weighted allocation unless explicit exclusion is enabled. Exclusions are listed in the plan. A verified witness or partial binding count remains a lower bound. Users can recount with the matching local graph, choose explicit exclusion, or select another strategy.

## RDF sampling

`sample_instantiations(kg, catalogue, identifier, config)` verifies the KG fingerprint and walks the effective BGP using the local matcher with term guards. Stable graph term ordering precedes sampling. The sample is drawn without replacement from the retained distinct complete bindings. If the traversal exhausts the search, the draw is uniform over those bindings. If the state, binding or time limit truncates traversal, the draw is uniform over the retained prefix, which can favor early terms and their join partners. The output includes visited states, termination cause, distinct binding and proof counts in the examined population, and explicit witnesses. Blank node labels refer to the canonical loaded graph. Seed and operation caps support cross-process replay. A wall time limit can change the size of the retained prefix. Sorting an adjacency list may allocate memory proportional to its size and can delay a wall time check.

## Nobel tutorial

Run from the repository root with Python 3.12.3 and the locked package. The experiment's B configuration uses a 1,000-unit target and equal family weights. Set up the optional graphical dependencies with `poetry install --with explorer`.

```bash
poetry run enabling-kgrag sample \
  --catalogue essai-09-pattern-extraction/integration/catalogues/nobel.json.gz \
  --selection essai-11-dataset-composer/selections/nobel.json \
  --config essai-11-dataset-composer/configurations/nobel-B.json \
  --output /tmp/nobel-plan.json

cmp /tmp/nobel-plan.json essai-11-dataset-composer/plans/nobel-B.json

poetry run enabling-kgrag explore \
  --kg essai-08-macos-nobel/nobel/sources/nobel.nt \
  --catalogue essai-09-pattern-extraction/integration/catalogues/nobel.json.gz
```

Open **Dataset Composer**, upload the plan and click **Import JSON**. Compare the measured catalogue and selected distributions with the requested shares and integer allocations. Use **Compare by** to switch between family, size in relation arcs and the configured stratum. **Inspect** opens an individual motif. To add a family or any filtered result set, use **Select all matches** in the catalogue. **Remove all matches** removes only the current result set.

Use `sample --catalogue … --plan … --output …` to replay any exported plan. Add `--kg … --pattern <selected-id> --instances …` to produce a separate RDF evidence file. A plan represents prospective allocation, so its sampling-performed flag is false. The evidence file carries the actual truncation status even when the RDF draw was initiated through the same CLI command.

The Python API lives in `enabling_kgrag.sampling`. Use `make_selection`, `build_plan`, `validate_plan`, `save_plan` and `load_plan` for portable plans. The schema is bundled as `enabling_kgrag/sampling/schema.json`. Semantic validation rebuilds the plan, including its catalogue identity, exact quotas and all aggregates. The catalogue identity hashes the document with source paths and parser warnings omitted from KG and ontology metadata. The older selection format verifies engine, KG and membership because it carries no catalogue fingerprint. New selections and plans carry both fingerprints.

## Capacity-aware formal benchmark composition

The formal composer runs alongside the structural generation-plan workflow. It keeps historical plans readable and uses a separate versioned objectives document. It takes a frozen motif catalogue, a matching template catalogue and the local RDF snapshot.

```sh
poetry run enabling-kgrag compose \
  --kg graph.ttl --catalogue patterns.json.gz --templates templates.json.gz \
  --config capacity-objectives.json --output composition-report.json
```

Use `--oracle` to freeze a common coverage universe and `--reference` to override the default motif-catalogue family distribution. The optional inputs follow the [evaluation annotation contract](benchmark-evaluation.md). The Python entry point is `enabling_kgrag.sampling.capacity_composer.compose`. The report records selected IDs, the admitted pool, traversal observations, remaining budgets and the evaluation report.

The objectives JSON has `schema_version: "0.1.0"`, an integer `target`, rational `family_weights`, an integer `seed`, a `policy` of `deficit` or `unguided`, and a `budget` object. Budget fields are `templates`, `tuples`, `instances_per_template`, `discovery_states`, `evidence_states`, `evidence_bindings` and `export_bytes`. The template and export budgets are shared across a run. Export bytes count retained raw instance payloads before admission. Search and tuple limits apply to individual traversals. RDFLib replay has variable cost outside the internal search budgets.

In Dataset Composer, select motifs first. **Generation objectives** displays requested quotas based on family weights. Ranked orientations are prepared under separate per-family limits over the selected motifs. **Capacity assessment** displays observations after exploration, including zero-solution traversals and rejected candidates. Exact capacities apply to the recorded finite template scope. A family missing from that scope has unknown capacity. **Benchmark evaluation** shows the target, selected and admitted distributions and opens each metric with its denominator and limits. Download the objectives and template scope to reproduce the UI run through the CLI.

The deficit scheduler ranks remaining work by relative unmet quota divided by one plus the number of prior family traversals. It applies the same admission checks as unguided exploration. Prioritize quotas when selecting from the admitted pool, then fill any spare slots from the same seeded random order. The selected distribution and exact or bounded capacity are reported separately. See the [Nobel experiment](../essai-12-C-bis-benchmark-evaluation/C-capacity-aware-composer/COMPTE-RENDU.md) for the paired comparison and the catalogue-prefix diagnostic.

## Verified multidimensional composition (14-C)

In Dataset Composer, open **Verified multidimensional composition**, discover
orientations for the selected motifs, choose template IDs and profile them.
The panel shows each template's formal, portable and independently verified
counts and the exact or bounded Ga and answer-cardinality histograms. A
positive-only profile uses an empty configuration. To include a finite
negative policy, add a `negative_policy` object and optionally set
`profile.negative_strategy` to `"joint_guided"`.

Use `enabling-kgrag profile-capacity --kg GRAPH --templates TEMPLATES --template ID
--config JOB --output POPULATION` for the same profiling API. Repeat
`--template` to select more orientations. The job accepts `profile`,
`discovery`, `reference` and `negative_policy` objects. Profile and selection
budgets are explicit. A closed report covers the selected templates and the
declared negative parent cohorts, where requested.

For allocation, use `enabling-kgrag compose-verified --population POPULATION
--config OBJECTIVES --output REPORT` or the objectives editor in the panel.
For example, the following requests two negative instances out of eight
formal instances, with three future formulations per selected instance.

```json
{
  "target": 8,
  "formulations_per_instance": 3,
  "ga_upper_bounds": [8, 24],
  "distributions": [
    {
      "name": "answerability",
      "buckets": [
        {"id": "negative", "where": {"answerability": "verified_negative"}, "count": 2}
      ]
    }
  ]
}
```

Selectors can combine `family_id`, `directed_topology_id`,
`undirected_topology_id`, `semantic_pattern_id`, `template_id`, `ga_bin`,
`answerability` and integer `answer_arity`. Ga labels for the example are
`0`, `1-8`, `9-24` and `25+`. Several distributions can be imposed
together. Disjoint groups may use rational weights for Hamilton rounding.
The report carries available and realized shares, deficits, coverage, TV
where defined, and separate linguistic counters. Set `--measure` for timing
and peak RSS. If an adjustment is proposed, pass `--approval` with a
JSON object containing its `proposal_id` and a nonempty `reason`.
The original request and approved adjustment are both retained.
