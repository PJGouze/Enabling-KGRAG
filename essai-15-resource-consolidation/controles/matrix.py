"""Audit each open v8 requirement and refresh stale release evidence."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
F = next((HERE.parent / "essai-14-formal-framework-alignment").glob("14-F-*"))
MATRIX = F / "IMPLEMENTATION-MATRIX-v8.json"

GAPS = {
    "F1.06": ("bounded_scope", "Assertion-only execution is adequate for a first core release. Define separate entailment regimes before comparing inferred graphs."),
    "F1.07": ("bounded_scope", "Use a single local Turtle or N-Triples graph. The RDF interchange format is a dataset representation, not a named-graph query engine."),
    "F2.05": ("bounded_scope", "Witness-verified typed variants use one selected witness. Retain the bound and avoid a typed-discovery completeness claim."),
    "F2.07": ("bounded_scope", "Connected BGP discovery is by design. Record disconnected motifs as out of scope for extraction."),
    "F2.08": ("bounded_scope", "Require a relational arc in discovery. Document type-only queries as outside the generated population."),
    "F2.09": ("bounded_scope", "Coverage of loops and parallel and antiparallel arcs is established for representation, with narrower discovery evidence."),
    "F3.04": ("contract_to_document", "Publish the guarded semantic identity and its version independently from topology and template IDs. A graph hash is not a semantic motif ID."),
    "F3.05": ("bounded_scope", "The export retains semantic pattern and template identifiers. Full navigability across separately produced catalogues remains open."),
    "F3.07": ("verified", "14-E links stable formulation IDs to formal instances and distinguishes them from context-record IDs. Linux extension preserved all original 312 quintuplets."),
    "F3.08": ("bounded_scope", "The default cutoff retains support-one patterns inside discovery budgets. Higher cutoffs and truncation can remove candidates upstream."),
    "F3.09": ("bounded_scope", "Catalogue orientations and evidence are individually accessible. Multi-artifact trace navigation through linguistic variants is incomplete."),
    "F4.04": ("bounded_scope", "The internal evaluator enforces supported RDF guards. Exports must retain guarded contracts even when portable SPARQL is unavailable."),
    "F4.08": ("bounded_scope", "Examined canonical orientations expose technical statuses. Report search truncation and graph-dependent feasibility separately."),
    "F5.10": ("contract_to_document", "14-D bis reports observed generated and accepted counts. These are not guarantees of realizable or linguistically accepted capacity."),
    "F6.01": ("bounded_scope", "Current multivariable projections preserve distinct tuple sets. Legacy scalar SPARQL can have bag semantics before normalization."),
    "F7.02": ("bounded_scope", "Ga and Ea can be exact while retained answer-to-witness provenance is bounded. Document both completeness levels."),
    "F8.10": ("research_followup", "Formal, generated and automatically accepted strata are present. Human acceptance and agreement remain unmeasured."),
    "F9.07": ("research_followup", "Generation, prediction and scoring have explicit data paths. Alias and grammar signatures leak class information or simplify recovery."),
    "F10.02": ("research_followup", "Local model adapters are implemented. An inventory-approved comparative run and model revision fingerprints are outstanding."),
    "F10.03": ("research_followup", "Controlled grammar entailment is checked. Free-form model verdicts require held-out calibration and human comparison."),
    "F10.04": ("research_followup", "The independent structured parse is bounded and fail-closed. Model semantic-parser accuracy remains unmeasured."),
    "F10.06": ("research_followup", "Reference-aware lexical and presupposition checks are heuristic. Measure false positives and false negatives before claiming coverage."),
    "F10.10": ("research_followup", "The blinded worksheet and coordinator key exist. No human annotation has been collected."),
    "F10.11": ("research_followup", "Review, correction and adjudication fields exist. Measure actual person-time and agreement."),
    "F12.12": ("release_blocker", "Full Nobel restored and checked. Redistribution, project license, public packaging and archival identifiers remain unresolved."),
    "F13.16": ("research_followup", "No approved training protocol uses the structural splits. Current overlap reports do not establish trained generalization."),
    "F13.17": ("bounded_scope", "Prediction and scoring elapsed times and process peak RSS are measured. Human effort and independent first-run costs are not measured."),
}

UPDATES = {
    "F9.06": "108 instances and 216 formulations automatically accepted across four recovered snapshots. One Nobel-full reference rejected for answer disclosure.",
    "F10.08": "216 controlled formulations automatically accepted across four snapshots. Model-only scores remain experimental and human validation is outstanding.",
    "F12.03": "Full Nobel source restored by exact file and graph fingerprints. All 432 versioned quintuplets carry the reference, snapshot and context provenance.",
    "F13.06": "14-F reports 76/108 exact technical role maps. Structural alignment independent of variable names gives 108/108 exact bindings on this controlled population.",
    "F13.21": "14-F reports instance-paired intervals. Experiment 15 adds lineage-component and text-collision-component sensitivity intervals.",
}


def main():
    matrix = json.loads(MATRIX.read_bytes())
    original = {row["Requirement ID"] for row in matrix if row["Status"] != "IMPLEMENTED_VERIFIED"}
    if set(GAPS) != original:
        raise ValueError(f"Unmatched v8 requirements: {set(GAPS) ^ original}")
    for row in matrix:
        ident = row["Requirement ID"]
        if ident in GAPS:
            state, gap = GAPS[ident]
            row["V8 Status"] = row["Status"]
            row["Release disposition"] = state
            row["Gap"] = gap
            if state == "verified":
                row["Status"] = "IMPLEMENTED_VERIFIED"
                row["Source location"] = "src/enabling_kgrag/dataset/records.py"
                row["Test evidence"] = "14-E suivi-linux/resultats.json and dataset manifest"
        if ident in UPDATES:
            row["Gap"] = UPDATES[ident]
            row["Test evidence"] = ("15 controles/scientific-audit.json" if ident.startswith("F13")
                                    else "14-E suivi-linux/outputs/prepartition-audit.json and extended manifest")
    (HERE / "IMPLEMENTATION-MATRIX-v9.json").write_text(json.dumps(matrix, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
