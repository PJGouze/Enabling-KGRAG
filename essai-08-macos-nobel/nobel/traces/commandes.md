# Journal d’acquisition

- Recherche locale avec `rg --files --hidden`, `rg -in nobel` et `find` sur les noms Nobel et extensions RDF, dans le dépôt, `../Enabling_KGRAG` et `../cluster`. Les fichiers RDF trouvés avant capture relevaient d’ORG et des ontologies associées.
- Consultation du portail officiel, des deux versions accessibles de la spécification, de l’interface SPARQL et de LOD Cloud. L’extraction des liens de la page HTML LOD Cloud a retrouvé `http://data.nobelprize.org/dump.nt`. La variante de la page LOD Cloud suffixée `.json` a retourné HTTP 404.
- Test du dump et de l’ancienne URI `/dataset` avec `curl -SL`. Les deux URI HTTPS ont servi des pages HTML de 663 octets. Le corps de la réponse du dump est joint.
- Requête `sources/instances.rq` testée avec `curl -G --data-urlencode query@sources/instances.rq` et les en-têtes Accept Turtle, RDF/XML, N-Triples et JSON-LD. Le service `/store/sparql` a répondu 406. Les en-têtes sont conservés.
- La même méthode GET, avec `Accept: application/sparql-results+json`, a exécuté `count.rq`, `graphes.rq`, `instances-select.rq` et `graphe-7.rq`. Les compteurs affichent 43 937 sur le graphe par défaut, 43 881 sur le graphe 6 et 56 sur le graphe 7. Le chargement des deux réponses SELECT a confirmé les deux comptes.
- `curl -fsSL -H 'Accept: application/rdf+xml' https://data.nobelprize.org/terms` a récupéré le fichier OWL de 7 306 octets. Les réponses instances, catalogue et OWL ne comportaient aucune redirection.
- `poetry run python acquisition.py` a converti la capture hors ligne. `poetry run python analyser.py` et `poetry run python -m unittest discover -s . -v` ont exécuté les analyses et les tests depuis le dossier Nobel. Les diagnostics RDFLib sur les dates mal formées sont archivés.
- Le premier contrôle octet pour octet de l’inventaire OWL a montré des identifiants RDFLib anonymes variables. La canonicalisation du schéma juste avant l’inventaire a corrigé cette variation.
- Le script 08-A `rejeu/lancer.sh` a été lancé avec un dossier de sortie temporaire et la roue PyYAML 6.0.3 déjà préparée. Le journal historique et les comparaisons sont archivés dans ce dossier.
- Une seconde acquisition via `poetry run python acquisition.py --telecharger --racine <répertoire-temporaire>` a confirmé l’identité des fichiers N-Triples canonique et OWL avec `cmp`.
