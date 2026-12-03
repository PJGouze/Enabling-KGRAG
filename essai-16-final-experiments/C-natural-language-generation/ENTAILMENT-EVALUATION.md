# Entailment evaluation

The controlled obligation check compares the ordered projection and all declared clauses in both directions. The table counts a false positive when a determinately invalid item is accepted and a false negative when a determinately valid item is rejected. Abstention is a separate outcome. The single intentionally ambiguous authored item is reported independently.

| Series | Valid accepted | Valid rejected | Valid abstained | Invalid rejected | Invalid accepted | Invalid abstained |
|---|---:|---:|---:|---:|---:|---:|
| Archived controls | 3 | 0 | 1 | 11 | 0 | 1 |
| Authored controls | 5 | 0 | 1 | 8 | 0 | 1 |

The historical combined decision rejects all 12 invalid historical cases because the independent parser and disclosure checks complement the obligation check. In the authored suite, the controlled entailment and combined decisions coincide. The faithful free paraphrase and wrong attachment both abstain, and the ambiguous item also abstains. The judgement of the local model in each entailment direction remains unmeasured because no Ollama model could be inventoried. [Archived control index](preparation/SEMANTIC-CONTROLS.md) · [Authored controls](outputs/authored-controls.json)
