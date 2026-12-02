# Catalogue exchange format

The initial JSON format has schema version `0.1.0`. The [JSON Schema](../src/enabling_kgrag/catalogue/schema.json) uses Draft 2020-12 and is installed as package data. The experimental JSON catalogues use gzip compression. Decompression gives the same JSON document as a plain export.

## Document and graph records

- `kg` contains the source file SHA-256 when available and a graph SHA-256 over sorted canonical RDF terms. It also carries RDF counts, explicit classes, namespaces and parser warnings.
- `ontology` holds metadata for a separately parsed input, or `null`. Ontology triples do not enter the instance graph or proof reconstruction.
- `components`, `configuration`, `statistics` and `limits` describe the run, counts, budgets and truncation.
- `semantic_annotations` holds optional external profiling data, or `null`. An imported SHACL guard remains an observation, including any mismatch in its declared datatype.
- `patterns` contains normalized pattern objects. A pattern has a directed graph, identifiers, topology, provenance, possible roots, effective constraints, observed profiles, evidence, validation and reserved question roles.

In `graph`, nodes have a local `id`, an RDF `term` and a display `label`. Edges have an `id`, `source` and `target` referring to node IDs, the exact predicate IRI and a separate label. Edge kind distinguishes relation from effective type. Parallel edges and loops are retained. A term has `kind` and `value`. Literals carry explicit `datatype` and `language` when present. A node reference stays local to a pattern. Display labels and future layout coordinates have no effect on identities.

An evidence record contains a concrete binding keyed by variable name and its verified ground triples. Node kind, explicit types and labels observed at that binding live under `observed_profiles`. An effective constraint is represented in the abstract graph and separately identified as a constraint. A profile therefore does not make a witness type universal. Cardinalities are counts of observed outgoing triples on the witness. Optional sheXer statistics are kept with their native provenance.

## Identity and topology

| Field | Scope |
|---|---|
| `topology_id` | Directed topology with exact loop and parallel-arc multiplicity. Edge names and RDF constants are abstracted. |
| `structural_pattern_id` | Directed relation triples with exact predicate IRIs, constants and shared variables. |
| `semantic_pattern_id` | Includes effective type triples and supported guards. Observations are excluded. |
| `rooted_pattern_id` | Effective identity when a root is designated. An unrooted catalogue entry has `null` here and retains rooted identities in `possible_roots`. |
| `template_id` | Reserved and currently `null`. Question parameter and answer roles are reserved in the entry. |

Exact canonicalization operates modulo variable renaming and triple order. Root alternatives record the orbit of equivalent node positions, together with the count of distinct centers for that root. RDF IRIs remain distinct even when display labels agree.

The classifier uses the connected, undirected simple projection for the primary family and keeps direction-sensitive tags. A single non-loop edge is direct. A two-edge path is a chain and also gets a star tag. A shared incident center can define a star. Three vertices with all three pair connections form a triangle, and other connected shapes with a cycle are cycles. Acyclic paths with at least three edges are multi-center chains. Other connected acyclic branching shapes are trees. Loop, parallel, reciprocal and multi-center tags retain additional structure.

## Validation and explorer views

`witness_status` is independent of `support_status`. A verified witness establishes existence. An exact count may be zero. A partial result has a lower bound and leaves unfinished totals as `null`. An unknown result leaves the totals `null` even if a witness is known. The validation API reports budget exhaustion and validation errors separately. MNI counts the minimum number of distinct images of a variable across injective matches. BGP binding counts can include aliases between variables.

The knowledge graph overview can use `kg` and global statistics. An explorer can filter by topology, provenance and known support. An inspector can render the abstract directed graph with `graph_view()` and a concrete witness independently with `proof_view()`. The composer and dataset views can use reserved question roles and evidence references when later stages populate them. This format contains the information needed for those views without defining their layout or their interaction model.

## Versioned relational topology identities

`Pattern.topology_ids()` exposes `family_id`, `directed_topology_id`,
`undirected_topology_id` and `topology_identity_version`. Version 1 abstracts
predicate labels and vertex names/kinds while preserving vertex equality and arc
multiplicity. Directed identities count arcs per ordered endpoint pair. Undirected
identities count arcs per unordered pair, so two antiparallel arcs have the same
multiplicity as two parallel arcs. Loops stay on their original vertex and count
once per distinct RDF arc. RDFLib canonicalization labels the encoded multigraph
before hashing it. Explicit class constraints and guards are excluded from this
relational projection.

The archived motif `topology_id`, `structural_pattern_id` and
`semantic_pattern_id` retain their existing conventions. The new IDs are
exposed in the Explorer inspector and in multivariable-mode template catalogue
sources. Multivariable template and instance documents carry them directly.
