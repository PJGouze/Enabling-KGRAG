# Exploration graph specification

Each verified reference is checked against the frozen RDF snapshot by RDFLib's independently ordered BGP evaluator. This verifies the complete answer tuples, answer graph projection, exhaustive witness union and source membership. Each selected context is then evaluated independently against the same grounded contract, guarded conditions and ordered columns. A construction error or oracle budget exhaustion fails the run. The same context is reused across paraphrases of an instance.

| Strategy | Candidate triples |
|---|---|
| `random` | All source triples |
| `neighborhood` | Source triples incident to Ga nodes, bound parameters or positive-parent parameters, up to the configured hop depth |
| `semantic` | Triples using a contract predicate, and outgoing triples of entities whose explicit RDF types match a contract class or anchor class |
| `join` | Source triples using a join predicate that touch a reachable term in the repeated-variable position or an anchor in the other position |

Semantic relatedness is a local RDF heuristic. It depends on explicit typing and predicate reuse and can select common relations with weak topical relevance. The join heuristic targets extra candidates for shared variables. The experiment measures lexical and graph structure directly. It does not measure stress on any particular KGQA system.

Strategy weights define the probability of choosing from nonempty pools. One seed derived from experiment seed and instance ID determines ordering. Candidate sets can overlap. A triple is included once and assigned to the strategy that first selected it. Negative contexts first draw one fact incident to their parameters or positive-parent parameters, with a motif-based fallback. A negative with no usable anchor or motif facts cannot be contextualized with this configuration.

A size sequence sets the number of contexts. Each target is the maximum of the requested size, the evidence size adjusted for the requested minimum distractor fraction, and one triple for a verified negative. A shared accumulator ensures nesting. The report records requested size, effective target, deficit, realized fraction and distractor attribution. Strategy exhaustion and a small source can leave a deficit. An exhaustive Ga can exceed a size request.

The study requests 32 and 112 triples for both answerability classes. At 32 triples, six positive records exceed target due to Ga. At 112 triples, 52 positive and eight negative records fall short because the source fixtures contain only 71 or 75 triples. These distributions can still reveal population structure. Context size is a controllable experimental variable whose effect on difficulty remains unmeasured. [Measured sizes](resultats.json)
