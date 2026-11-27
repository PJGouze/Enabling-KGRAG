# Rejeu local

Python 3.12.3, Poetry 2.5.2, RDFLib 7.6.0 sur macOS ARM64. La validation des schémas utilise jsonschema 4.26.0 déjà disponible dans le groupe Poetry existant. Les entrées Nobel et ORG sont celles des archives.

~~~sh
d=essai-12-competency-questions/12-C-instantiation
poetry check --lock
.venv/bin/python "$d/controles/rejouer.py"
.venv/bin/python "$d/controles/synthetiser.py"
.venv/bin/python -m unittest discover -s tests -p test_template_instantiation.py -v

.venv/bin/python -m pip install --target /tmp/09d-audit-yaml --require-hashes \
  --no-deps --only-binary=:all: -r essai-08-macos-nobel/rejeu/pyyaml-verrou.txt
AUDIT_YAML_PATH=/tmp/09d-audit-yaml bash essai-11-dataset-composer/controles/historique.sh

poetry run python -m enabling_kgrag.templates.instantiate_cli \
  --kg essai-02-queryfy-local/upstream/org.ttl \
  --templates essai-12-competency-questions/12-B-role-assignment/controles/org-exhaustive_bounded-references.json.gz \
  --output /tmp/12c-instances.jsonl --capacities /tmp/12c-capacites.jsonl
~~~

La CLI est un module séparé pour préserver l’empreinte du CLI 12-B. L’option --template sélectionne des identifiants précis et permet de rejouer des lots indépendants. L’expérience lance un processus par graphe et portefeuille. La durée inclut le chargement des entrées et l’évaluation du portefeuille. Le pic RSS concerne ce processus. Les mesures variables restent distinctes des artefacts des instances.
