# Semantic Pattern Explorer

The Explorer is a local interface for loading an RDF graph, discovering patterns, inspecting evidence and preparing a shortlist. It runs on macOS ARM64 with Python 3.12.3 and the project's Poetry lock.

## Install and launch

```sh
poetry install --with explorer
poetry run enabling-kgrag explore
```

Open `http://127.0.0.1:8501` in a browser. Use `--port` to select another local port. The launcher binds to loopback and disables usage telemetry. Graph rendering uses a bundled JavaScript asset. A network connection is needed to fetch installation dependencies, while local exploration uses the installed assets and the files you open.

The core extraction and evidence CLI remains available after a normal `poetry install`. Streamlit and JSON Schema validation are in the optional `explorer` group.

## A short walkthrough

From the project checkout, preload the archived ORG example.

```sh
poetry run enabling-kgrag explore \
  --kg essai-02-queryfy-local/upstream/org.ttl \
  --catalogue essai-09-pattern-extraction/integration/catalogues/org.json.gz
```

1. **Knowledge Graph Overview.** Confirm that the RDF and catalogue fingerprints match. Review graph counts, explicit classes, used namespaces and parser diagnostics. To use your own data, open **Load local RDF or a catalogue** and upload Turtle, N-Triples or a catalogue in JSON or gzip JSON. An optional ontology uses the same RDF formats and stays separate. For Turtle that uses relative IRIs without an explicit base, use the original path with `--kg` to preserve its file base.
2. **Discover.** With an RDF graph loaded, open **Extraction configuration**. Enable Characteristic Sets, multi-center composition or both, choose the budgets, and press **Run extraction**. Each request shows its current stage and can be cancelled. The last successful extraction is cached for that graph, ontology, engine version and configuration in this session.
3. **Semantic Pattern Catalogue.** Browse the grid or table. The grid shows nine items at a time. Search by identifier, URI or label. **More filters** accepts topology, edge count, variable count, predicate, observed class, effective type, discovery method, literals and shared variables. Select **BGP bindings** or **Largest archived root count** before filtering by support. Counts that are unknown are excluded when a numeric minimum is entered. A known zero remains distinct from an unknown count.
4. **Pattern Inspector.** Choose a graph layer to see abstract topology, labeled relational and semantic edges, or an RDF witness. Select a node or edge for its exact RDF data. Drag to pan, use the zoom controls, or fit the graph. Circles represent variables, rounded rectangles represent IRIs, diamonds represent blank nodes and squares represent literals. Dashed arrowheads indicate effective type edges and thicker node outlines indicate shared variables. Observed types remain listed separately from effective constraints.
5. **Evidence Explorer.** Read the SPARQL pattern, variable assignments and actual ground triples. With the matching RDF loaded, the Explorer checks the witness against the graph. You can also ask for a bounded reconstruction. An archived witness establishes existence of the abstract motif. The UI does not assign question parameters or answer roles.
6. **Recount and select.** Use **Recalculate support** in the Inspector to count one pattern with independent binding, state and worker time limits. A distinguished root can be selected. The panel labels the scope of the last recount and separates binding count, distinct proofs, variable images, injective MNI, centers and lower bounds. Use **Select** on cards to build a shortlist, then export it from **Dataset Composer**. Filtering, page changes and view changes preserve the selection. Changing the graph fingerprint clears it.

## Limits and portability

Initial RDF parsing, fingerprinting and catalogue validation run in the application process. Browser uploads are capped at 64 MiB and catalogue JSON at 128 MiB uncompressed. Discovery, support and proof jobs run in child processes with a kill deadline that also applies if the browser disconnects. The RDFLib proof preflight remains an enumeration guard. The separate process deadline is the wall-clock boundary. Results from an interrupted worker are not reported as completed counts.

Primary topologies come from the catalogue. The separate **Directed cycle** indicator uses directed relation arcs and includes self-loops. A triangle in the undirected projection can have no directed cycle, as in Nobel N04. Parallel predicates retain their edge IDs. The figures do not imply semantic entailment.

The **Download portable metadata** action removes the path and parser-warning text from the metadata export while retaining counts and fingerprints. Archived catalogues may contain absolute source paths, exact RDF literals and diagnostics. Selection JSON contains the selection schema version, graph and catalogue fingerprints, engine version and structural pattern IDs. Review literal values, file-based RDF IRIs and rights before distributing real RDF, witnesses or screenshots.

## Dependencies and licensing

Streamlit 1.67.0 is Apache-2.0 and jsonschema 4.26.0 is MIT. Pillow 13.0.0, supplied by the locked explorer group, renders small previews and declares MIT-CMU. Cytoscape.js 3.33.1 is bundled with its MIT license file. PyVis and Playwright were used for evaluation only. Graphviz remains an external static renderer. The project release remains subject to the project's separate rights review. [Streamlit license](https://github.com/streamlit/streamlit/blob/develop/LICENSE) · [Cytoscape.js](https://js.cytoscape.org/)

The [Dataset Composer guide](sampling.md) describes bulk selections, quota strategies, support recounts and portable generation plans.
