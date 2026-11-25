# Enabling-KGRAG

Les scripts RDF utilisent Python 3.12.3 et Poetry 2.5.2. Depuis la racine du dépôt, avec Poetry 2 disponible dans le `PATH` et hors d’un environnement virtuel actif, exécuter les commandes suivantes.

```sh
poetry env use /usr/bin/python3.12
poetry check --lock
poetry install
poetry run python essai-04-template-kgqa/rejouer.py essai-04-template-kgqa/charles.json
```

`/usr/bin/python3.12` doit être en version 3.12.3. Le réglage local `poetry.toml` place l’environnement dans `.venv` à la racine. Les commandes d’installation de Poetry et les résultats du pilote figurent dans son [compte rendu](essai-04-template-kgqa/COMPTE-RENDU.md).

Les scripts d’inférence locale et le diagnostic PyTorch utilisent le groupe optionnel `inference-locale`, installable avec `poetry install --with inference-locale`. Ce groupe reprend les pins directs de l’essai local. L’expérience CUDA/Slurm conserve ses [dépendances propres](essai-02-queryfy-slurm/requirements.txt), dont les versions de PyTorch, Transformers et RDFLib diffèrent. Les fichiers de dépendances des essais restent disponibles pour la reproduction de leurs configurations historiques.

## Résultats du 25 novembre 2026

| Essai | Résultat |
| --- | --- |
| [04 — Pilote KGQA](essai-04-template-kgqa/COMPTE-RENDU.md) | Premier exemple de dataset à supervision sémantique. Le template SPARQL retrouve Charles Turner et son affectation sur les 71 triplets d’`org.ttl`. Les deux chemins de référence partagent cette affectation. |
| [05 — Reconstruction SPARQL](essai-05-q2forge/COMPTE-RENDU.md) | Le moteur commun instancie les motifs d’un fragment `SELECT` avec BGP et `VALUES`. Il reconstruit les quatre triplets de référence. Le contre-exemple de jointure confirme que deux branches présentes dans le graphe échouent comme preuve conjointe si elles passent par des affectations différentes. |
| [06 — Contexte ontologique et lexical](essai-06-q2forge-ontology/COMPTE-RENDU.md) | Un endpoint ontologique distinct débloque la sélection des classes et la génération de Q²Forge dans les deux langues testées. Le label seul laisse la sélection vide. Les propositions produites échouent à la validation syntaxique. |
| [07 — Diagnostic de Q²Forge](essai-07-q2forge-diagnostic/COMPTE-RENDU.md) | Le retrait des points après `PREFIX` rend quatre propositions sur huit exécutables, toutes sans liaison. En configuration D sur la question anglaise, une exécution native de Qwen 2.5 3B retrouve Charles et fournit une preuve stricte de douze triplets. |

La preuve native de Qwen **couvre** les quatre triplets de référence sur la même affectation. Le vérificateur d’**égalité stricte** rejette le surensemble, même après prise en compte du renommage du nœud anonyme. La requête utilise le libellé ajouté au rôle et le résultat porte sur une exécution. [Preuve et verdicts](essai-07-q2forge-diagnostic/preuves/qwen2.5-3b-D-en-1-finale.json)

L’investigation initiale de Q²Forge est clôturée. La prochaine étape est le transfert méthodologique sur Nobel.
