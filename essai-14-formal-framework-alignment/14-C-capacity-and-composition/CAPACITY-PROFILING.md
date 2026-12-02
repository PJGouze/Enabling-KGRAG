# Capacity profiling

Each profile names a frozen snapshot and template. Joint input bindings are discovered with the existing Matcher and deduplicated by formal instance ID. Discovery may establish exact positive formal capacity even if the configured emission limit prevents verification of every reference. Reference construction and independent RDFLib verification use the 14-B budgets. An observed partial population carries a lower bound when its count is nonzero and unknown otherwise.

Positive and verified-negative histograms count distinct formal IDs. Each provides exact Ga triple counts and answer cardinalities before binning. Verified negatives have size zero and an empty answer relation. The negative capacity is scoped to the explicitly selected parent cohort and the configured finite substitution policy. A positive-only profile leaves negative capacity unknown. Profile closure applies to the selected populations in the recorded scope.

Portable capacity is computed after reference verification, term-level portability checks and replay of the compiled answer query. It reports positive, negative and total counts. An undecided portable candidate prevents an exact portable count. Complete template populations can feed exact histograms even when the optional bounded witness index is incomplete.

The GUI exposes counts and distributions by template. The same profile report feeds the CLI and the Python allocator. Timings and peak RSS are optional telemetry. The peak is the process high-water mark, including loaded graphs.
