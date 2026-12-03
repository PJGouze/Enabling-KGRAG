# Generation and evaluation protocol

Use the frozen 16-C.0 pointers. The evaluator's private view contains the template, frozen reference, expected contract and lexical resolver. Each historic reference is checked against its digest before compiling any model payload. M0 reads the previously accepted controlled formulations. The three model arms use the first archived formulation as the M2 seed and the same public lexical labels for the corresponding instance.

| Method | Generator input |
|---|---|
| M1 | Surface Semantic Frame, ordered response positions, variable interpretation and public labels |
| M2 | The first archived controlled question and the same public labels |
| M3 | Instantiated SPARQL-style text, symbolic term legend and the same public labels |

M3 uses a textual SELECT, ordered projection, symbolic VALUES bindings, oriented triples and explicit GUARD lines. Constants are internally keyed by exact RDF identity and receive document-local symbols. The legend exposes their authorized surface labels by role. This representation preserves distinct constants that happen to spell the same way. It is not executed and does not expose graph identifiers, answer tuples, answerability, Ga or witness information.

The parser call receives the generated question alone. Public label resolution happens separately against the declared index. The evaluator compares its reconstructed contract with the native contract by canonical identity or demonstrated conjunctive equivalence. The entailment judge receives the question and a surface frame in both premise/hypothesis orders. Reference-aware disclosure checks and final release decisions stay in the evaluator. Neither model opinion nor equality of answers on one snapshot establishes semantic equivalence. The previously established release gate is preserved. Experimental model dispositions are archived separately.

The loop allows two attempts at most, with matched prediction limits of 192 tokens, temperature 0 and seeds 16 and 17. On rejection or abstention, only allowlisted diagnostic codes may be sent back. No true answer, graph evidence, private annotation, unrestricted error string or original reference identifier is sent as feedback. The first attempt is the no-retry arm. A missing output ends the loop as a technical outcome. Model names must exist in the local Ollama inventory before any generation request. The 11 lexical blockers are reported in the full denominator.

## Replay

From the repository root with the archived local files available.

```bash
exp=essai-16-final-experiments/C-natural-language-generation
PYTHONPATH=src .venv/bin/python "$exp/controles/study.py"
PYTHONPATH=src .venv/bin/python "$exp/controles/test_boundaries.py" -v
PYTHONPATH=src .venv/bin/python "$exp/controles/model_run.py" --verify-inputs
PYTHONPATH=src .venv/bin/python "$exp/controles/model_run.py" --model INSTALLED_MODEL
```

The optional model command targets loopback by default. It records model revisions, timings, attempts, directional assessments and independent parse dispositions for both suites. Its traces remain local. The offline verification command performs no model calls.

## Human pilot

Give the same 24-row CSV to two independent annotators using distinct anonymous codes. Do not send the coordinator key. In phase 1, each annotator records naturalness and fluency on a 1–5 scale, plus ambiguity. Lock these responses before phase 2. In phase 2, give each annotator the blind obligations packet by item ID, then record semantic fidelity on a 1–5 scale, unjustified presupposition and suspected answer disclosure. Use yes, no or unclear for the three flags. A suspected disclosure can be checked later by the coordinator with the private reference. Record elapsed seconds in each phase before adjudication.

The secure coordinator directory contains a source/decision key and a separate phase-2 packet. The questionnaire has 12 archived controlled texts, nine archived model texts and three authored controls. Archived model texts include one distinct rejected item and eight indeterminate items. One authored control supplies a second rejected item. This is a pilot of the scoring rubric, and its archived model samples are not observations from M1–M3 in this experiment.

Use the scorer after receiving two actual worksheets.

```bash
.venv/bin/python "$exp/controles/annotation_metrics.py" reviewer-a.csv reviewer-b.csv
```

Report paired counts, exact agreement, linearly weighted Cohen kappa for ordinal ratings and unweighted kappa for flags. Kappa is undefined when expected disagreement is zero. Report person-seconds per phase with counts of timing observations. No annotations or person-time observations are available in this run.
