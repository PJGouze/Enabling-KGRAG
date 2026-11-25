# Essai 07 — Diagnostic syntaxique et sémantique de Q²Forge

## Résultat du diagnostic

Les huit propositions archivées de l’essai 06 proviennent de quatre exécutions de Gen²KGBot. Les comparaisons octet par octet confirment que les points après `PREFIX` étaient présents dans les réponses du modèle avant leur extraction. Le contexte initial contenait du Turtle, mais les traces ne permettent pas d’attribuer cette erreur au format du contexte. [Audit par proposition](audit-syntaxique.md) · [Traces et prompts](resultats.json)

La suppression exclusive des points rend **quatre propositions exécutables sur huit**, avec deux corps de requête distincts. Toutes renvoient zéro liaison et aucun ensemble de preuve. Les trois propositions anglaises conservent une erreur de grammaire, et la seconde tentative anglaise de D reproduit la même erreur que la première. La première tentative française de D conserve des accents graves excédentaires. Les quatre blocs exécutables ne relient ni le rôle ni le département attendus à une affectation typée avec la personne. Le retrait des points révèle donc deux obstacles distincts dans cette série, la grammaire SPARQL et la génération du motif RDF attendu. Les deux requêtes de contrôle retrouvent Charles avec une preuve équivalente à la référence. [Tableau](TABLEAU.md) · [Diffs](requetes/corrigees/) · [Évaluations](preuves/)

## Comparaison de modèles sur D en anglais

Le budget est d’une exécution par modèle et de **200 secondes** par exécution. La baseline `llama3.2:1b` est l’exécution D-en-1 déjà réalisée à l’essai 06. Elle avait le même délai et la même question. Les tentatives de correction restent à l’intérieur de chaque exécution. Les deux modèles supplémentaires sont `llama3.2:3b` et `qwen2.5:3b`, téléchargés et chargés par Ollama local. Leurs poids occupent environ 2,0 et 1,9 Go sur disque. La machine dispose de 62 Gio de RAM et l’inférence s’exécute sur CPU. [Catalogue Llama 3.2](https://ollama.com/library/llama3.2:3b) · [Catalogue Qwen 2.5](https://ollama.com/library/qwen2.5:3b) · [Inventaire local](traces/ollama-list.txt)

Les deux rejeux reprennent le scénario 5 au même commit, Nomic Embed Text, le NER `en_core_sci_lg`, l’index et les contextes de classes calculés pour D, ainsi que les mêmes graphes d’instances et de schéma. Une copie indépendante du cache D est utilisée par modèle. Le seul changement fonctionnel dans la configuration est le modèle de conversation, utilisé aux nœuds de validation, de génération et d’interprétation. La température est 0 et `top_p` vaut 0,95. Aucune graine de génération n’est fixée par la configuration amont. Le lanceur conserve `PYTHONHASHSEED=0`. L’URI cible, la requête de contrôle et `Answers` restent dans le vérificateur, exécuté après le scénario. [Manifeste](manifest.json)

Les deux exécutions Llama ont atteint le délai de 200 secondes avant de livrer une requête finale. Llama 3.2 3B a notamment produit `PREFIX org = …`, une erreur distincte des points de la baseline. Qwen 2.5 3B a terminé en **159,1 secondes** et produit une **requête finale native**, valide et exécutée sur D. Le CSV amont contient une ligne avec Charles, le rôle attendu et l’unité `researchDep`. La requête identifie le rôle et le département par leurs libellés. Une seule variable `?membership` porte les deux contraintes, le membre et le type `org:Membership`. Le client SPARQL amont a fourni le préfixe `rdfs:` lors de l’exécution HTTP. [Requête finale native](requetes/brutes/qwen2.5-3b-D-en-1-finale.rq) · [Requête soumise à l’endpoint](traces/endpoints.jsonl)

La reconstruction stricte de la finale Qwen contient **12 triplets distincts**, tous vérifiés dans D, dont le label ajouté du rôle. Elle contient les **quatre triplets** de la preuve de référence sur le même nœud anonyme. Le vérificateur d’égalité stricte rejette le surensemble. Un contrôle distinct recherche le sous-graphe de référence dans la preuve déjà instanciée et confirme son isomorphisme. La preuve stricte reste archivée intégralement. [Preuve stricte, liaisons RDF et couverture de la référence](preuves/qwen2.5-3b-D-en-1-finale.json)

Le texte hors Turtle des prompts initiaux est identique à celui de la baseline. Les graphes Turtle sont isomorphes et leur ordre de sérialisation varie. Avec une seule exécution par modèle, cette comparaison établit la faisabilité sur D et laisse ouverte l’attribution des différences au seul modèle.

## Rejeu

Utiliser l’environnement backend de l’essai 05 et l’Ollama local avec le cloud désactivé. Le dossier `donnees-D` est le cache produit à l’essai 06. Les empreintes permettent de contrôler son contenu avant le rejeu. Le lanceur démarre les deux endpoints sur la boucle locale. Pour auditer uniquement les huit propositions archivées, les deux commandes d’inférence et de téléchargement peuvent être omises.

```sh
backend=/tmp/enabling-kgrag-gen2kgbot
cache_d="$backend/donnees-D"
python_essai=essai-05-q2forge/.venv-backend/bin/python
ollama pull llama3.2:3b
ollama pull qwen2.5:3b
"$python_essai" essai-07-q2forge-diagnostic/comparer_modeles.py "$backend" "$cache_d" llama3.2:3b qwen2.5:3b
PYTHONPATH="$backend" "$python_essai" essai-07-q2forge-diagnostic/diagnostiquer.py
"$python_essai" essai-07-q2forge-diagnostic/tableau.py
"$python_essai" -m unittest discover -s essai-07-q2forge-diagnostic -v
```

La validité syntaxique est mesurée par le parseur RDFLib. L’exécutabilité est vérifiée séparément sur le graphe d’origine de la configuration et les liaisons sont exportées avec leurs types RDF. Les propositions intermédiaires sont évaluées individuellement. Une requête finale native exige que le scénario publie `last_generated_query`. Le diagnostic du motif évalue séparément la cible, le rôle, le département, la jointure et le type. La reconstruction stricte garde les seuls triplets instanciés par la requête et déclare les opérateurs hors fragment. Une preuve vide ne vaut pas confirmation du rattachement au graphe.

## Clôture et transfert vers Nobel

L’essai clôt l’investigation initiale de Q²Forge. Le cas positif établit qu’une requête native peut fournir tous les triplets de référence sur ce pilote. Le transfert vers Nobel conserve trois distinctions issues de l’essai, entre exécution et exactitude, entre couverture de la référence et équivalence stricte, et entre données d’origine et annotations nécessaires à la requête. Le résultat Qwen dépend d’un libellé ajouté et du fragment BGP pris en charge ici. La robustesse sur d’autres graphes, sur des contraintes différentes ou avec des opérateurs hors fragment reste à établir. Les quatre tests du diagnostic passent. [Tests](traces/tests.log)
