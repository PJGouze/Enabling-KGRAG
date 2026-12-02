# Negative generation policy

`parameter-substitution-v1` starts with caller-supplied positive parent bindings of one template. Each parent is independently checked on the same frozen graph. A candidate changes one or more designated input roles while retaining the template and its class constraints.

The default finite pool for a role is the intersection of RDF terms observed at its occurrences, respecting fixed terms, repeated positions and explicit unary guards. This includes explicit class constraints on the role itself. Constraints connecting different roles remain the responsibility of complete contract evaluation. An explicit pool can restrict the default or expose an incompatible proposal. A term outside the observed role pool is archived as incompatible and never evaluated as a negative. The policy never adds triples or invents substitute terms.

The generator enumerates subsets of roles up to the maximum substitution count and uses seeded permutations of sorted pools. Attempt budgets apply per parent and to the overall job. Origin bindings and from/to terms are recorded. Snapshot-scoped instance IDs collapse duplicates. An attempted substitution can be a verified negative, still positive, duplicate, incompatible or indeterminate. Only a complete, independently confirmed empty result qualifies for the verified-negative cohort.

Capacity is computed over the declared parents, finite pools and substitution rule. An exact value requires complete candidate traversal and all applicable verifications. Otherwise a nonzero verified count is a lower bound and a zero observed count is unknown. The initial policy has no candidate route for global contracts. Contract-changing perturbations can be introduced as a different versioned policy with their own provenance.

Absence is relative to the snapshot and contract. The 0.3.0 output records this status for reference evaluation and provenance. The language adapter projects declared roles and parameter terms and omits answerability, Ga and witness data.
