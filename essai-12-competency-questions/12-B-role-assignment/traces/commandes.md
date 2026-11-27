# Rejeu local

Depuis la racine du dépôt, avec Python 3.12.3, Poetry 2.5.2 et RDFLib 7.6.0. Le rejeu du JSON Schema utilise jsonschema 4.26.0, déjà installé dans le groupe Poetry `explorer`. Les clones, poids et environnements de RevOnt ne sont pas utilisés.

```sh
d=essai-12-competency-questions/12-B-role-assignment
git rev-parse HEAD
git tag --points-at HEAD
poetry check --lock

poetry run enabling-kgrag templates \
  --catalogue essai-09-pattern-extraction/integration/catalogues/org.json.gz \
  --pattern str-8ff4dea1f109124ae10b8271 --policy ranked --raw \
  --output /tmp/12b-org.json.gz

.venv/bin/python "$d/controles/rejouer.py"
.venv/bin/python -m unittest discover -s tests -p test_role_assignment.py -v
AUDIT_YAML_PATH=/tmp/09d-audit-yaml bash essai-11-dataset-composer/controles/historique.sh
poetry build --format wheel --output /tmp/12b-wheel
```

Le script historique accepte un PyYAML isolé. Sa commande d’installation avec les empreintes est documentée en 12-A. Le fichier Nobel intégral reste un prérequis local historique. Le rejeu utilise les mêmes seuils pour les trois politiques. Il lance chaque génération dans un processus local et contrôle les catalogues classés principaux sous deux graines `PYTHONHASHSEED`. Les durées et pics RSS varient avec le système. Les catalogues compressés rejoués sont comparés octet pour octet.
