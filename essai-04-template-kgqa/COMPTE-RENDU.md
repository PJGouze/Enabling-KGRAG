# Pilote KGQA sur `org.ttl`

## Environnement Linux et rejeu

Poetry **2.5.2** gère le `.venv` racine sous Linux. `poetry check --lock` a réussi et `poetry run python` a confirmé l’interpréteur `Enabling-KGRAG/.venv/bin/python` et les versions **Python 3.12.3**, **RDFLib 7.6.0** et **pyparsing 3.3.3**. Les deux environnements virtuels, racine et pilote, sont ignorés par Git.

Si Poetry 2.5.2 est déjà installé, passer directement aux commandes de rejeu. Sinon, l’installer dans un environnement dédié.

```sh
/usr/bin/python3.12 -m venv "$HOME/.local/share/enabling-kgrag/poetry"
"$HOME/.local/share/enabling-kgrag/poetry/bin/python" -m pip install 'poetry==2.5.2'
export PATH="$HOME/.local/share/enabling-kgrag/poetry/bin:$PATH"
```

Depuis la racine du dépôt, hors d’un environnement virtuel actif, recréer l’environnement à partir du verrou et rejouer le pilote.

```sh
poetry env use /usr/bin/python3.12
poetry check --lock
poetry install
poetry run python -c 'import sys, rdflib, pyparsing; print(sys.executable); print(sys.version.split()[0], rdflib.__version__, pyparsing.__version__)'
poetry run python essai-01-queryfy/controle_rdf.py
poetry run python essai-04-template-kgqa/rejouer.py essai-04-template-kgqa/charles.json
```

Le SHA-256 mesuré du [graphe](../essai-02-queryfy-local/upstream/org.ttl) est `011030d318ee20e5b98be3c6c4a95f8ddd8219f91d6e6008f37d03cb2f936297`. Le rejeu local a compté **71 triplets**. Le contrôle de l’essai 01 a retrouvé le littéral `"Charles Turner"` au rejeu de la requête publiée. Ces mesures concordent avec l’audit. [Audit](../essai-03-audit-queryfy/resultats.json) · [Sortie historique du contrôle](../essai-01-queryfy/outputs/rdf-sparql.log)

Lors de la tentative hors ligne précédente, `python -m pip install --no-index rdflib==7.6.0` a renvoyé `No matching distribution found for rdflib==7.6.0`. Sous le bac à sable, `python -m pip install 'poetry>=2,<3'` a rencontré `[Errno -2] Name or service not known`, `poetry lock` a échoué avec `All attempts to connect to pypi.org failed` et `poetry install` avec `All attempts to connect to files.pythonhosted.org failed`. Les reprises avec accès réseau ont réussi. Le contrôle RDF et la requête KGQA ont ensuite été exécutés localement.

## Construction de la référence

Le [template](template.json) lie les URI `https://abc.def/ghi/chiefResearchOfficer` et `https://abc.def/ghi/researchDep`. Le libellé `Research Department` vient de `rdfs:label`. Le libellé `chief research officer` est fourni dans le [cas](charles.json), car le rôle n’a pas de libellé dans le graphe.

Le script compare la [requête archivée](charles.rq) au template instancié puis l’exécute. Il vérifie après exécution que l’unique URI cible distincte est `https://abc.def/ghi/charles` et conserve toutes ses affectations. Le même objet graphe sert à la requête et aux contrôles des triplets. Le [résultat SPARQL](charles.resultat.json) contient une ligne avec `?personne` de type `uri` et de valeur `https://abc.def/ghi/charles`, et `?affectation` de type `bnode`. Le [dataset](charles.dataset.json) contient la question, l’entité cible, l’ensemble de chemins `Answers` et les verdicts des contrôles.

Chaque ensemble dans `Answers` contient un chemin `role`, un chemin `departement` et le triplet `type` de l’affectation. Les deux chemins commencent par parcourir à rebours le lien vers le rôle ou le département, puis suivent `org:member` vers la personne. Les triplets JSON gardent l’ordre RDF sujet, prédicat, objet. L’identifiant `bnode` est local à l’exemple et préserve le nœud partagé. La comparaison accepte tout renommage cohérent par isomorphisme RDF.

| Contrôle | Statut sous Linux |
| --- | --- |
| URI obtenue par SPARQL, présence des triplets et motif complet par affectation | Validés pour l’unique liaison |
| Équivalence après renommage du nœud anonyme | Confirmée |
| Suppression du chemin département | Rejetée |
| Substitution du nœud d’une autre affectation dans le chemin département | Rejetée. Le contrôle a utilisé les deux affectations obtenues pour le rôle `researcher` à `researchDep`. |

## Extraction

L’[entrée d’évaluation](entree-extraction.json) contient la question et la référence au graphe Turtle local, à résoudre depuis la racine du dépôt. Aucun extracteur de chemins RDF utilisable localement n’a été identifié. Aucun essai d’extraction n’a été lancé. Une sortie d’extraction doit fournir un objet JSON avec la clé `Answers` et les ensembles au format décrit ci-dessus. Le vérificateur compare les chemins et imprime un verdict JSON, avec un code de sortie de 1 en cas de rejet.

```sh
poetry run python essai-04-template-kgqa/verifier_extraction.py essai-04-template-kgqa/charles.dataset.json sortie-extraction.json
```
