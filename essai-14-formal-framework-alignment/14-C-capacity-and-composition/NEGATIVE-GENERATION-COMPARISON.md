# Paired negative generation on Nobel

The 16 attempts in 14-B substituted the single prize input in N04. Each tested prize had at least one complete compatible match on its snapshot. A single input does not test incompatibility between two separately observed anchors. The paired 14-C experiment keeps the typed year-category contract, with distinct year and category inputs, and uses the frozen 2014 Chemistry parent.

Both strategies evaluate eight substitutions per seed and snapshot with identical reference budgets. Seeds are 12, 42, 73, 101 and 202. The historical strategy follows the seeded role pools in the historical enumeration order. The new strategy screens up to 256 substitutions per parent and prioritizes joint bindings absent from the observed positive tuple index. A missing tuple is a search hint. Every accepted negative still requires completed independent RDFLib verification. Screening and indexing costs are recorded separately from execution.

| Snapshot | Positive input tuples in guide | Random verified / attempts | Guided verified / attempts | Distinct verified IDs, random / guided |
|---|---:|---:|---:|---:|
| Nobel-small | 50, complete | 28 / 40 | 40 / 40 | 20 / 26 |
| Nobel-full | 636, complete | 2 / 40 | 40 / 40 | 2 / 11 |

The random prefix spends all attempts on year substitutions for this role ordering. On Nobel-full, the guided prefix includes two category substitutions per seed. Its 40 successes represent 11 distinct formal IDs across seeds, so the yield gain includes repeated discoveries. The parent, policy and screening prefix constrain the distribution of negatives. The experiment supports a local yield comparison with an explicit selection bias. It does not establish a general advantage or a representative negative dataset.
