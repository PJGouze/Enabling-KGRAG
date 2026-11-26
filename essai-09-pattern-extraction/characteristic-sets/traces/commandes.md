# Journal de rejeu

- Bibliographie consultée dans le texte des auteurs et le dépôt bibliographique de la TUM. Les métadonnées de licence de Lothbrok-Java et la réponse 404 de GH-RDF3X sont archivées à partir de l’API GitHub.
- Analyse locale avec `PYTHONHASHSEED=0 .venv/bin/python essai-09-pattern-extraction/characteristic-sets/comparer.py` depuis la racine. Les avertissements RDFLib portent sur les dates partielles du Nobel préservées depuis 08-B.
- Le script historique `essai-08-macos-nobel/rejeu/lancer.sh` a été exécuté dans un répertoire temporaire avec `AUDIT_YAML_PATH` positionné sur PyYAML déjà préparé. Les cinq résultats historiques ont été comparés par `cmp`. Les suites 08-B, 08-C et 09-A ont ensuite été exécutées avec `poetry run python -m unittest discover -s <dossier> -v`.
- Les nouveaux tests ont été exécutés par `python -m unittest discover -s . -v` dans ce dossier, avec le venv principal. Les visualisations utilisent `dot -Tpng`.
