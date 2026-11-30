# Parameter–metric matrix

**Experimental map · 30 November 2026**

Rows are measurements defined in [METRICS.md](METRICS.md); columns are fully specified in [GENERATION-PARAMETERS.md](GENERATION-PARAMETERS.md). **D** means the control enters the definition, counting convention or measurement design directly. It implies no universal direction for the observed effect. **E** is a narrowly documented local example, detailed below; it has no claim to generality. **H** denotes an experimental hypothesis or interaction to test. **·** means no direct link prioritised here, with other settings fixed. D takes precedence over H and E takes precedence over D. This is a sparse study design, not a causal identification result.

| Measure | P01 graph | P02 extract | P03 roles | P04 constraints | P05 ground | P06 quota | P07 retain | P08 language | P09 filter | P10 split | P11 audit | P12 system |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| M01 Structural size and function profile | · | H | · | D | H | · | · | · | · | · | · | · |
| M02 Canonical-form richness and schema breadth | H | H | H | H | · | H | · | · | · | · | · | · |
| M03 Rooted isomorphism distribution | · | H | H | H | · | H | · | · | · | · | H | · |
| M04 Answer cardinality and answer type | H | · | H | H | H | · | H | · | · | · | · | · |
| M05 Paraphrase multiplicity | · | · | · | · | · | · | · | H | H | H | · | · |
| M06 Query commonness | H | H | · | · | H | H | · | · | · | · | · | · |
| M07 Candidate ambiguity and lexical gap | D | · | · | · | H | · | · | H | H | · | · | · |
| M08 Effective diversity | · | H | H | · | · | H | H | · | H | · | · | · |
| M09 Schema and composition novelty across partitions | H | H | H | · | · | · | · | H | · | D | · | · |
| M10 Atom and compound divergence | · | H | H | H | · | · | · | · | · | D | · | · |
| M11 Gold-answer correctness audit | H | · | · | H | H | · | · | · | H | · | H | · |
| M12 Human language quality and semantic match | · | · | H | H | · | · | · | H | H | · | H | · |
| M13 Snapshot-relative redundancy | H | H | · | H | H | · | · | · | H | · | · | · |
| M14 Formal coverage against an enumerated universe | D | H | H | H | · | H | H | · | · | · | · | · |
| M15 Quota discrepancy and absolute fulfilment | · | · | H | · | H | D | H | H | H | · | · | · |
| M16 Reference-distribution discrepancy | D | · | · | · | H | H | H | · | H | · | · | · |
| M17 Formal and portable capacity | D | · | H | E | H | · | H | · | · | · | · | · |
| M18 Witness multiplicity and joint validity | H | H | E | D | H | · | H | · | · | · | H | · |
| M19 Paraphrase-family leakage | · | · | · | · | H | · | · | H | · | D | · | · |
| M20 Generation-stage survival and failure profile | · | H | H | H | H | H | H | H | D | · | H | · |
| M21 Answer and logical-form performance | · | · | · | · | · | H | · | · | H | H | H | D |
| M22 Evidence retrieval precision and recall | · | H | · | H | H | · | H | · | · | · | H | D |
| M23 Model-conditioned gold-evidence solvability | · | · | · | · | · | · | · | H | H | · | H | D |
| M24 Benchmark utility for diagnosing join errors | · | H | · | H | · | · | H | · | H | · | H | D |
| M25 Syntactic variety conditional on graph pattern | · | · | H | · | · | · | · | H | H | · | · | · |
| M26 Semantic topic profile | H | H | · | · | H | H | · | · | · | · | · | · |
| M27 Seed–answer overlap and circular-question rate | · | · | H | · | H | · | · | H | · | H | · | H |
| M28 LLM-assisted semantic match | · | · | · | · | · | · | · | · | H | · | H | D |

## Reading the two empirical cells

- **P04 / M17.** The 12-C reference portfolio on full Nobel reports 634 relational versus 632 typed input tuples for N04, and 1,272 versus 636 for year–category–laureate. These are exact reference cases at fixed graph versions. Magnitude depends on the chosen type constraints and joint population. [12-C report](https://chatgpt.com/library?file_id=libfile_3b18828486b48191929394c16bd6b874&account_id=personal)
- **P03 / M18.** For three manually oriented ORG reference templates, the role-coloured identities differ while the same assignment supports the four-triple witness. A change of answer variable can leave the grounded evidence graph unchanged. The example establishes possibility; effects on witness multiplicity elsewhere remain empirical. [12-A report](https://chatgpt.com/library?file_id=libfile_c783cff2daf881918a0af9bb3df2ca8e&account_id=personal)

## Testable interactions and possible reversals

| Contrast | Expected movement, conditional on assumptions | Counterexample or competing explanation |
|---|---|---|
| Increase rare-family weights, fixed candidates (P06 × P05) | H: better coverage of targeted rare families (M14). | A family has few portable input tuples. A redistribution rule concentrates accepted questions elsewhere (M15/M17). |
| Increase motif edge bound, fixed scan budget (P02 × P07) | H: higher observed formal-form richness (M02). | Expensive joins exhaust time before many families are explored. Examine exact small oracles and incomplete-prefix rates. |
| Add type constraints (P04 × P01) | D for individual answer sets under conjunction; E for the two capacity examples above. | Candidate order, projection, or incomplete enumeration changes across arms. Those are different estimands; both observed counts and completion must be reported. |
| Increase paraphrases and then filter (P08 × P09) | H: more surface patterns within some topologies (M25). | Correct variants cluster around a few frequent templates, reducing effective structural diversity per question (M08). |
| Remove redundant formal branches (P04 × P09) | H: reduced snapshot redundancy (M13). | A semantically intended branch happens to be extensionally redundant on Nobel. Its removal can lower human query match (M12). |
| Hold out both rare forms and predicates (P10 × P11) | D: the split rule changes admissibility; H: enough examples remain in each cross-cell to estimate system differences. | Empty cross-cells make structural and schema effects inseparable. Use marginal holdouts and report non-identifiability. |
| Increase retrieval budget (P12) | On a nested ranked list, gold-triple recall cannot decrease (M22). Effects on answer score and joint-error rate are H. | More triples may complete alternative witnesses, or irrelevant facts may mislead the reader. Compare systems at fixed budgets. |

