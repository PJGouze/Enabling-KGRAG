# Split protocol

Partition sizes are specified as numbers of exported records. With progressive contexts, an instance with two formulations and two contexts accounts for four records. No ratios or names are mandatory. The caller specifies target sizes whose sum equals the population size.

| Policy | Primary grouping key |
|---|---|
| A | NFKC, case-folded and whitespace-normalized question |
| B | Formal instance |
| C | Role-bearing template |
| D | Semantic pattern |
| E | Directed topology, undirected topology or structural family |

Formulation IDs link context variants. For ordinary A and B–E, the formal instance and all known positive parent IDs are also mandatory grouping keys. Additional grouping dimensions can be imposed simultaneously. Shared keys induce connected components. An explicitly declared A robustness experiment can place distinct questions for one formal instance in separate partitions. Identical normalized questions, context variants and each formulation stay together.

The exact allocator uses deterministic component order, bounded search and memoization. It returns an infeasibility or a search budget status when it cannot supply a valid exact solution. Optional approximate allocation uses whole components and reports signed deficits. In the table, positive deficits denote missing records in a target partition.

| Policy | Exact 192/60/60 | Whole-component sizes train / validation / test |
|---|---|---|
| A | Yes | 192 / 60 / 60 |
| A, robustness | Yes | 192 / 60 / 60 |
| B | Yes | 192 / 60 / 60 |
| C | Infeasible | 192 / 56 / 64 |
| D | Infeasible | 248 / 32 / 32 |
| E, directed | Infeasible | 248 / 32 / 32 |
| E, undirected | Infeasible | 248 / 32 / 32 |
| E, family | Infeasible | 248 / 32 / 32 |

The three topology levels coincide in this population. Each has components of 248, 32 and 32 records. The eight template components and four pattern components support only coarse allocations. Each policy and topology level also passes an exact positive-control split on synthetic fixtures. A synthetic crossing constraint forces four records into one component and is detected as infeasible. [Audit and distributions](outputs/partition-audits.json)
