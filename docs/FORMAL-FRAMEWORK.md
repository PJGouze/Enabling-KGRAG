# Enabling-KGRAG — Formal Framework

**Version:** design specification, 2026-12-01  
**Target:** ESWC 2027 Resources Track  
**Status:** consolidated scientific design; not a claim of full implementation or novelty.

## 0. Scope and scientific commitments

Enabling-KGRAG is intended as a domain-agnostic resource for constructing RDF knowledge graph-specific question answering datasets for training and evaluation. Its three design pillars are instance-grounded generation, user-controlled dataset composition, and evidence-grounded supervision. The principal downstream task is end-to-end KGQA with both answers and retrieved evidence as outputs. The oracle-entity-linking condition is the first development and diagnostic condition, followed by predicted entity linking.

The resource is designed to expose the relationship between the requested benchmark composition, the feasible population of formal questions, the questions surviving linguistic validation, and the exhaustive evidence associated with each question. No distribution is imposed as scientifically preferable. The graphical interface is a required resource component, not a claim of methodological novelty. Domain independence and downstream training utility remain empirical questions.

This specification distinguishes **design decisions**, **mathematical consequences under stated assumptions**, **reported experimental evidence**, and **extensions**. It supersedes earlier single-answer-variable and witness-list-only target representations, but does not retroactively alter historical experiments. The implemented portable fragment reported in 12-A–12-D is narrower than the target specification. Broad claims of novelty in instance sampling, distribution control, evidence supervision, distractor generation or synthetic training are not supported by the related-work review of 1 December.

### Notation and scope

The symbol `G` denotes a frozen RDF graph, `O` an optional ontology, and `G*` the graph of work under a declared regime. All definitions below are snapshot-relative. In formulae, the subscript $G$ is shorthand for that frozen graph and its declared regime, not an unrestricted live endpoint. The principal formal fragment is positive conjunctive matching over a finite graph, with fixed predicates, exact RDF term identity and set-valued answer projections. Constraints must have defined semantics and be supported by the relevant evaluator. General SPARQL algebra is not assumed to be implemented.

## F1 — RDF knowledge graph and optional ontology

Let $\mathcal I$, $\mathcal B$ and $\mathcal L$ be disjoint sets of IRIs, blank nodes and RDF literals. Let $\mathcal U=\mathcal I\cup\mathcal B\cup\mathcal L$. An RDF graph is a finite set

$$G\subseteq(\mathcal I\cup\mathcal B)\times\mathcal I\times\mathcal U.$$

A literal includes its lexical form, datatype and language tag as applicable; equality here is RDF term equality, not unrestricted datatype-value equivalence. Blank-node identities are scoped to the source graph. Comparisons across serializations must use a consistent mapping or graph-isomorphism-aware procedure; blank-node labels are not global identifiers.

The input is $(G,O,\Theta)$, with optional ontology $O$ and configuration $\Theta$. An ontology can supply descriptive schema and lexical information without changing query semantics. A prospective inference mode is represented by

$$G^*=\begin{cases}G & \text{assertion-based mode},\\ \operatorname{Cl}_{\mathcal R}(G\cup O)&\text{entailment-based mode}.\end{cases}$$

The latter requires a specified finite materialization or another explicitly bounded evaluation regime, treatment of ontology triples, and provenance for derived facts. All subsequent subgraph claims refer to the selected working graph. Proofs over derived facts are not automatically proofs of their derivations from asserted facts. No entailment regime is selected or experimentally established here. Assertion-based evaluation is the initial scope. Named-graph/dataset semantics and arbitrary RDF serialization coverage require separate verification.

## F2 — Instance-grounded semantic patterns

Let $\mathcal V$ be variables disjoint from RDF terms. A nonempty pattern $P$ is a finite set of triple patterns in the fixed-predicate fragment:

$$P\subseteq(\mathcal I\cup\mathcal V)\times\mathcal I\times(\mathcal I\cup\mathcal L\cup\mathcal V).$$

Observed blank nodes may be abstracted into variables; they are not treated as portable named constants. Repeated variables express identity constraints. An assignment $\mu:\operatorname{Vars}(P)\to\mathcal U$ extends to triples by replacing variables and fixing constants. Define

$$\Omega_G(P)=\{\mu\mid\mu(P)\subseteq G^*\}.$$

This is non-injective matching: distinct variables may map to the same term unless a supported constraint explicitly forbids it. A pattern is instance-grounded iff $\Omega_G(P)\ne\varnothing$. Marginal occurrence of individual predicates is insufficient; the full pattern must have a joint match. Extraction may propose candidates whose support is not yet verified, but such candidates must not be labelled verified.

Separate $P=P_R\cup P_C$, where $P_C$ contains explicit class constraints (e.g. `?x rdf:type :Researcher`) and $P_R$ contains the relational core. Both relational-only and typed patterns are permitted. Class constraints are retained in the semantic pattern, answer semantics and evidence when included. Selective typing is a possible configuration, not an established general implementation. If added type constraints use only existing variables and fixed class constants, $\Omega_G(P_R\cup P_C)\subseteq\Omega_G(P_R)$.

The initial proposed scope is weakly connected relational patterns (direction ignored for the connectivity test). Connectivity is computed on the relational core, not via a common class node introduced by typing. This restriction is provisional: the user has not explicitly closed FQ2. A policy for type-only patterns, disconnected patterns, repeated predicates, loops and parallel arcs must be reconciled with the extractor. Connected patterns can contain branches and cycles; connectivity does not imply a directed path between arbitrary nodes or a single witness.

Distinguish support by assignments $|\Omega_G(P)|$, distinct instantiated graphs $|\{\mu(P):\mu\in\Omega_G(P)\}|$, and distinct values at an anchor variable $v$, $|\{\mu(v):\mu\in\Omega_G(P)\}|$. These are different quantities. Support may be exact, lower-bounded, estimated with stated sampling assumptions, or unknown.

## F3 — Pattern catalogue and structural identity

The extractor yields a bounded candidate collection $\mathcal S_G(\Theta_P)$, with extraction parameters, search budgets and provenance. Define the verified catalogue by

$$\mathcal P_G(\Theta_P)=\{\operatorname{Can}_{sem}(P):P\in\mathcal S_G(\Theta_P),\;\Omega_G(P)\ne\varnothing\}.$$

Unverified candidates can be displayed separately with their status. The catalogue need not enumerate all patterns of the graph. The extraction method may combine characteristic-set-style profiles and bounded compositions; marginal profiles alone are not witnesses of a downstream join.

Semantic structural identity is variable-renaming equivalence: $P\sim_{sem}P'$ iff a bijection of variable sets, fixing RDF constants and predicates, maps $P$ to $P'$. This preserves directed relations, repeated variables and explicit class constraints. It does not assert logical equivalence under an ontology.

Let $H_d(P_R)$ denote a directed relational multigraph with edge directions retained but predicate labels abstracted; let $H_u(P_R)$ forget direction while retaining the declared edge multiplicity convention. For topological identity, use graph isomorphism under the corresponding convention. The exact handling of vertex kinds, loops, parallel edges and antiparallel edges must be versioned. Class constraints do not change the relational topology. A family classifier $\tau$ maps topology to a declared coarse category (direct, chain, star, tree, triangle, cycle in the reported catalogue); priority rules and any additional categories must be documented. Family labels need not capture all structural distinctions.

The required hierarchy is:

`family → undirected topology → directed topology → semantic pattern → question template → formal instance → natural-language realization`.

Canonical identifiers should be stable under the declared equivalences and versioned with the canonicalization algorithm. The hierarchy is a design requirement; the exact relationship to existing IDs must be audited. Each catalogue entry stores the pattern, structural IDs, predicates/classes, variable set, support and its status, provenance, and available orientations. The GUI presents discovered patterns regardless of frequency, without a frequency-based preference or imposed distribution. Bounded extraction still limits discoverability; no exhaustive rare-pattern guarantee follows.

## F4 — Role-bearing question templates

A question template is

$$T=(P,A,I,Z,C),\qquad \operatorname{Vars}(P)=A\sqcup I\sqcup Z,\qquad |A|\ge1.$$

$A$ contains answer variables, $I$ input parameters, $Z$ existential variables and $C$ additional effective constraints over variables of $P$. Explicit RDF class constraints belong to $P$, not $C$. The portable core uses positive BGPs, complete bound inputs and SELECT DISTINCT projection. Additional guards need explicit semantics, and arbitrary FILTER, aggregation, negation, OPTIONAL, UNION, subqueries and variable-length paths are not assumed supported. For the monotonicity arguments below, $C$ must be a fixed assignment-local condition independent of the presence or absence of additional triples.

Answer variables may be multiple. An answer is a restriction $\mu|_A$ (a variable-to-term mapping), serialized as a tuple in a declared canonical column order. Input bindings are similarly role-labelled. This avoids conflating independent lists of values with correlated tuples. The historical single-answer-variable implementation must be generalized. For $n\ge1$ variables, the number of raw role assignments with nonempty $A$ is $3^n-2^n$ (subtract assignments with no answer variable); with exactly one answer variable it is $n2^{n-1}$. These counts do not multiply by permutations of answer columns or account for automorphisms, constraints, or feasibility.

Template identity extends semantic structural identity by preserving roles and effective constraints under the same variable renaming. Equivalent orientations are deduplicated. A global template has $I=\varnothing$; a parameterized template has $I\ne\varnothing$. Both are permitted. All distinct available orientations should be presented, with status for formal feasibility, portability and linguistic realization, rather than silently removed for presumed scientific relevance. Enumeration is bounded in the existing system; exhaustive presentation beyond its budgets is not established.

## F5 — Grounding, positive and negative instances, capacity

For a fixed template, define

$$\Omega_G(T)=\{\mu\mid\mu(P)\subseteq G^*,\;\mu\models C\}.$$

An input assignment $i:I\to\mathcal U$ is a complete joint tuple of parameters, and a formal instance is $x=(T,i)$ relative to the snapshot. Its satisfying bindings are

$$\Omega_G(T,i)=\{\mu\in\Omega_G(T):\mu|_I=i\}.$$

The positive input population and capacity are

$$\mathcal J_G^+(T)=\{\mu|_I:\mu\in\Omega_G(T)\},\qquad \kappa_G^+(T)=|\mathcal J_G^+(T)|.$$

Joint tuples are projected from actual matches, never constructed from independent marginal supports and assumed positive. For global questions the only candidate assignment is the empty mapping; positive capacity is one if the contract is satisfiable and zero otherwise.

### Negative questions

Questions with no answer are an explicit target feature. Define a finite, versioned candidate population $\mathcal N_G(T;\Theta_-)$ generated through controlled perturbations of observed positive instances (e.g. parameter substitution, or a perturbation yielding another declared contract). Then

$$\mathcal J_G^-(T;\Theta_-)=\{i\in\mathcal N_G(T;\Theta_-):\Omega_G(T,i)=\varnothing\}.$$

Each negative must retain its positive parent and perturbation provenance; changed patterns receive their own template IDs. A zero result is accepted only following complete verification on the frozen snapshot, not after a timeout, truncation or unsupported query. The negative candidate space is policy-relative, not the complement of all possible RDF terms. A global template has no parameters to perturb; changing a constraint creates a different template. The selected negative policy must be made explicit. Absence of answers is not a claim of falsity in the real world (open-world setting). Unanswerable KGQA questions have prior art; novelty of the proposed generator is not established.

### Capacity and graph-size profile

For each template display the number of formal instances available and the distribution of sizes of their exhaustive answer graphs. Positive and negative capacities must be distinguished. For $b\in\{+,-\}$, let

$$h_T^b(k)=|\{i\in\mathcal J_G^b(T):|G_a(T,i)|=k\}|.$$

For exact profiles, $\sum_k h_T^b(k)=\kappa_G^b(T)$; a normalized profile is defined only for nonzero capacity. Negative examples occupy size zero. Bins and targets are user-configured. Cardinality $|E_a|$ is descriptive, not the primary requested composition control. The graph-size measure counts distinct RDF triples, not nodes or witnesses.

Distinguish formal, portable, realized and accepted capacities by filtering the same set of formal IDs; a sequential pipeline gives $\kappa^V\le\kappa^L\le\kappa^P\le\kappa^F$. Portability requires supported serialization, executable semantics and complete reference answers/evidence under the intended release policy. Blank-node inputs and answers require explicit treatment. A lower bound for capacity is not proof of infeasibility. A partial set of witnessed triples is not an exact size profile. Report incomplete traversal, uncertainty, timeouts and unknowns separately.

## F6 — Exhaustive answer set

For each formal instance,

$$E_a(T,i)=\{\mu|_A:\mu\in\Omega_G(T,i)\}.$$

This is a set of correlated tuples of RDF terms under a fixed column convention. Multiple bindings may project to the same tuple. The set is computed over the declared working graph, without conflating multiplicity of bindings, answer tuples or witness graphs. A verified negative has $E_a=\varnothing$. Answers are exhaustive only relative to the frozen graph, semantics and completed computation.

## F7 — Unique exhaustive answer graph

For each binding $\mu$, its witness is $w_\mu=\mu(P)$. Define an internal witness index

$$\mathcal W_G(T,i,a)=\{(\mu,w_\mu):\mu\in\Omega_G(T,i),\;\mu|_A=a\}.$$

The public scientific unit contains **one exhaustive RDF answer graph per question**, not one graph per answer:

$$G_a(T,i)=\bigcup_{\mu\in\Omega_G(T,i)}\mu(P).$$

The internal index is recommended for reproducible diagnosis, without replacing the single graph. Identical witnesses are deduplicated as triple sets while binding multiplicities may be retained. The graph contains every triple participating in at least one satisfying binding, including explicit type constraints when present. It is not necessarily minimal, connected, or a proof of causal reasoning by a model. For verified negatives it is empty; this is not a certificate of global absence from an arbitrary retrieved subset.

**Proposition (answer preservation).** In the declared positive conjunctive fragment with assignment-local guards, $\operatorname{Ans}(T_i,G_a)=\operatorname{Ans}(T_i,G^*)$. Indeed, each source solution has its entire instantiated pattern in $G_a$, so it remains a solution; conversely, $G_a\subseteq G^*$ implies any match on $G_a$ is a match on $G^*$. The same argument preserves the complete solution-mapping set under these assumptions. The result is not claimed for arbitrary SPARQL operators or graph-dependent guards. It is evaluated on the fixed materialized graph, not by silently changing the entailment regime.

A strict subset of $G_a$ can still support every answer. A missing branch or broken shared-variable join can remove a match despite high triple overlap. Re-execution is therefore essential. If traversal is incomplete, the exported union is only a partial graph; label it accordingly and exclude it from the exhaustively validated reference population unless a separate policy is declared.

## F8 — User-driven Dataset Composer

Let $\mathcal X_G$ be a deduplicated population of eligible formal instances, positive and negative with explicit verification status. Each instance has features $\phi(x)$: family, directed/undirected topology, semantic pattern, template, global/parameterized status, exact graph-size bin and answerability. Other descriptive characteristics may be recorded.

The catalogue and its capacity/size profiles are displayed before the user specifies the desired composition. No preset is required or imposed. The user supplies $\Theta_U=(N,\mathcal C_U)$, where $N$ is the requested number of formal instances and $\mathcal C_U$ a set of marginal and/or joint constraints. For a finite frozen candidate pool, introduce binary selection variables $z_x\in\{0,1\}$. A target quota $Q_j$ for category predicate $c_j(x)$ imposes

$$\sum_x z_x=N,\qquad \sum_x z_x\mathbf1[c_j(x)]=Q_j.$$

These are a mathematical specification of the selection problem, not a requirement to use a particular solver. Overlapping marginal quotas can be mutually incompatible even if each individual capacity suffices. Target shares require a declared integer-rounding convention; report both original shares and integer quotas. The user may combine structural and graph-size constraints. Frequency in the source is descriptive, not a default sampling weight.

For a disjoint categorical partition, achieved shares $p_j=n_j/\sum_j n_j$ and target shares $\pi_j$ give $TV(p,\pi)=\frac12\sum_j|p_j-\pi_j|$. Absolute shortfall is $\max(0,Q_j-n_j)$ and quota fulfilment is $\sum_j\min(n_j,Q_j)/\sum_j Q_j$ for disjoint quotas. For overlapping constraints report per-constraint deviations rather than interpreting the summed quotas as distinct items. Empty achieved populations have undefined normalized distributions. A confirmed capacity deficit requires exact capacity or a justified upper bound; an observed pool deficit alone is not a global impossibility.

No redistribution occurs without user approval. The system proposes feasible alternatives and reports unresolved capacity, actual yield, selection budget and all deviations. Composition must be tracked across formal eligibility, portability, realization and human/machine acceptance. At each stage count distinct formal IDs as well as natural-language realizations, with documented reasons for attrition. Replacements or changed targets require the approved policy. No guarantee that the requested formal mixture survives verbalization is made.

Multiple paraphrases per formal instance are permitted. Count $N_F=|\mathcal X_D|$ and $N_Q=\sum_{x\in\mathcal X_D}|\mathcal Q(x)|$ separately; user quotas must declare their counting unit. Paraphrases cannot silently fill a deficit of distinct formal instances.

## F9 — Deterministic semantic frame and lexical context

The semantic frame $S_x=\operatorname{Frame}(T,i)$ is a model-independent representation of the instantiated contract. It records the answer positions and their order, bound input terms, existential variables, predicates and directions, explicit class constraints, effective guards, and shared-variable identities. Its semantics must not depend on a particular natural-language generator.

Lexical context $L_x$ supplies authorized labels, aliases, descriptions and lexical provenance from the KG and optional ontology. Ambiguous or unavailable lexicalizations are tracked explicitly. The frame distinguishes formal obligations from their linguistic realization: a class or relation need not be named literally if an independently validated formulation preserves its meaning. In particular, a modeling construct such as a membership node may be expressed implicitly, but the shared identity of the corresponding assignment cannot be lost. The policy must not silently erase effective constraints.

The generator receives only $S_x$ and $L_x$, not the reference answers, their count, $G_a$, witness instances, or an explicit positive/negative label. The validator is allowed access to the full reference contract and evidence. This separation is a design constraint intended to reduce answer leakage and answerability-dependent phrasing; it does not prove statistical independence of text and answers. Input anchors, public labels and prior model knowledge can still reveal information. Audit lexical context and correction messages for unintended leakage, including aliases and answer-dependent hints.

## F10 — Question verbalization and validation

For a formal instance $x$, a generator proposes candidate questions according to

$$q\sim p_\theta(q\mid S_x,L_x).$$

A deterministic canonical verbalizer can serve as a baseline; LLM-assisted generation and multiple paraphrases are target functionality. The generator does not alter the reference contract. A validator returns a status in $\{\mathrm{accept},\mathrm{reject},\mathrm{undetermined}\}$ and structured diagnostics.

### Complementary validation mechanisms

- **Textual entailment:** assess whether the candidate preserves the intended meaning of the frame, including all constraints, answer slots and shared-variable identity. If appropriate, assess both directions using a controlled textual rendering; entailment model scores are heuristic, not logical certificates.
- **Independent semantic parsing:** derive a formal representation $\widehat T_i$ from $q$ using the declared KG/schema context without supplying the target contract or gold answers as parsing input. Compare it with $T_i$ using role-preserving canonical identity or another explicitly justified equivalence test. Equality of answer sets on one snapshot is insufficient to establish semantic equivalence, especially for empty-answer queries.
- **Reference-informed validation:** use the contract, $E_a$, $G_a$ and, where needed, the frozen source graph to check consistency, joint constraints, ambiguity and possible answer leakage. A reference-aware judge may not be described as an independent parser.
- **Human review:** evaluate semantic match, intelligibility, naturalness, ambiguity, projection, parameters, typing and joins; distinguish disagreement and unresolved cases from confirmed errors.

Accepted questions form $\mathcal Q(x)=\{q\in\widetilde{\mathcal Q}(x):V(q,x)=\mathrm{accept}\}$. The final decision policy combining the validators, including thresholds and conflict resolution, remains to be calibrated. A model's agreement with another model is not ground truth. An independently annotated sample is needed to estimate validator reliability.

### Bounded correction loop

On rejection, pass a sanitized diagnostic to the generator, e.g. a missing shared-assignment constraint, rather than reference answers or witnesses. The next candidate is generated from the same frame and allowed lexical context plus this diagnostic and, if needed, the preceding candidate. The retry budget is configurable; exhaustion, abstention and unresolved validation are explicit terminal statuses. Negative and positive items use the same generation policy. Corrections must not expose the reference answerability label, directly or indirectly through avoidable diagnostics. Record model revisions, prompts, seeds where meaningful, parameters, retries, token counts, elapsed time and final dispositions.

### Human supervision and cost

Support automatic, semi-automatic (human review of uncertain or selected cases), and systematic human validation modes. Independently audit automatic decisions, including rejected items, using a declared sampling and adjudication procedure. Record review rate, correction rate, active review/correction time and agreement. For nonzero accepted output,

$$c_H=\frac{t_{review}+t_{correction}}{N_{accepted}}.$$

Use non-overlapping time categories and person-time, not simply elapsed wall-clock time, when multiple reviewers work concurrently. Record adjudication and other human preparation time separately. Report end-to-end accepted-question throughput, compute time, and human effort by validation mode and structural stratum. Undefined rates remain undefined when denominators vanish. These are prospective measurements, not observed performance claims.

## F11 — Optional controlled exploration graphs

The primary target is access to the full working KG. A controlled exploration graph is optional to facilitate smaller-scale training and evaluation. For each question with such a context,

$$G_a\subseteq G_q\subseteq G^*,\qquad G_q=G_a\cup G_d,\qquad G_d\subseteq G^*\setminus G_a.$$

Distractors are real source triples external to the exhaustive reference graph. In the fixed positive conjunctive fragment, $\operatorname{Ans}(T_i,G_q)=E_a$ follows from the same containment argument as F7. It also holds for verified negatives, since removing triples cannot introduce a positive match. This guarantee requires the same constraints, term identities and graph semantics. It does not imply that the distractors are irrelevant to every possible question.

The configurable distractor mechanisms include globally random sampling, random expansion around neighboring nodes and semantically related structures. The first two provide general and local noise; the third can stress disambiguation, alternative relations and broken joins. Sample triples via selected nodes or neighborhoods under a declared edge-inclusion policy; a set of nodes alone is not an RDF graph. Record seed, budgets, overlap and sampling provenance. If categories overlap, count distinct triples and do not claim mutually exclusive proportions without a defined attribution rule. For negative questions, start expansion from input anchors, the positive parent's neighborhood or another declared source when there are no anchors. No new facts may be fabricated in this context-generation mode.

For nonempty $G_q$, distractor proportion is $\rho_d=|G_d|/|G_q|$; for nonempty $G_a$, expansion factor is $\lambda=|G_q|/|G_a|$. Record absolute context size and, optionally, node count. A sequence of nested contexts may be generated:

$$G_a\subseteq G_q^{(1)}\subseteq\cdots\subseteq G_q^{(m)}\subseteq G^*.$$

The question and reference answers/evidence remain unchanged. The full graph is the ultimate evaluation setting; progressively larger contexts are candidate curriculum-learning and controlled-evaluation conditions. Larger contexts are not guaranteed to be harder, and training benefits require separate experiments. Remove gold-edge markings, ordering cues and witness indices from model-facing contexts. Negative items need context-size and noise controls to prevent trivial answerability cues. Store each exploration variant as a linked realization of the same formal question rather than changing the quintuplet to contain multiple graphs.

## F12 — Dataset representation, release and partitioning

The scientific unit is the quintuplet

$$d=\langle q,E_q,E_a,G_a,G_q\rangle,$$

where $q$ is a validated natural-language question, $E_q$ the RDF input anchors/parameters, $E_a$ the exhaustive set of answer tuples, $G_a$ the unique exhaustive RDF answer graph, and $G_q$ an optional exploration graph. More precisely, $E_q$ retains the role-labelled input mapping $i$ (including literals and the empty mapping for global questions); an unordered list of entities alone would lose role identity. Each question or exploration variant has one $G_a$ reference; identical graphs may be stored once. An absent $G_q$ is distinct from an explicitly empty graph. A verified negative has empty $E_a$ and $G_a$, distinct from missing or incomplete computation.

The dataset $\mathcal D_G$ contains these records under stable identifiers. JSON (including JSONL as a practical streaming representation) and RDF are retained as export formats. Use lossless RDF term representations, ordered answer-column metadata, scoped blank-node handling and graph references or embedded RDF. The concrete serialization schema is still to be finalized. Retain the formal template, parameter mapping, executable SPARQL where portable, snapshot identifier/checksum, structural IDs, parent formal instance and perturbation lineage, answerability, evidence completeness, linguistic validation status, generator configuration and provenance. An internal witness index may be exported separately for auditing. It is not a sixth mandatory component of the scientific quintuplet.

### Configurable partitions

For each selected grouping level $\ell$, let $g_\ell(d)$ be its canonical group ID. Require pairwise disjoint group sets across train, validation and test:

$$g_\ell(\mathcal D_r)\cap g_\ell(\mathcal D_s)=\varnothing\qquad(r\ne s).$$

The principal strategies are B–E; A is retained as a supplementary linguistic robustness experiment.

| Strategy | Held-out unit | Interpretation |
|---|---|---|
| A — Question-disjoint | Distinct normalized questions | New linguistic realizations; may share formal parents, answers and evidence; not new-instance generalization. |
| B — Instance-disjoint | Formal instance IDs | New joint input instantiations; template overlap is allowed. |
| C — Template-disjoint | Role-bearing template IDs | New interrogative contracts/orientations; motif overlap is allowed. |
| D — Pattern-disjoint | Semantic pattern IDs | New predicate/class configurations; topology overlap is allowed. |
| E — Topology-disjoint | Declared directed or undirected topology IDs | New structural configurations under the specified equivalence. |

A family-level restriction is a possible coarser topology configuration. A separate schema-novelty analysis may measure unseen predicates/classes; motif disjointness does not itself imply schema disjointness or the formal compositional-divergence criterion of CFQ. Do not equate any of these splits with a guaranteed difficulty ordering or absence of pretraining contamination.

In B–E, group paraphrases and exploration variants by formal parent. Keep controlled positive/negative perturbation families together when feasible, and audit equivalent/inverse relations, typed/untyped variants, answer and evidence overlap. If multiple mandatory grouping rules cross the hierarchy, use connected components of their union as indivisible groups; report infeasibility rather than silently breaking a rule. In A, paraphrase grouping is intentionally relaxed only for the linguistic experiment, while context duplicates and identical question strings must not inflate evaluation. Ratios and seed are configurable; no fixed split is imposed. Publish actual partition sizes, structural distributions and leakage diagnostics. A shared KG allows overlap of source facts, which must be measured and interpreted rather than automatically prohibited.

### Rejected records and FAIR release

Archive rejected, incomplete and indeterminate candidates separately with lineage and reason codes. They are not validated benchmark entries. Document all generation-stage denominators. A public release requires versioned code/data, explicit rights for source and derived artifacts, machine-readable schema, installation and local replay instructions, checksums, persistent identifiers and maintenance responsibility. Do not claim public accessibility, licensing or external reproducibility until verified. The interface must expose the catalogue, orientation choices, capacity and graph-size profiles, requested/achieved composition, unresolved statuses and export controls.

## F13 — KGQA task and multidimensional evaluation

Let $G_{search}$ be either the full working graph or a chosen controlled exploration graph. The task produces both predicted answer tuples and one predicted evidence graph.

**Oracle entity linking (first development condition):**

$$f_\theta(q,E_q;G_{search})=(\widehat E_a,\widehat G_a).$$

**End-to-end KGQA:**

$$\widehat E_q=\operatorname{EL}_\psi(q;G_{search}),\qquad f_\theta(q,\widehat E_q;G_{search})=(\widehat E_a,\widehat G_a).$$

The second condition adds entity/parameter grounding, including literals and global questions. Both conditions are essential. Compare with the same downstream system, graph, items and resource budgets to study the effect of replacing reference grounding with predicted grounding. The oracle is not a guarantee of higher performance for every architecture. Formal templates, gold answers and evidence are supervision during training or evaluation references, not model inputs at test time unless an explicitly named oracle ablation permits them. Full-KG access may be provided through a query or retrieval interface rather than loading the entire KG into the model context.

### Answer and graph overlap

For nonempty denominators, define set precision and recall for reference $Y$ and prediction $\widehat Y$ by

$$P_Y=\frac{|Y\cap\widehat Y|}{|\widehat Y|},\qquad R_Y=\frac{|Y\cap\widehat Y|}{|Y|},\qquad F1_Y=\frac{2|Y\cap\widehat Y|}{|Y|+|\widehat Y|}.$$

Apply separately to answer tuples ($Y=E_a$) and RDF triples ($Y=G_a$), respecting exact RDF term identity, answer roles and blank-node alignment. Graph recall measures exhaustive evidence coverage, not minimal sufficiency. Report extraneous and out-of-source triples; a graph containing fabricated evidence must not earn source-grounded credit. Empty-set conventions, macro/micro averaging and treatment of failed predictions must be preregistered. Report verified negatives separately instead of inflating evidence scores with empty graphs. Exact match and answer cardinality errors are complementary descriptors.

### Joint evidence, sufficiency and exhaustiveness

Let $R=\widehat G_a\cap G_{search}$ after consistent RDF-term alignment, retaining a separate count of invalid/out-of-source triples. The source-grounded supported answers are

$$E^{sup}=\operatorname{Ans}(T_i,R),\qquad V_T(R,i,a)=\mathbf1[a\in E^{sup}].$$

For positive references and nonempty predictions respectively,

$$R_{joint}=\frac{|E_a\cap E^{sup}|}{|E_a|},\qquad P_{grounded}=\frac{|\widehat E_a\cap E^{sup}|}{|\widehat E_a|}.$$

Also report the proportion of predicted answers that are both correct and supported, using $|\widehat E_a\cap E_a\cap E^{sup}|/|\widehat E_a|$ when defined. A supported answer is not proof that the model used those facts internally. Re-execution recognizes alternative valid witnesses, whereas triple overlap alone can miss broken shared-variable joins.

For positive items, reference sufficiency means $E^{sup}=E_a$; predicted-answer grounding is evaluated separately. Exhaustiveness means $G_a\subseteq R$; exact graph recovery additionally excludes surplus triples. A strict subset of the reference graph may be sufficient. Distinguish the following diagnostic outcomes using exact answer correctness and reference sufficiency:

| | Sufficient reference evidence | Insufficient reference evidence |
|---|---|---|
| Correct answer set | Correct and supported | Correct without full reference support |
| Incorrect answer set | Evidence available, answer error | Combined failure |

These are observable outcome classes, not causal attributions to a unique internal reasoning step. Controlled interventions (branch omission, split join, wrong anchor, surplus noise) require an independent check of whether another complete match survives. For negatives, measure abstention/empty-answer correctness, false-answer rate and fabricated evidence separately. A failed search or empty retrieved graph is not proof that no source answer exists. Distinguish timeout, explicit abstention and returned empty set in system outputs.

### Evaluation profile

Do not collapse metrics into an overall score. Report entity/parameter grounding, answer accuracy/completeness, triple precision/recall, joint evidence sufficiency, evidence exhaustiveness, negative-question behavior, robustness to distractors, performance by family/topology/motif/template and graph-size bins, generalization by split, latency, memory and compute/human cost where relevant. Report sample sizes, undefined values, uncertainty and paired comparisons. Keep intrinsic dataset evaluation distinct from system performance and from training utility.

## 14. Running example (illustrative, not a new experiment)

Consider the ORG-style pattern with `?m org:member ?p`, `?m org:role ?r`, `?m org:organization ?d`, and `?m rdf:type org:Membership`. Let $A=\{?p,?r\}$, $I=\{?d\}$ and $Z=\{?m\}$, with no additional constraints. The input binds `?d` to a research department. The following uses illustrative IRIs, not an assertion about the exact historical fixture namespace:

```sparql
PREFIX org: <http://www.w3.org/ns/org#>
PREFIX ex: <https://example.org/>
SELECT DISTINCT ?p ?r WHERE {
  ?m org:member ?p ; org:role ?r ; org:organization ?d ;
     a org:Membership .
  VALUES ?d { ex:ResearchDepartment }
}
```

A candidate realization is “Who works in the Research Department, and what role do they hold there?” It is accepted only if its interpretation preserves the same membership join and intended type constraints. The reference answer relation contains person–role pairs, not independent person and role sets. The answer graph is the union of all complete instantiated four-triple witnesses. Repeated assignments may yield the same pair; shared triples are counted once. To reconstruct this graph, obtain full satisfying bindings including `?m`, not just the two-column DISTINCT answer projection. A department and role appearing on different memberships do not satisfy the shared assignment variable. A controlled negative can substitute an observed department/role combination with no joint match after exact source verification. This example motivates multi-variable projection, evidence completeness and join-sensitive validation without claiming the new features are already implemented.

## 15. Design-to-evidence boundary

| Stage | Reported state before this specification | Target or unresolved work |
|---|---|---|
| F1–F3 | Bounded RDF motif extraction, ORG/Nobel catalogues, graphical inspection reported. | Audit directed/undirected IDs and typing conventions; provisional connectivity restriction; broader domain/format and inference validation. |
| F4–F7 | Single-answer-variable BGP/VALUES contracts, positive grounding and individual witness reconstruction on fixtures. | Multi-column answers, verified negative generation, unique exhaustive public graph export and completeness at scale. |
| F8 | Capacity-aware formal sampling and distribution metrics; bounded guided exploration. | User-approved redistribution, graph-size profiles and quotas, joint constraints, final accepted-question composition. |
| F9–F10 | Deterministic canonical verbalization pilot: 41 candidate questions from 60 instances; human scores not established. | LLM reformulation, independent semantic parser, entailment validation, human modes and time measurement. |
| F11 | Exploration-graph concept from earlier work. | Configurable real distractors, nested contexts, independent difficulty and curriculum evaluation. |
| F12 | Internal artifacts and replay reports. | Final JSON/RDF schema, linked variants, configurable splits, rejected-item archive, rights-cleared public release. |
| F13 | Formal diagnostic controls; no established downstream training benefit. | Oracle-linking pipeline first, then end-to-end grounding; matched system evaluation and independent test questions. |

The reported formal composition trade-off on target A (mean TV 0.627 to 0.545 with guided exploration, mean yield 49.6 to 38.6 at a budget of 12 traversals) is local to the reported experiment. Its requested 1,000 items exceeded the output cap of 96. It does not demonstrate large-scale fulfilment or superiority. The 12-D candidate realization rate (41/60) does not establish linguistic correctness. Source: internal 12-C bis-C and 12-D reports as summarized in `RESEARCH-POSITIONING.md`, 1 December 2026. No software or baseline was independently rerun during the preparation of this specification.

## 16. Scientific positioning and reference material

This design combines established ideas rather than asserting that each is novel. The proposed resource contribution is the inspectable connection between instance-grounded contracts, requested and achieved benchmark composition, graph-size capacities and verifiable exhaustive evidence. Compare against same-snapshot baselines wherever feasible, including Maestro/Nobel, SciQA/ORKG and SynthKGQA/GTSQA for their respective purposes. A reconstructed witness index from a baseline query may yield equivalent diagnostic capabilities; test this explicitly. Training usefulness requires matched downstream experiments on independently authored held-out questions, not just intrinsic dataset quality.

### Standards and research references

- W3C, *RDF 1.1 Concepts and Abstract Syntax*, 2014, §3: https://www.w3.org/TR/rdf11-concepts/
- W3C, *SPARQL 1.1 Query Language*, 2013, §§18.2–18.3 and 18.5: https://www.w3.org/TR/sparql11-query/
- Neumann and Moerkotte, *Characteristic Sets: Accurate Cardinality Estimation for RDF Queries with Multiple Joins*, ICDE 2011. https://doi.org/10.1109/ICDE.2011.5767868
- Elseidy et al., *GraMi: Frequent Subgraph and Pattern Mining in a Single Large Graph*, PVLDB 2014. https://doi.org/10.14778/2732286.2732289
- Orogat and El-Roby, *Maestro: Automatic Generation of Comprehensive Benchmarks for Question Answering Over Knowledge Graphs*, 2023. https://doi.org/10.1145/3589322
- GrailQA, Gu et al., 2021: https://arxiv.org/abs/2011.07743
- CFQ, Keysers et al., 2020: https://arxiv.org/abs/1912.09713
- GrailQA++: https://aclanthology.org/2023.ijcnlp-main.58/
- GrailQAbility, *Do I have the Knowledge to Answer? Investigating Answerability of Knowledge Base Questions*, ACL 2023: https://aclanthology.org/2023.acl-long.576/
- SynthKGQA / GTSQA, *Ground-Truth Subgraphs for Better Training and Evaluation of Knowledge Graph Augmented LLMs*: https://arxiv.org/abs/2511.04473v4
- KGQAGen, *Diagnosing and Addressing Pitfalls in KG-RAG Datasets: Toward More Reliable Benchmarking*: https://doi.org/10.52202/085713-2274
- SciQA: https://doi.org/10.1038/s41598-023-33607-z ; archive https://doi.org/10.5281/zenodo.7744048

Research references above are inherited from the project literature review and are not newly verified in this drafting pass. For detailed comparative evidence and limitations, see the dated companion documents `RESEARCH-POSITIONING.md`, `RELATED-WORK.md`, `COMPARATIVE-MATRIX.md`, `RESEARCH-GAPS.md`, `BENCHMARK-SELECTION.md`, and the 30 November `METRICS.md`, `GENERATION-PARAMETERS.md`, `PARAMETER-METRIC-MATRIX.md` and `EXPERIMENTAL-PROTOCOL.md`. New metrics and changed reference units in this specification must be reconciled with that registry rather than silently reusing an existing metric ID with a different definition.

## 17. Open decisions and implementation audit

The design is consolidated, but the following are not established facts: precise connectivity and type-only eligibility (FQ2), inference regime (distinct from the graphical interface decision), exact canonical graph conventions, supported effective constraint language, negative candidate policy, validation fusion and thresholds, split grouping conflicts, empty-set metric conventions, and concrete JSON/RDF schema. Proposed conventions in this document (role-labelled anchor mappings, ordered answer columns, source-grounded prediction filtering and selection constraints) make the mathematics explicit and must be checked against the code and approved where they affect the public API. The final reference population requires complete answers and exhaustive graphs; budget-limited results must remain labelled partial. All experiments are to run locally without Slurm. No statement of completed implementation or public release follows from this specification.
