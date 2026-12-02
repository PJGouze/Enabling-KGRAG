from collections import Counter
import csv
from dataclasses import asdict
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import re
import subprocess
import sys

project = Path.cwd()
base = project / "essai-14-formal-framework-alignment/14-A-identities-and-multivariable-contracts"
audit = project / "essai-13-implementation-gap-analysis"
sys.path.insert(0, str(base / "controles"))
from experiment import GRAPHS, CONFIG

def digest(data):
    return sha256(data).hexdigest()

def checksum(path):
    return digest(path.read_bytes())

def get(path):
    return json.loads(path.read_bytes())

def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")

commands = get(base / "outputs/replay-commands.json") + get(base / "outputs/new-commands.json")
assert all(row["returncode"] == 0 for row in commands), commands
records = [json.loads(line) for line in (base / "outputs/instances.jsonl").read_text().splitlines()]
assert len(records) == 18 and all(row["complete"] and row["oracle_relation"] == "equal" for row in records)
counts = {}
for key in ("historical", "bis-a", "bis-c", "12d", "synthetic"):
    log = (base / "outputs" / (key + ".log")).read_text()
    n = sum(map(int, re.findall(r"^Ran (\d+) tests?", log, re.M)))
    counts[key] = {"passed": n, "failed": 0, "skipped": 0, "blocked": 0}
assert sum(counts[name]["passed"] for name in ("historical", "bis-a", "bis-c", "12d")) == 136
assert counts["synthetic"]["passed"] == 8

rows = []
for r in records:
    i = r["instance"]
    cols = i.get("answer_variables", [i.get("answer_variable")])
    rows.append({"fixture": r["fixture"], "case": r["case"],
                 "family": r["topology"]["family_id"], "columns": cols, "input": i["parameters"],
                 "tuples": i["answer_cardinality"], "oracle_tuples": r["oracle_tuples"],
                 "bindings": i["answer_rows_before_deduplication"], "witnesses": i["distinct_evidence_count"],
                 "completeness": i["completeness_status"], "validation": i["validation_status"]})
save(base / "resultats.json", {"historical_tests": {k:v for k,v in counts.items() if k != "synthetic"},
                            "new_tests": counts["synthetic"],
                            "fixture_cases": rows, "commands": commands,
                            "raw_orientation_counts": dict(zip(range(2, 7), (5,19,65,211,665))),
                            "early_attempts": {
                                "bis-a-initial": "Legacy witness checker had changed scalar calling convention. Compatibility restored.",
                                "synthetic-initial": "The schema initially rejected the new versioned template prefix. Fixed.",
                                "synthetic-catalogue-schema-initial": "The additional offline catalogue schema check initially addressed the subschema by a nonexistent $id. The test now resolves the catalogue relative reference locally.",
                                "experiment-initial": "The initial fixture loader tried to read an ORDER BY archive query with the strict intrinsic parser. Final replay binds the fixture IRIs directly."},
                            "scope": "Formal BGP/VALUES contracts. 18 completed comparisons against RDFLib, including one exact zero."})
table = ["# Contrôles sur fixtures", "",
         "| Fixture | Contrat | Colonnes | Paramètres | Tuples moteur / RDFLib | Liaisons | Témoins | Statut |",
         "|---|---|---|---:|---:|---:|---:|---|"]
for r in rows:
    table.append(f"| {r['fixture']} | {r['case']} | {' · '.join(r['columns'])} | {len(r['input'])} | {r['tuples']} / {r['oracle_tuples']} | {r['bindings']} | {r['witnesses']} | {r['validation']} |")
table.extend(["", "Les colonnes sont affichées dans l’ordre canonique exporté. Les cas exacts ont passé la comparaison d’ensembles avec RDFLib."])
(base / "TABLEAU.md").write_text("\n".join(table)+"\n")

matrix = get(audit / "IMPLEMENTATION-MATRIX.json")
updates = {
    "F2.05": ("PARTIALLY_IMPLEMENTED", "templates/catalogue.py:_typed_record",
                 "Witness-verified typed variant available alongside relational motif; bounded to first witnessed binding."),
    "F3.02": ("IMPLEMENTED_VERIFIED", "patterns/model.py:Pattern.topology_ids,_multigraph_id",
                 "Version 1 uses unordered endpoint pairs with aggregated multiplicities."),
    "F3.03": ("IMPLEMENTED_VERIFIED", "patterns/model.py:Pattern.topology_ids,_multigraph_id",
                 "Version 1 uses ordered endpoint pairs. The historical topology identifier remains available."),
    "F3.09": ("PARTIALLY_IMPLEMENTED", "explorer/app.py:inspector; templates/catalogue.py:generate_template_catalogue",
                 "Versioned topology and examined orientations visible. Full realization hierarchy remains future work."),
    "F4.01": ("IMPLEMENTED_VERIFIED", "templates/model.py:Template.__post_init__",
                 "Nonempty answer role and partition enforced at every supported arity."),
    "F4.02": ("IMPLEMENTED_VERIFIED", "templates/model.py:Template; templates/compilation.py:_render",
                 "Canonical columns and versioned tuple exchange verified. Automorphic slot names may interchange."),
    "F4.07": ("IMPLEMENTED_VERIFIED", "templates/role_assignment.py:orientation_counts,enumerate_orientations",
                 "New mode enumerates nonempty answer subsets with role-aware deduplication and explicit bounds."),
    "F4.08": ("PARTIALLY_IMPLEMENTED", "explorer/app.py:inspector; templates/catalogue.py:generate_template_catalogue",
                 "Examined canonical orientations expose technical statuses. Linguistic statuses and graph-dependent feasibility require further evaluation."),
    "F6.01": ("PARTIALLY_IMPLEMENTED", "templates/compilation.py:_render; templates/instantiation.py:instantiate_parameter",
                 "Multivariable contracts use DISTINCT. Historical scalar query text retains bag semantics with set conversion."),
    "F6.02": ("IMPLEMENTED_VERIFIED", "templates/instantiation.py:_answer_key,instantiate_parameter",
                 "Correlated tuple keys, not independent column sets."),
    "F6.03": ("IMPLEMENTED_VERIFIED", "templates/instance_model.py:answer_terms,term_key",
                 "Lexical forms, languages and snapshot blank nodes preserved in the correlated tuple tests."),
    "F7.02": ("PARTIALLY_IMPLEMENTED", "templates/instantiation.py:instantiate_parameter",
                 "Witnesses now indexed by ordered tuples. Existing export remains budgeted."),
    "F9.02": ("PARTIALLY_IMPLEMENTED", "verbalisation/contract.py:Grounding; verbalisation/__init__.py:verbalise",
                 "Grounding retains multiple columns and the canonical verbalizer abstains explicitly. Full frame coverage remains open."),
}
changed = set()
for row in matrix:
    key = row["Requirement ID"]
    if key not in updates:
        continue
    status, where, gap = updates[key]
    row["Status"] = status
    row["Source location"] = "; ".join("src/enabling_kgrag/" + item for item in where.split("; "))
    row["Test evidence"] = "14-A synthetic and fixture comparison logs (outputs/synthetic.log, outputs/experiment.log)."
    row["Gap"] = gap
    changed.add(key)
assert changed == updates.keys()
save(base / "IMPLEMENTATION-MATRIX-v2.json", matrix)
with (base / "IMPLEMENTATION-MATRIX-v2.csv").open("w", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=list(matrix[0]))
    writer.writeheader()
    writer.writerows(matrix)
with (base / "IMPLEMENTATION-MATRIX-v2.csv").open(newline="") as stream:
    assert list(csv.DictReader(stream)) == matrix

commit = subprocess.check_output(["git","rev-parse","HEAD"], text=True).strip()
assert commit == "d1c4ccdaec0ff7adb1ff51589b16840faf56a770"
framework = "docs/FORMAL-FRAMEWORK.md"
audit_refs = ["COMPTE-RENDU.md","manifest.json","IMPLEMENTATION-GAP.md","IMPLEMENTATION-MATRIX.json",
              "ARCHITECTURE.md","DEVELOPMENT-PLAN.md"]
technical = ["docs/catalogue.md","docs/question-templates.md","docs/question-role-assignment.md",
             "docs/template-instantiation.md","pyproject.toml","poetry.lock"]
locked_inputs = [part for part in GRAPHS.values()]
path_owl = "essai-08-macos-nobel/nobel/ontologies/nobel.rdf"
inputs = {p:checksum(project/p) for p in [framework,*locked_inputs,path_owl]}
inputs.update({str((audit/p).relative_to(project)): checksum(audit/p) for p in audit_refs})
inputs.update({p:digest(subprocess.check_output(["git","show",f"{commit}:{p}"])) for p in technical})
artifacts = {str(p.relative_to(base)):checksum(p) for p in sorted(base.rglob("*"))
             if p.is_file() and p.name != "manifest.json" and "__pycache__" not in p.parts}
graph_hashes = {}
for row in records:
    graph_hashes[row["fixture"]] = {"path":GRAPHS[row["fixture"]],
                                    "file_sha256":inputs[GRAPHS[row["fixture"]]],
                                    "graph_sha256":row["instance"]["graph_fingerprint"]}
changed_code = subprocess.check_output(["git","diff","--name-only","--","src","docs"],text=True).splitlines()
clone = Path(sys.argv[1])
builds = {p.name:checksum(p) for p in sorted((clone/"dist").iterdir()) if p.is_file()}
save(base/"manifest.json", {"date":"2026-12-02","start_commit":commit,
     "previous_report_head":"dfc10f5d157f5d2eeecf4d5125bf706d80c396a4",
     "head_difference":"d1c4ccd adds docs/FORMAL-FRAMEWORK.md only; no package changes.",
     "environment":{"platform":platform.platform(),"python":platform.python_version(),
                    "poetry":subprocess.check_output(["poetry","--version"],text=True).strip(),
                     **{p:version(p) for p in ["rdflib","pyparsing","jsonschema","streamlit","enabling-kgrag"]}},
     "reference_hashes_at_start_or_preserved":inputs,
     "graph_snapshots":graph_hashes,
     "configurations":{"fixture_instantiation":asdict(CONFIG),
                       "hash_seeds":[0,191],"12d_replay_seed":102,
                       "role_counts_test":{"max_parameters":7,"max_assignments":1000,"max_per_pattern":1000}},
     "commands":commands,
     "historical_dependency": {"PyYAML": "6.0.3", "wheel_sha256": "34d5fcd24b8445fadc33f9cf348c1047101756fd760b4dacb5c3e99755703310"},
     "updated_sources_sha256":{p:checksum(project/p) for p in changed_code},
     "build_artifact_sha256":builds, "artifact_sha256":artifacts})
assert all(checksum(base/p)==h for p,h in artifacts.items())
print("Verified",len(matrix),"matrix rows,",len(records),"fixture comparisons,",len(artifacts),"artifact hashes.")
