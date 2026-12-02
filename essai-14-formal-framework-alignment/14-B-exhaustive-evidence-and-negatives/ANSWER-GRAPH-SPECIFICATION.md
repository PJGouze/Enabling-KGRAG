# Answer graph specification 0.3.0

A reference links a template, its ordered answer columns and bound parameters to a frozen graph fingerprint. The Matcher streams complete satisfying assignments. Each assignment yields a projected tuple and a witness consisting of every instantiated contract triple, including explicit classes. Ga is the set union of those witnesses. RDF term identity includes lexical form, datatype and language. Blank node labels are meaningful within the fingerprint recorded in `answer_graph.scope`.

One Ga is stored as an array of RDF-term triples. An empty array with `exhaustive: true` represents a verified empty graph. A partial array is diagnostic. Null means serialization was unavailable. The tuple, binding and distinct witness counts describe different populations. The witness index associates each retained tuple with its assignments and witness triples. Its retention limit can be zero.

| Operation | Bound and status |
|---|---|
| Search | The Matcher applies assignment, state and optional wall-time limits. Its wall time includes collection callbacks. |
| Answer projection | Maximum distinct answer tuples. Exhaustion leaves a prefix and search can continue. |
| Ga construction and serialization | Maximum distinct triples and UTF-8 bytes for the compact JSON triple array. Exhaustion leaves a prefix and search can continue. |
| Witness metadata | Maximum retained assignments. Its completion status is independent of Ga. |
| Independent verification | RDFLib BGP evaluation on the source and on Ga. Binding limits and an optional cooperative deadline apply to each pass. The deadline is checked between yielded bindings and at completion. |

Admission requires completed search, answers, and Ga, plus a successful independent check. The oracle reconstructs full source bindings, set projection and witness union. It compares source and Ga projections to the engine output, checks source containment and graph size, and compares the independent union using the snapshot's shared term identities. This direct equality is stronger than graph isomorphism with unrelated labels. When comparing external serializations, use one coherent blank-node mapping across all linked data.

A strict subgraph can return every answer while omitting an alternative witness. The union comparison detects that case. Metrics collected with `--measure` include search and collection excluding Ga build work, Ga build and serialization, verification, and the process high-water RSS. RSS is cumulative within a process and includes graph loading.
