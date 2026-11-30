# Metrics for KGQA benchmark evaluation

**Measurement specification · 30 November 2026**

Use M01–M14 to characterise examples or partitions, M15–M20 to diagnose benchmark construction and annotation, and M21–M24 only with a named system or reader. M25–M27 are additional intrinsic language, topic and leakage profiles. M28 is a system scoring rule. M17 also measures the *capacity of the source population*, before any dataset is sampled. A dataset can be described with system outcomes only as a conditional experiment. No composite quality score is defined.

**Units.** A template specifies roles without parameter values. A grounded instance fixes the snapshot, template and joint input tuple. One instance can have several answer terms, evidence bindings, distinct witness graphs and surface forms. “Item” means the unit named in each card; counts over questions must state whether paraphrases are included. Use exact RDF term equality with graph-scoped blank nodes unless a measure explicitly calls for structural isomorphism. Unknown, ineligible, timed out, intentionally empty and observed zero are distinct states. Frequency estimates over multiple graphs should show per-graph results before any weighted aggregate.

**Attribution.** Equations below standardise notation. “Published descriptor” denotes a statistic actually tabulated, even when the article did not name an index. Adaptations and project proposals are labelled explicitly. No originality claim follows from implementing a standard proportion, divergence or witness check. Source keys, public code links and project records appear in [RELATED-WORK.md](RELATED-WORK.md). P01–P12 refer to [GENERATION-PARAMETERS.md](GENERATION-PARAMETERS.md).

## M01 · Structural size and function profile

**Published descriptor.** GQ §7.2 Table 1; SS §4.4 Tables 11–12; CB §2.2 Fig. 3. [GQ](https://aclanthology.org/D16-1054.pdf) · [SS](https://doi.org/10.1007/s13740-021-00128-9) · [CB](https://vldb.org/pvldb/vol14/p2711-orogat.pdf)

**Definition and calculation.** For item i count relation edges eᵢ, BGP triple patterns tᵢ and operator indicators oᵢⱼ. Report histograms of e and t and fⱼ=Σᵢoᵢⱼ/N.

**Required data and procedure.** Parse formal queries, including explicit type triples in t. State whether modifiers and nested subqueries count. Count presence per query separately from token occurrences.

**Interpretation and limits.** More edges or operators describe syntactic burden. Type expansion can inflate t with identical topology. Multiple operators may co-occur.

**Implementation and local applicability.** CBench supplies analyzers. Available for local formal queries now; unsupported operators get an out-of-fragment label.

**Associated controls.** P02, P04, P05. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M02 · Canonical-form richness and schema breadth

**Published descriptor; local equivalence adapted.** GR Table 1 and canonical query-generation step; GQ §7.2. [GQ](https://aclanthology.org/D16-1054.pdf) · [GR](https://arxiv.org/pdf/2011.07743)

**Definition and calculation.** Rₖ=|{k(i):i∈D}| for canonical LF, relation, class or domain (union all labels for multivalued k).

**Required data and procedure.** Dereference schema identifiers in the fixed release; replace grounded values only as specified by the canonicalisation. Report counts at equal sample sizes or repeated subsamples.

**Interpretation and limits.** A larger count may only reflect more instances. The local topology, relational pattern and role-coloured template are three different k values.

**Implementation and local applicability.** GrailQA data and logical-form utilities. Use local IDs from 12-A/B for the adaptation; report missing domain labels.

**Associated controls.** P01, P02, P03, P04, P06. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M03 · Rooted isomorphism distribution

**Published.** GP §3.1–3.2 and Table 1; Appendix Table 7. [GP](https://aclanthology.org/2023.ijcnlp-main.58.pdf)

**Definition and calculation.** p(c)=Σᵢ1[κ(Gᵢ)=c]/N where κ preserves the answer root and paper-specific constraint structure.

**Required data and procedure.** Construct query graphs from logical forms, classify by root-preserving graph isomorphism, tabulate class counts and proportions. GP calls shapes with fewer than three relations simple.

**Interpretation and limits.** Two questions may have the same shape but different predicates, filters or cognitive difficulty. Equal simple/complex mass does not imply equal class mass.

**Implementation and local applicability.** GrailQA++ annotated data; general classifier availability unverified. A separate mapping is required from local canonical forms, especially cycles and typing edges.

**Associated controls.** P02, P03, P04, P06, P11. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M04 · Answer cardinality and answer type

**Published descriptors.** GQ §7.2 Table 1; SS §4 answer-type analysis, Table 16. [GQ](https://aclanthology.org/D16-1054.pdf) · [SS](https://doi.org/10.1007/s13740-021-00128-9)

**Definition and calculation.** aᵢ=|Ans(i)|; p(a=k)=Σ1[aᵢ=k]/N. For an answer-type scheme h, report p(h) analogously.

**Required data and procedure.** Execute against frozen G; preserve RDF datatypes, languages and term identity. Publish empty, singleton and multi-answer strata and explicit mixed/unknown types.

**Interpretation and limits.** An integer-valued answer of 3 counts as one answer. An empty answer may be intentional; a timeout is missing. Incomplete results yield lower bounds.

**Implementation and local applicability.** GraphQuestions answer data; SS analysis scripts not verified. 12-C has answer sets and completion flags; retain internal and portable views.

**Associated controls.** P01, P03, P04, P05, P07. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M05 · Paraphrase multiplicity

**Published descriptor; distributional summary adapted.** GQ §§6–7.2; GR Table 1 and paraphrase collection. [GQ](https://aclanthology.org/D16-1054.pdf) · [GR](https://arxiv.org/pdf/2011.07743)

**Definition and calculation.** For formal instance j, mⱼ=number of distinct attested surface strings; report distribution and Σmⱼ/J.

**Required data and procedure.** Group by fixed grounding and semantic contract. Normalise whitespace only for exact-string counts; count sentence paraphrases and entity aliases separately.

**Interpretation and limits.** Multiplicity measures volume, not semantic or stylistic variety. Replacing names across instances inflates counts if grounding is ignored.

**Implementation and local applicability.** GraphQuestions and GrailQA release paraphrase data. Local application needs surface variants with parent IDs.

**Associated controls.** P08, P09, P10. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M06 · Query commonness

**Published.** GQ §5 Commonness Checking, Eq. (1), Table 1. [GQ](https://aclanthology.org/D16-1054.pdf)

**Definition and calculation.** log p(q)=Σᵢ log p(i)+Σ꜀ log p(c)+Σᵣ log p(r), summed over multiset occurrences of individuals, classes and relations.

**Required data and procedure.** Replicate the source probability estimates from entity mentions, classes and relations; compute in log space. Record unseen components separately and declare smoothing if used.

**Interpretation and limits.** The product assumes independence, omits functions and favours shorter queries. Web mention frequency estimates salience, not a deployment question distribution.

**Implementation and local applicability.** GraphQuestions reports scores; exact historical frequency pipeline unverified. Defer local use without a comparable mention corpus; KG degree is a different proxy.

**Associated controls.** P01, P02, P05, P06. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M07 · Candidate ambiguity and lexical gap

**Published.** SS §4.2 Tables 7–8 and §4.3 Tables 9–10. [SS](https://doi.org/10.1007/s13740-021-00128-9)

**Definition and calculation.** For mention m, b(m)=|Candidates(m)|. Entity gap = unmatched gold entity references / eligible gold entity references. Evaluate a separate predicate gap against the relation-matching protocol.

**Required data and procedure.** Pin KG, language, label/alias index, tokenisation and linker. Count ambiguous mentions and distribution of b; align question mentions to entities/properties used in formal query.

**Interpretation and limits.** Candidate ambiguity depends on the index. A gap may be a valid synonym; a shared label need not make the whole question ambiguous.

**Implementation and local applicability.** SS compares its approach with external linkers; exact pipeline availability unverified. Local alias-index diagnostics are an adaptation; require annotated links for gold gap.

**Associated controls.** P01, P05, P08, P09. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M08 · Effective diversity

**Established statistic; KGQA application adapted.** Hill 1973, pp. 427–428, diversity-number definition and order-one limit. [H](https://doi.org/10.2307/1934352)

**Definition and calculation.** For positive masses pₖ, D₁=exp(−Σpₖ ln pₖ); D₀=number of occupied categories.

**Required data and procedure.** Count instances over one mutually exclusive vocabulary, normalise, then exponentiate Shannon entropy. Repeat for template, topology and answer-type alphabets.

**Interpretation and limits.** D₁ is the number of equally frequent categories with the same entropy. It suppresses rare tails and cannot establish workload representativeness; include D₀ and the sample size.

**Implementation and local applicability.** Direct histogram calculation; no paper-specific software needed. Available at all labelled local stages, with a new denominator at each.

**Associated controls.** P02, P03, P06, P07, P09. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M09 · Schema and composition novelty across partitions

**Published design; item-rate operationalisation.** GR generalization definitions and split construction; GP §4.2; S §4 Table 1 and App. B.1. [GR](https://arxiv.org/pdf/2011.07743) · [GP](https://aclanthology.org/2023.ijcnlp-main.58.pdf) · [S](https://arxiv.org/pdf/2511.04473v4)

**Definition and calculation.** For test item i let Sᵢ be its schema, U the training union and K the set of training composition IDs. zᵢ=1[Sᵢ∖U≠∅]; cᵢ=1[Sᵢ⊆U ∧ κᵢ∉K]. Report means. Also tabulate unseen rooted shape and unseen relation as separate flags.

**Required data and procedure.** Construct U and K solely on the training release; track held-out domains. Repeat schema audit with inverse relations closed under a documented map and report exclusions as in GP.

**Interpretation and limits.** Observed membership alone cannot certify IID sampling. Domain holdout, role-coloured novelty and novel topology answer different questions. Marginal novelty rates can overlap.

**Implementation and local applicability.** GrailQA levels and evaluator, GrailQA++ split, GTSQA metadata. Local split and inverse map require definition; count unmapped predicates.

**Associated controls.** P01, P02, P03, P08, P10. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M10 · Atom and compound divergence

**Published split metrics.** F §2, displayed definitions on p. 3; §4 Table 3; App. L.4. [F](https://arxiv.org/pdf/1912.09713)

**Definition and calculation.** Cα(p,q)=Σₖpₖ^α qₖ^(1−α); D_A=1−C₀.₅(F_A(train),F_A(test)); D_C=1−C₀.₁(F_C(train),F_C(test)).

**Required data and procedure.** Use empirical rule-atom frequencies and weighted derivation-DAG fragments. For each fragment occurrence the contribution discounts the most predictive strict superfragment; take the maximum occurrence weight in an example, then aggregate as in §2/App. L.4. Keep train first.

**Interpretation and limits.** The compound score is asymmetric. CFQ used D_A≤0.02 for MCD; the threshold is study-specific. Predicate counts and raw motif frequencies do not reproduce CFQ.

**Implementation and local applicability.** CFQ publishes splits/data; independent DBCA splitter available. Exact local replication needs derivation provenance; a predicate/motif divergence must be labelled an adaptation.

**Associated controls.** P02, P03, P04, P10. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M11 · Gold-answer correctness audit

**Published.** K §3.1 Table 1; Apps. B–C. [K](https://papers.nips.cc/paper_files/paper/2025/file/61a57ab030670598c4200b31100d254c-Paper-Datasets_and_Benchmarks_Track.pdf)

**Definition and calculation.** For audited items A, r=Σᵢ1[gold judged correct]/|A| under the stated rubric. With stratified selection, population estimate Σₕ(Nₕ/N)rₕ.

**Required data and procedure.** Independently inspect question, dated facts, intended answer and completeness. Preserve disagreements, undecidable cases, version drift and incomplete gold as separate outcomes. Weighted estimator is our design addition.

**Interpretation and limits.** An answer may be true in a KG and stale in the world. Different audit populations and denominators cannot be pooled by averaging percentages.

**Implementation and local applicability.** KGQAGen data/evaluator available; execution is not a human correctness audit. Apply after language generation; formal checks available earlier.

**Associated controls.** P01, P04, P05, P09, P11. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M12 · Human language quality and semantic match

**Published.** S §4, App. B.2 Tables 7–8. [S](https://arxiv.org/pdf/2511.04473v4)

**Definition and calculation.** For dimension d and category k, r_dk=ΣᵢΣⱼ1[yᵢⱼd=k]/number of observed ratings. Also report per-item dual acceptance and exact inter-rater agreement Σᵢ1[yᵢ₁d=yᵢ₂d]/n.

**Required data and procedure.** Two independent raters score fluency, unambiguity and question–SPARQL match. Preserve the original ordinal categories, including unsure when applicable. Report ratings by graph class and sampling weights for any population estimate.

**Interpretation and limits.** Rater severity and oversampling alter aggregate scores. An adjudicated pass rate is different from mean rating frequency. Grammatical fluency does not imply preservation of a shared variable.

**Implementation and local applicability.** Rubric and results in S; deploy a blinded local annotation form. Requires natural-language questions; no value should be imputed from templates.

**Associated controls.** P03, P04, P08, P09, P11. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M13 · Snapshot-relative redundancy

**Published concepts with distinct tests.** GQ §5 Query Minimization; S §3 and App. A.1, §4 test construction. [GQ](https://aclanthology.org/D16-1054.pdf) · [S](https://arxiv.org/pdf/2511.04473v4)

**Definition and calculation.** GQ-style test: redundant(i)=1[∃ admissible proper subquery Q′ : Ans_G(Q′)=Ans_G(Qᵢ)]. S tests sufficiency of reduced sets of question seeds in its answer-tree setting.

**Required data and procedure.** Declare allowed deletions; run full and reduced queries on the identical snapshot. For S preserve the seed/path semantics. Report uncompleted searches. Local branch-deletion sensitivity is an adaptation.

**Interpretation and limits.** Same denotation may be accidental. Removing a true language constraint can preserve answers. Single-edge deletion and seed minimality are not generally equivalent on cycles or existential joins.

**Implementation and local applicability.** SynthKGQA process_qa.py and process_utils.py; GQ minimisation procedure described. Apply controlled deletions to local conjunctive contracts, including a join-split counterexample.

**Associated controls.** P01, P02, P04, P05, P09. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M14 · Formal coverage against an enumerated universe

**Project operational measure; related to GR Table 1 breadth.** This framework; 12-B targeted reference coverage and 12-C bounded traversal. 

**Definition and calculation.** cov(D,U)=|{k(i):i∈D}∩U|/|U|, for declared nonempty U.

**Required data and procedure.** Freeze a versioned finite oracle, eligible catalogue or designer checklist independently of retained items. Count unique represented keys; publish uncovered keys, support unknowns and U type.

**Interpretation and limits.** Catalogue coverage does not estimate coverage of all possible questions. An oracle built from the submitted outputs is circular. Undefined for empty U.

**Implementation and local applicability.** Local join of IDs with oracle, no general metric implementation claimed. Available for reference templates; end-to-end coverage awaits validated QA.

**Associated controls.** P01, P02, P03, P04, P06, P07. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M15 · Quota discrepancy and absolute fulfilment

**Established total variation applied to a proposed generation audit.** This framework, target-to-output operationalisation; related control precedents GP §4 and F §4. [GP](https://aclanthology.org/2023.ijcnlp-main.58.pdf) · [F](https://arxiv.org/pdf/1912.09713)

**Definition and calculation.** TV(s,t)=½Σₕ|nₕ/N−tₕ|. Fulfilment=Σₕmin(nₕ,Qₕ)/ΣₕQₕ; deficits dₕ=max(0,Qₕ−nₕ).

**Required data and procedure.** Freeze requested integer quotas Q, target shares t and counting unit; record counts at plan, eligible, sampled and accepted stages. Log reallocations separately from the original target.

**Interpretation and limits.** TV undefined at zero output. A perfectly proportional tiny set can leave most slots empty. A capped traversal cannot prove infeasibility. Distinguish target rounding from filtering loss.

**Implementation and local applicability.** Project arithmetic over exported counts. Plan comparison available (11); realised formal-instance counts (12-C) require matching units; final QA remains to be measured.

**Associated controls.** P03, P05, P06, P07, P08, P09. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M16 · Reference-distribution discrepancy

**Established statistic; proposed use for representativeness.** This framework; related motivation GQ §5 Eq. 1, D §§3–4. [GQ](https://aclanthology.org/D16-1054.pdf)

**Definition and calculation.** TV_ref=½Σₕ|p_D(h)−p_ref(h)| over a common exhaustive partition, with an other/unknown bin.

**Required data and procedure.** Independently sample a target workload or specify a snapshot instance population and sampling weights. Compare in the same bins with uncertainty for both distributions.

**Interpretation and limits.** A uniform target over families and a snapshot frequency have different meanings. Without a workload sample, deployment representativeness is unidentified. Marginals can hide joint shifts.

**Implementation and local applicability.** Histogram calculation; user-workload evidence not supplied. Catalogue-relative discrepancy is possible with its explicitly conditional population.

**Associated controls.** P01, P05, P06, P07, P09. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M17 · Formal and portable capacity

**Project measure already used in 12-C.** I-C, “Audit et décisions”, “Portefeuilles” and reference controls. [I-C](https://chatgpt.com/library?file_id=libfile_3b18828486b48191929394c16bd6b874&account_id=personal)

**Definition and calculation.** C_f(T,G)=|{π_Iμ : μ satisfies T on G}|. C_p counts tuples whose inputs serialize with RDF identity preserved and whose complete nonempty answer sets are fully portable.

**Required data and procedure.** Deduplicate projected tuples. For I empty, the only possible tuple is (). State raw versus automorphism-quotiented count and traversal status. Use a lower bound for an incomplete enumeration; portability may remain unknown for incomplete answers.

**Interpretation and limits.** Marginal counts of input values cannot be multiplied when inputs correlate. Distinct contracts may produce identical answer sets. Portability is graph- and serialization-specific.

**Implementation and local applicability.** Implemented according to 12-C. Archive output/status and compare to an independent binding enumerator on small fixtures.

**Associated controls.** P01, P03, P04, P05, P07. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M18 · Witness multiplicity and joint validity

**Project diagnostic, based on I-A/I-C; compare S §3 and K §4.** I-A note and fixture table; I-C reference controls; this framework's release-level audit. [I-C](https://chatgpt.com/library?file_id=libfile_3b18828486b48191929394c16bd6b874&account_id=personal) · [I-A](https://chatgpt.com/library?file_id=libfile_c783cff2daf881918a0af9bb3df2ca8e&account_id=personal)

**Definition and calculation.** For answer a, W_a={μ satisfying T, extending i and projecting to a}. Report |W_a|, |{μ(P):μ∈W_a}| and joint-pass rate over annotated witnesses.

**Required data and procedure.** Check each witness against one common assignment, fixed inputs, constraints and answer. A complete witness graph may admit multiple bindings. Deduplicate graphs only under the declared RDF identity/bnode policy. Distinguish missing branch, split join, surplus and alternate valid witness.

**Interpretation and limits.** RDF membership alone cannot detect a broken join. Bounded search gives lower bounds; named graph scope and literal identity matter. Minimality is a separate test.

**Implementation and local applicability.** 12-A/C supply bindings and witnesses. Use exhaustive fixtures and an independent checker for release-level claims. Final linguistic faithfulness remains unaudited.

**Associated controls.** P01, P02, P03, P04, P05, P07, P11. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M19 · Paraphrase-family leakage

**Project operational diagnostic with published grouping precedent.** GQ §7.2 (same graph query grouped); GR split design. [GQ](https://aclanthology.org/D16-1054.pdf) · [GR](https://arxiv.org/pdf/2011.07743)

**Definition and calculation.** L=Σ_test 1[parent(i)∈Parents(train)]/N_test. Publish a separate analogous rate for exact surface hashes and for role-template IDs.

**Required data and procedure.** Group all paraphrases and regenerations of one grounded instance under a stable parent. If the split is intended to hold out templates, change the grouping key before assigning partitions.

**Interpretation and limits.** A repeated template in an intentionally IID split is expected. Lexical similarity alone cannot establish contamination. KGQA benchmark overlap does not quantify LLM pretraining leakage.

**Implementation and local applicability.** GraphQuestions documents grouping. Implementable from local parent and split manifests; requires released examples to check cross-surface duplication.

**Associated controls.** P05, P08, P10. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M20 · Generation-stage survival and failure profile

**Proposed process diagnostic.** This framework, motivated by S §4 final filtering and I-C completion flags. [S](https://arxiv.org/pdf/2511.04473v4) · [I-C](https://chatgpt.com/library?file_id=libfile_3b18828486b48191929394c16bd6b874&account_id=personal)

**Definition and calculation.** rₛₕ=n_pass(s,h)/n_enter(s,h) for the same unit; error rate eₛₕⱼ=n_error(s,h,j)/n_enter(s,h).

**Required data and procedure.** Record lineage, stage and mutually exclusive terminal disposition, with secondary error tags. For one-to-many expansion report child count separately. Keep rejected, unresolved and timed-out candidates.

**Interpretation and limits.** Purity among survivors can increase while coverage collapses. Censoring and duplicate parents invalidate naive products of stage rates.

**Implementation and local applicability.** Use 12-B/C status and trace exports now. Add language-stage and audit dispositions when available; no integrated result asserted.

**Associated controls.** P02, P03, P04, P05, P06, P07, P08, P09, P11. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M21 · Answer and logical-form performance

**Published system outcomes.** GR overall evaluation, Table 3; GP §5 Tables 2–4. [GR](https://arxiv.org/pdf/2011.07743) · [GP](https://aclanthology.org/2023.ijcnlp-main.58.pdf)

**Definition and calculation.** Per item answer F1=2|Y∩Ŷ|/(|Y|+|Ŷ|); report macro mean. LF-EM=mean 1[official matcher accepts predicted and gold LF].

**Required data and procedure.** Run a frozen parser/QA system and the release-specific equivalence and entity normalisation rules. Declare empty-set and invalid-output conventions. Stratify using intrinsic profiles.

**Interpretation and limits.** System rankings depend on gold completeness, evaluator and distribution. Execution-equivalent predictions can fail a structural LF matcher. These are not intrinsic dataset scores.

**Implementation and local applicability.** GrailQA evaluator available. Apply only after questions, frozen systems and test split exist.

**Associated controls.** P06, P09, P10, P11, P12. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M22 · Evidence retrieval precision and recall

**Published system outcomes; local multi-witness adaptation.** S §5, Table 2; App. B.1 Table 6 for a shortest-path comparison. [S](https://arxiv.org/pdf/2511.04473v4)

**Definition and calculation.** P=|R∩B|/|R| and recall=|R∩B|/|B| for retrieved triple set R and declared gold B. For alternatives locally, choose one admissible witness maximizing F1 and report its paired P and recall.

**Required data and procedure.** Fix retrieval budget, graph version and gold definition. For multiple required answers also report answer-wise values and coverage of complete witnesses. Empty denominators get explicit status.

**Interpretation and limits.** Unioning incompatible witnesses can reward impossible combinations; maximising over alternatives depends on completeness of gold. A larger retrieval budget can raise recall without improving precision.

**Implementation and local applicability.** SynthKGQA evaluation code and GTSQA gold available; 12-C supplies local witnesses. Requires an actual retriever for a performance score.

**Associated controls.** P02, P04, P05, P07, P11, P12. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M23 · Model-conditioned gold-evidence solvability

**Published diagnostic; system-conditioned.** S §4 final filtering, immediately before the human audit. [S](https://arxiv.org/pdf/2511.04473v4)

**Definition and calculation.** gᵢ=1[both attempts answer correctly with gold evidence]. Report pass shares separately for paraphrased and fallback canonical wording with conditional denominators.

**Required data and procedure.** Fix model, prompt and decoding; test twice for paraphrase first, then canonical if needed. Retain pre-filter outputs to evaluate selection bias.

**Interpretation and limits.** Measures compatibility with a specific reader and settings. Perfect accuracy among selected rows is circular. Offline substitution changes the experiment.

**Implementation and local applicability.** Original protocol described in S; exact hosted model may be unavailable locally. Optional local analogue with a frozen model, never a surrogate for human fidelity.

**Associated controls.** P08, P09, P11, P12. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.

## M24 · Benchmark utility for diagnosing join errors

**Proposed paired system diagnostic.** This framework; I-A ORG split-join control, S §5 for retrieval context. [S](https://arxiv.org/pdf/2511.04473v4) · [I-A](https://chatgpt.com/library?file_id=libfile_c783cff2daf881918a0af9bb3df2ca8e&account_id=personal)

**Definition and calculation.** U=number of answer-correct predictions with no joint witness in retrieved R / number of answer-correct predictions with decidable evidence. Report joint outcome table as well.

**Required data and procedure.** Pair answer and evidence outcomes for the same system, case and budget. Check existence of an admissible witness in R per required answer, separating a missing branch from wrong co-reference. Report unresolved counts.

**Interpretation and limits.** A positive rate shows what answer-only scoring overlooks for this sample/system. It cannot establish universal dataset superiority or model use of the evidence. Undefined without eligible predictions.

**Implementation and local applicability.** 12-A/C can supply targeted fixtures. Needs retrieval predictions; no utility result claimed.

**Associated controls.** P02, P04, P07, P09, P11, P12. Links to controls identify opportunities for testing; direction and causal status are specified in the matrix.


## M25 · Syntactic variety conditional on graph pattern

**Published.** SS §4, Fig. 3 and Table 14. See the source register in RELATED-WORK.md.

**Definition and calculation.** For graph pattern c, V(c)=cardinality of the set of distinct normalised part-of-speech sequences among matched questions.

**Required data and procedure.** Assign each question a graph pattern and normalise its tagged sequence under the published convention. Retain count by pattern, number of matched questions and unresolved cases.

**Interpretation and limits.** Measures syntactic variation within a formal pattern. Larger samples and tagger errors can inflate richness; equal POS does not mean equal wording or meaning.

**Implementation and local applicability.** Paper describes processing; exact pipeline not verified. Future local language stage can store tagger version and publish matched-size curves.

**Associated controls.** P03, P08, P09.

## M26 · Semantic topic profile

**Published descriptor.** K §4, Fig. 2; SS Table 15 for ontology classes. See the source register in RELATED-WORK.md.

**Definition and calculation.** p(h)=n(h)/N when topic labels are exclusive. For multilabel ontology membership report per-class prevalence with denominator N and retain overlap.

**Required data and procedure.** Pin taxonomy, annotation policy and unassigned category. Count topics or classes at a named unit (question, entity or seed); never substitute one distribution silently for another.

**Interpretation and limits.** Broad topic mass can conceal a narrow set of predicates or templates. No inferred target distribution without an external sampling frame.

**Implementation and local applicability.** KGQAGen-10k and the reported plot are available; exact Fig. 2 analysis code unverified. Domain tagging on Nobel needs an explicit reference taxonomy.

**Associated controls.** P01, P02, P05, P06.

## M27 · Seed–answer overlap and circular-question rate

**Published diagnostic; local matching policy adapted.** S App. F, comparison with KGQAGen-10k. See the source register in RELATED-WORK.md.

**Definition and calculation.** Among eligible records, compute mean 1[generation seed ∈ gold answers] and separately mean 1[answer is explicitly disclosed in question].

**Required data and procedure.** Compare stable entity IDs in the first test. For the second, define exact/alias matching, inspect homonyms, and manually adjudicate apparent disclosures. Record whether the seed is exposed to the system.

**Interpretation and limits.** The generation seed and a mentioned question entity serve different purposes. A hidden seed equal to an answer creates a risk of leakage only if the evaluation exposes it. Multi-answer conventions affect results.

**Implementation and local applicability.** GTSQA and KGQAGen datasets are public. For local exports log generation provenance separately from fields visible to the retriever.

**Associated controls.** P03, P05, P08, P10, P12.

## M28 · LLM-assisted semantic match

**Published system evaluation rule.** K, LASM scoring description immediately before Table 7 (FreebaseQA). See the source register in RELATED-WORK.md.

**Definition and calculation.** A prediction–gold comparison succeeds if exact match succeeds or, after exact failure, the specified judge returns semantic equivalence. Aggregate the resulting matches with the chosen answer score.

**Required data and procedure.** Log exact matches, cases sent to the judge, judge decisions, model/version, prompt and answer-set matching rule. Audit homonyms and numeric units.

**Interpretation and limits.** LASM evaluates model outputs. It cannot by itself establish gold correctness. A change of judge or answer normalisation changes the estimand.

**Implementation and local applicability.** KGQAGen release contains baselines; a standalone tested reproduction of the Table 7 judge was not established here. Optional local sensitivity analysis conditional on a named reader/judge.

**Associated controls.** P09, P11, P12.

