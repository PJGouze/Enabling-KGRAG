# Leakage audit

Every pair of partitions is audited for shared normalized questions, formulations, formal instances, templates, patterns, directed and undirected topologies, structural families, positive/negative lineage, RDF answer terms, supporting triples and normalized aliases. Blank nodes in answers and supporting triples are scoped by snapshot. Counts compare sets of distinct keys.

The `forbidden` section names overlaps that violate the configured policy. Shared source terms, evidence, labels or structural keys that are outside the configured policy are descriptive. A robustness split intentionally permits formal-instance overlap. Shared question strings can also occur in policy B. This population has 130 distinct questions over 156 formulations, and B reports question overlap descriptively. A user can request question disjointness simultaneously with B. [Pairwise audit](outputs/partition-audits.json)

Across the full local population, one normalized alias maps to multiple RDF identities. No normalized question maps to different template-plus-parameter keys in this snapshot family. The template-plus-parameter key is a conservative formal identity check. It includes snapshot scope for blank inputs. No forbidden overlap was observed in a nonempty allocation.

Evaluation input is projected by an allowlist and validated with a separate import mode. Context triples have a common order and carry neither reference marks, answers, origin labels, SPARQL, answerability, nor per-strategy provenance. Shared KG facts may still contain the information needed to answer a question. Measured budgets can create distributional cues and are reported separately.

The local archives contain 52 rejected entries, 31 incomplete packages and 30 indeterminate entries. Rejected and indeterminate archives include historical candidate traces. The incomplete packages correspond to missing snapshot or approved linguistic inputs and preserve the historical reference digest. [Archive sizes and checksums](dataset/manifest.json)
