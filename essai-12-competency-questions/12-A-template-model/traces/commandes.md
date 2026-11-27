# Rejeu local de l’essai 12-A

Depuis la racine Enabling-KGRAG avec Python 3.12.3. Le validateur Draft 2020-12 fait partie du groupe Poetry existant `explorer`. Le module de templates fonctionne sans ce groupe. Les scripts utilisent les données archivées, dont le fichier local Nobel intégral et les entrées 09-D.

```sh
git status --short
git rev-parse HEAD
git tag --points-at HEAD
poetry check --lock

d=essai-12-competency-questions/12-A-template-model
.venv/bin/python "$d/controles/rejouer.py"
.venv/bin/python -m unittest discover -s tests -p test_templates.py -v

.venv/bin/python -m pip install --target /tmp/09d-audit-yaml --require-hashes \
  --no-deps --only-binary=:all: -r essai-08-macos-nobel/rejeu/pyyaml-verrou.txt
AUDIT_YAML_PATH=/tmp/09d-audit-yaml bash essai-11-dataset-composer/controles/historique.sh

poetry build --format wheel --output /tmp/12a-wheel
```

Le rejeu écrit les fixtures versionnées, les obligations sémantiques, les deux projections SPARQL et les résultats. Le contrôle couvre les empreintes des graphes, la comparaison directe RDFLib, les requêtes historiques et les témoins figés Nobel, ainsi que les seize plans historiques. Les tests unitaires contiennent les petits motifs synthétiques et la comparaison entre processus sous trois valeurs de `PYTHONHASHSEED`.
