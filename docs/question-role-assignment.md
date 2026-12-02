# Automatic question role assignment

12-B enumerates formal question templates from discovered RDF motifs. The template contract and identity remain those of [12-A](question-templates.md). A generated template carries exact RDF terms and constraints, with one answer variable, a chosen subset of parameters, and the remaining variables as existentials. Wording is deferred.

## Assignment space and symmetry

For a pattern with `n > 0` variables, there are `n × 2^(n−1)` raw assignments. Choose one answer variable and independently place each remaining variable in the parameter set or the existential set. For ground patterns the count is zero. The parameter cap and the global-template switch further restrict the eligible space. Enumeration visits the eligible space in increasing number of parameters, then by canonical variable order, then by parameter combination in that order. Each candidate retains all relational arcs, type triples, guards, constants and shared variables. The 12-A role-colored identifier eliminates automorphic duplicates, and the number of equivalent examined routes is recorded.

When traversal is complete, the canonical assignment set is invariant under alpha-renaming and triple permutation. With a cutoff, the result is defined for a fixed source document and configuration. Symmetric variables may have multiple equally valid canonical mappings. Their source representatives or evidence annotations can differ under renaming. The implementation does not promise invariance of the sampled evidence or the budgeted result under arbitrary relabeling of source variables. Stable input and configuration produce byte-identical gzip catalogues across hash seeds.

## Profiles and candidate validity

The source pattern supplies in-degree, out-degree and distinct neighbors. The position labels are local structural descriptors. A variable with two or more distinct neighbors is called central, one neighbor is terminal, and no distinct neighbor is isolated or a loop. Parallel arcs count toward degrees. Explicit type restrictions come from the motif. Witness bindings supply observed node kinds, lexical forms, datatypes and languages. An archived variable profile supplies observed types and labels only when its term matches a recorded witness value. No class is inferred from a predicate name.

All these term-level observations have sample coverage. Source support status is recorded separately. Even an exact support count does not make a single archived witness representative of all bindings. Missing profiles remain unknown. A blank node is graph-local, and an orientation with a blank node in a sampled answer remains formally valid. A formal parameter may take an IRI or literal and may also be bound to a graph-local blank node for internal validation. Such a blank node has no portable binding through the 12-A compiler. Sampling mixed kinds or seeing a single portable term establishes possibility in the observed sample. It does not guarantee portability for other bindings. A separate flag records when one witness supplies IRI/literal values jointly for every parameter. This is a term-kind observation. Full serialization is checked in the feasibility test.

Formal validation and compilation compatibility are independent of heuristic score. Invalid contracts and unsupported SPARQL compilation are reported. Internal-only guards retain their explicit provenance. Source type constraints remain in place. Adding types for an experiment calls the same enumerator with an explicitly enriched pattern and type provenance. Sampled types are never promoted.

## Policies and ranking

- `exhaustive_bounded` keeps compatible candidates in template-ID order up to the selection limits. It uses no topological preference. The name refers to exploration within the eligible space and budgets.
- `anchored` requires at least one sampled, potentially portable and lexicalizable parameter. A nonempty literal lexical form or an archived nonempty IRI label qualifies. Global, unobserved and unlabeled options may therefore be omitted by this policy, with diagnostics in the source registry. Other parameter variables can still be graph-local or unobserved.
- `ranked` takes the highest weighted scores before applying the global cap. Scores break ties by template ID. The components are observed portable parameter proportion, observed lexical parameter proportion, observed answer portability, parameter economy `1/(1+|I|)`, and the terminal-answer indicator. Default weights are 3, 3, 2, 1 and 1. Means use available observations and expose their denominators. Missing values contribute to neither side of the weighted mean. If no weighted component is available, the score stays null. Global candidates lack both parameter-observation components, which can give them a strong ranking under these weights.

Available weights and component values are archived for ranked retained candidates, with the full assignments and scores also available in the small raw controls. If several automorphic routes reach a compatible template, a qualifying anchored route or a better-scored ranked route supplies the representative. Route references and their source provenance are retained for final templates. Rankings are structural and lexical preferences. They have no validated relationship to natural-language question quality.

## API and catalogue

```python
from enabling_kgrag import Catalogue
from enabling_kgrag.templates.catalogue import TemplateCatalogue, generate_template_catalogue
from enabling_kgrag.templates.role_assignment import RoleConfig

source = Catalogue.load("essai-09-pattern-extraction/integration/catalogues/org.json.gz")
config = RoleConfig(policy="ranked", max_parameters=2, include_global=False)
catalogue = generate_template_catalogue(source, ["str-8ff4dea1f109124ae10b8271"], config, raw=True)
catalogue.export("templates.json.gz")
saved = TemplateCatalogue.load("templates.json.gz")
```

Use `enumerate_orientations` directly for an in-memory motif or the CLI for a stored source catalogue. The catalogue embeds versioned 12-A template documents and references shared variable profiles by source route. The KG and the source catalogue carry separate SHA-256 identities. The [Draft 2020-12 schema](../src/enabling_kgrag/templates/catalogue.schema.json) resolves its 12-A schema reference through a local registry during validation. A compatibility flag describes whether the unbound contract can be compiled. The graph-dependent feasibility result is separate.

## Deterministic limits and results

The assignment, motif, per-motif selection, parameter and catalogue limits are separate. Source records are traversed by structural and semantic ID. The whole input portfolio is used for the raw and eligible denominators. Only processed sources contribute observed candidates. All compatible route summaries are bounded by the assignment budget. Candidates are materialized as full template documents only after the per-motif and catalogue caps. Per-source decision counts describe the processed sources, while final distributions count retained canonical templates once under their representative source. Per-source route counts can include the same retained template under several sources. There is no wall-clock cutoff.

The experiment covered ORG, negative ORG, Nobel-small and Nobel, with 185, 234, 4,201 and 4,260 catalogued patterns respectively. The targeted runs reached all eight distinct expected relational orientations with the unfiltered policies. The anchored policy missed ORG's department orientation because its two parameter variables had no sampled lexical anchor. On the four input catalogues the main budget examined 4,096 assignments each. The ranked run favored global templates on Nobel, with 216 of 320 retained, compared with 32 of 320 under ID ordering. This result describes the weights and the examined prefix. It does not establish a better or worse verbalization policy.

A local feasibility check compiled three retained, parameterized templates per graph and policy from archived witness parameters. Direct RDFLib answers and full binding multiplicities agreed with the historical reconstruction for all 36 checks. The experiment did not enumerate the space of possible parameter tuples. Proof bindings are kept separate from distinct answers and future question counts.

[Run configuration and results](../essai-12-competency-questions/12-B-role-assignment/COMPTE-RENDU.md)

## Enumerate multivariable orientations

Use `enabling-kgrag templates --multivariable` or
`RoleConfig(multivariable=True)` with the `exhaustive_bounded` policy. With
(n) variables there are (3^n-2^n) raw role assignments before filtering and
deduplication. The default CLI retains the historical one-answer mode. Pass
`--witness-types-kg PATH` to also propose one typed variant per eligible
relational motif from explicit class statements verified in its first archived
binding on the matching snapshot. Both forms share relational topology IDs.
Typed variants use the same motif and assignment budgets.

The 0.2.0 catalogue presents examined canonical orientations, including ones
excluded from export by limits or compilation status. `--raw` also reports
individual assignment routes. The catalogue reports theoretical, budget-eligible,
examined and exported counts. Parameter, assignment, motif and export limits
remain explicit. The Explorer offers the same enumeration from **Question
orientations** in the Pattern Inspector. Portability observations are about
sampled bindings, and linguistic status starts at `not_evaluated`.
