# Faisabilité des 28 métriques

| ID | Mesure | Entrées | État 12-C bis-A | Portée ou raison |
|---|---|---|---|---|
| M01 | Structural size and function profile | Calcul ou entrée complémentaire | Partielle dans les archives | Simple local SELECT/BGP/VALUES. Unsupported operators are outside the comparable denominator. |
| M02 | Canonical-form richness and schema breadth | Calcul ou entrée complémentaire | Partielle dans les archives | Domain labels are optional. Historical topology labels are joined from the graph catalogue. |
| M03 | Rooted isomorphism distribution | Calcul ou entrée complémentaire | Validée sur fixtures annotées | Requires GrailQA++ compatible class annotations. EKA-M03 is a separate local rooted profile. |
| M04 | Answer cardinality and answer type | Directes | Partielle dans les archives | RDF term-kind scheme. Cardinality is censored on incomplete answer sets. |
| M05 | Paraphrase multiplicity | Questions naturelles | Reportée | Needs attested surface forms grouped by grounded parent. |
| M06 | Query commonness | Calcul ou entrée complémentaire | Reportée | Needs the comparable mention corpus and schema component frequencies. |
| M07 | Candidate ambiguity and lexical gap | Questions naturelles | Reportée | Needs natural questions, aligned gold mentions and a pinned candidate/linking protocol. |
| M08 | Effective diversity | Directes | Partielle dans les archives | Template, topology and RDF answer type. Missing topology labels remain unknown. |
| M09 | Schema and composition novelty across partitions | Calcul ou entrée complémentaire | Reportée | Needs a frozen train/test release, schema and composition keys, and a documented inverse map. |
| M10 | Atom and compound divergence | Calcul ou entrée complémentaire | Incompatible avec les archives | Needs rule-application frequencies and weighted derivation DAG provenance. |
| M11 | Gold-answer correctness audit | Questions naturelles | Reportée | Needs independent human answer audits with questions and dated facts. |
| M12 | Human language quality and semantic match | Questions naturelles | Reportée | Needs natural questions and two independent human ratings. |
| M13 | Snapshot-relative redundancy | Calcul ou entrée complémentaire | Contrôle ORG uniquement | Small ORG deletion control available; dataset-level runs require a declared admissible deletion family and execution budget. |
| M14 | Formal coverage against an enumerated universe | Calcul ou entrée complémentaire | Implémentée et validée | Historical reference contracts form a targeted universe, with positive ORG reused on ORG-negative. |
| M15 | Quota discrepancy and absolute fulfilment | Calcul ou entrée complémentaire | Validée sur fixtures annotées | Validated on protocol fixtures. Historical instances lack linked quotas in compatible units. |
| M16 | Reference-distribution discrepancy | Calcul ou entrée complémentaire | Validée sur fixtures annotées | Validated on labelled fixtures. Historical portfolios lack an independent reference distribution. |
| M17 | Formal and portable capacity | Directes | Implémentée et validée | Uses frozen 12-C traversal records, retaining raw and quotient counts separately. |
| M18 | Witness multiplicity and joint validity | Calcul ou entrée complémentaire | Partielle dans les archives | Checks exported local witnesses. Internal unsupported guards require a compatible contract. |
| M19 | Paraphrase-family leakage | Questions naturelles | Reportée | Needs released splits, parent IDs and surface forms. |
| M20 | Generation-stage survival and failure profile | Directes | Partielle dans les archives | Historical result covers raw-tuple retention per traversal and portfolio. |
| M21 | Answer and logical-form performance | Système externe | Reportée | Needs a named system and its answer and logical-form predictions. |
| M22 | Evidence retrieval precision and recall | Système externe | Reportée | Needs retrieval outputs and the relevant frozen evidence references. |
| M23 | Model-conditioned gold-evidence solvability | Système externe | Reportée | Needs a frozen named reader and gold-evidence outcomes. |
| M24 | Benchmark utility for diagnosing join errors | Système externe | Reportée | Needs paired answer and retrieval predictions and joint witness checks. |
| M25 | Syntactic variety conditional on graph pattern | Questions naturelles | Reportée | Needs matched natural questions and normalized POS sequences. |
| M26 | Semantic topic profile | Calcul ou entrée complémentaire | Reportée | Needs a pinned topic taxonomy and annotated units. |
| M27 | Seed–answer overlap and circular-question rate | Questions naturelles | Reportée | Needs explicit generation seeds and adjudicable natural questions. |
| M28 | LLM-assisted semantic match | Système externe | Reportée | Needs predictions and the specified semantic judge. |

## Provenance des entrées

L’extracteur produit les motifs et leurs signatures. Le catalogue fixe la topologie,
les identifiants, la provenance et les profils de types. Le Composer sépare les
parts cibles et les quotas planifiés. Le moteur de templates fixe les rôles et
les contraintes. L’instanciation fournit les tuples, les réponses, les bornes et
les décisions de portabilité. La reconstruction associe les liaisons et graphes
témoins aux réponses et distingue recherche et export.


[Référentiel scientifique](../../docs/benchmark-evaluation/METRICS.md) · [Registre](metric-registry.json)
