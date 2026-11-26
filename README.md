# Enabling-KGRAG

Enabling-KGRAG étudie la construction de jeux KGQA dont les réponses sont justifiées par des preuves RDF vérifiables. La représentation visée est le quintuplet `(q, E_q, E_a, G_a, G_q)`. Il associe la question, les entités de paramétrage, les entités réponses, les preuves RDF par réponse et le graphe de référence. Le [pilote Nobel](essai-08-macos-nobel/reconstruction-nobel/COMPTE-RENDU.md) illustre ce contrat avec trois exemples préparés à la main.

## Pipeline structurel v0.1.0

- Le **Pattern Extractor** charge Turtle ou N-Triples, combine Characteristic Sets orientés et composition multi-centres bornée, et exporte un catalogue JSON versionné. Le catalogue conserve les identités topologiques, relationnelles, sémantiques et enracinées. Les formes sheXer peuvent enrichir les profils.
- Le moteur de **preuves RDF** instancie les motifs SPARQL, vérifie les jointures, les types et les gardes, et recompte les supports sous budget. Les comptages exacts, bornes inférieures et valeurs inconnues ont des statuts distincts.
- Le **Semantic Pattern Explorer** utilise Streamlit et un bundle local Cytoscape.js. Il affiche l’inventaire du KG, le catalogue filtrable, l’inspecteur de motifs et les témoins.
- Le **Dataset Composer** sélectionne et pondère les motifs, compare les distributions, alloue les quotas par la méthode des plus forts restes et importe ou exporte des plans JSON. L’API et la CLI permettent le sampling RDF borné.

## Installation et lancement

Utiliser Python **3.12.3** et Poetry **2.5.2**. Depuis la racine du dépôt, hors environnement virtuel actif.

```sh
poetry env use /chemin/vers/python3.12
poetry check --lock
poetry install
poetry run enabling-kgrag --help

poetry install --with explorer
poetry run enabling-kgrag explore \
  --kg essai-02-queryfy-local/upstream/org.ttl \
  --catalogue essai-09-pattern-extraction/integration/catalogues/org.json.gz
```

Le moteur et les commandes structurelles fonctionnent avec l’installation de base. Le groupe historique `inference-locale` reste optionnel. Les workflows CUDA/Slurm conservent leurs [dépendances historiques](essai-02-queryfy-slurm/requirements.txt).

## Résultats du 26 novembre 2026

| KG | Motifs |
| --- | ---: |
| ORG | 185 |
| ORG négatif | 234 |
| Nobel-small | 4 201 |
| Nobel | 4 260 |

Nobel compte 109 topologies canoniques. Les essais ont validé 16 catalogues, 16 plans et 91 tests cumulés. Les trois scénarios Nobel allouent chacun 1 000 unités structurelles. La capacité de génération reste inconnue et le pipeline intégré a généré zéro question. Une exploration RDF tronquée borne la population à partir de laquelle les témoins sont tirés.

Le prochain essai **09-D/12 — RevOnt et Semantic Question Templates** étudiera la définition et l’instanciation des templates. La verbalisation, la validation linguistique et l’export final des quintuplets restent à développer.

- [Checkpoint et instructions de rejeu](docs/checkpoints/2026-11-26.md)
- [Catalogue et API](docs/catalogue.md)
- [Semantic Pattern Explorer](docs/explorer.md)
- [Dataset Composer et tutoriel Nobel](docs/sampling.md)

## Résultats du 25 novembre 2026

| Essai | Résultat |
| --- | --- |
| [04 — Pilote KGQA](essai-04-template-kgqa/COMPTE-RENDU.md) | Premier exemple de dataset à supervision sémantique. Le template SPARQL retrouve Charles Turner et son affectation sur les 71 triplets d’`org.ttl`. Les deux chemins de référence partagent cette affectation. |
| [05 — Reconstruction SPARQL](essai-05-q2forge/COMPTE-RENDU.md) | Le moteur commun instancie les motifs d’un fragment `SELECT` avec BGP et `VALUES`. Il reconstruit les quatre triplets de référence. Le contre-exemple de jointure confirme que deux branches présentes dans le graphe échouent comme preuve conjointe si elles passent par des affectations différentes. |
| [06 — Contexte ontologique et lexical](essai-06-q2forge-ontology/COMPTE-RENDU.md) | Un endpoint ontologique distinct débloque la sélection des classes et la génération de Q²Forge dans les deux langues testées. Le label seul laisse la sélection vide. Les propositions produites échouent à la validation syntaxique. |
| [07 — Diagnostic de Q²Forge](essai-07-q2forge-diagnostic/COMPTE-RENDU.md) | Le retrait des points après `PREFIX` rend quatre propositions sur huit exécutables, toutes sans liaison. En configuration D sur la question anglaise, une exécution native de Qwen 2.5 3B retrouve Charles et fournit une preuve stricte de douze triplets. |

La preuve native de Qwen **couvre** les quatre triplets de référence sur la même affectation. Le vérificateur d’**égalité stricte** rejette le surensemble, même après prise en compte du renommage du nœud anonyme. La requête utilise le libellé ajouté au rôle et le résultat porte sur une exécution. [Preuve et verdicts](essai-07-q2forge-diagnostic/preuves/qwen2.5-3b-D-en-1-finale.json)
