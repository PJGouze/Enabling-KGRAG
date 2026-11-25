# Essai 05 — Reconstruction de preuves sémantiques depuis SPARQL

## Résultats confirmés

Sur le graphe original de **71 triplets**, la reconstruction stricte de `charles.rq` donne une solution, une affectation et quatre triplets. Les liaisons de rôle et de département viennent de `VALUES`. La preuve adaptée au format de l’essai 04 est équivalente à `Answers` modulo renommage du nœud anonyme. Le SHA-256 de la source est `011030d318ee20e5b98be3c6c4a95f8ddd8219f91d6e6008f37d03cb2f936297`. Les artefacts de l’essai 04 ont servi de référence en lecture. [Audit](audit-pilote.md) · [Preuves et contrôles](controles.json)

Le [graphe dérivé](org-jointure-negative.ttl) contient **75 triplets**. La requête conjointe renvoie zéro ligne. La requête sur le rôle renvoie une ligne et celle sur le département en renvoie trois. Charles apparaît dans les deux résultats sur deux nœuds différents. La fusion des deux branches conserve uniquement des triplets présents, mais échoue au contrôle de structure. Remplacer le nœud du département par celui du rôle donne une structure recevable dont le triplet `org:organization` vers `researchDep` est absent du graphe. [Requêtes](requetes/) · [Tableau](TABLEAU.md)

## Portée du prototype

RDFLib traduit la requête en algèbre. Le moteur relève les motifs BGP, les constantes, les tables `VALUES` et les variables répétées. Il rejoue la requête avec une projection élargie aux variables des triplets et compare le multiensemble des solutions visibles à celui de la projection originale. Il exporte une preuve par ligne et contrôle chacun de ses triplets contre le graphe. Une preuve peut être répétée si la requête produit des liaisons répétées. Les identifiants de nœuds anonymes sont locaux à l’export.

Le fragment accepte `SELECT`, les conjonctions de triplets, `VALUES` et `ORDER BY` sur des variables. Il rejette les sous-requêtes, les chemins SPARQL, les nœuds anonymes écrits dans le motif, les graphes nommés, `FROM`, `SERVICE`, `FILTER`, `OPTIONAL`, `UNION`, `MINUS`, `BIND`, les agrégats, `DISTINCT`, `REDUCED`, `LIMIT` et `OFFSET`. Les tables `VALUES` et l’ordre de tri ne sont pas des faits RDF. Ils restent des éléments de la requête. La preuve ne représente ni l’absence d’un fait ni la dépendance aux arguments d’un agrégat. L’adaptateur organisationnel et l’évaluateur de Charles sont extérieurs au moteur. [Prototype](reconstruction.py) · [Tests](test_reconstruction.py)

## Q²Forge sur Linux

Le backend Gen²KGBot a été audité et installé dans `.venv-backend` avec Python 3.12.3. Le dépôt amont recommande Python 3.12 et un environnement Conda. L’installation pip isole les dépendances nécessaires au scénario 5 et à son prétraitement, dont LangChain 0.3, LangGraph 0.3, RDFLib 7, SPARQLWrapper 2, FAISS CPU et spaCy. Le gel complet et le commit amont sont dans le manifeste. Le code du scénario valide la question, applique un NER anglais spécialisé, recherche les classes similaires, récupère le contexte associé, génère la requête et peut envoyer une erreur de syntaxe au modèle pour une nouvelle tentative. La CLI accepte `--question` et `--params`. Le lanceur de l’essai parcourt le même graphe LangGraph et archive les mises à jour de chaque nœud. [README amont](https://github.com/Wimmics/gen2kgbot/blob/b9ffc3c67947e2d6f2e67ad35769d8079d9c40cf/README.md) · [Scénario 5](https://github.com/Wimmics/gen2kgbot/blob/b9ffc3c67947e2d6f2e67ad35769d8079d9c40cf/app/scenarios/scenario_5/scenario_5.py)

Le backend prend en charge des modèles locaux via Ollama, par exemple Llama 3.2 et Gemma 3. Les embeddings locaux `nomic-embed-text` peuvent alimenter FAISS ou Chroma. Cet essai configure `llama3.2:1b` et `nomic-embed-text` avec FAISS sur la boucle locale. Le contexte envoyé au scénario est produit à partir de la question, de la description générale du graphe et du prétraitement. La requête de référence, les fichiers `Answers` et l’URI attendue restent du côté de l’évaluation. [Configuration utilisée](params-org.yml) · [Configuration amont](https://github.com/Wimmics/gen2kgbot/blob/b9ffc3c67947e2d6f2e67ad35769d8079d9c40cf/config/params.yml)

L’endpoint RDFLib en lecture seule a renvoyé 71 triplets et la même liaison Charles sur HTTP. Le prétraitement amont a trouvé six classes instanciées, zéro description de classe et zéro description de propriété. Sa requête de description requiert une déclaration `owl:Class` ou `rdfs:Class`, absente de l’ABox utilisée comme graphe et endpoint d’ontologie. Le calcul des embeddings avec Ollama a créé un index FAISS avec zéro document. Le routeur amont ne planifie aucun nœud de construction de contexte si la sélection de classes est vide. Un libellé sur `chiefResearchOfficer` seul ne résout pas cette absence de déclarations de classes. [Résultat HTTP](endpoint-reference.json) · [Prétraitement](pretraitement.log) · [Embeddings](embeddings.log) · [Code du prétraitement](https://github.com/Wimmics/gen2kgbot/blob/b9ffc3c67947e2d6f2e67ad35769d8079d9c40cf/app/preprocessing/gen_descriptions.py)

## Exécutions du scénario 5

Au premier lancement, `llama3.2:1b` a renvoyé `true` à la validation de la question. L’étape NER a échoué avec `[E050] Can't find model 'en_core_sci_lg'`. Après installation de `en_core_sci_lg 0.5.4` et de sa version compatible de spaCy, la seconde exécution a validé la question et extrait deux mentions. Elle a chargé l’index FAISS, trouvé zéro classe similaire et terminé avec un code de sortie 0 avant le nœud de génération. La version standard de FAISS a pris le relais quand le module AVX2 était absent. Les deux exécutions ont utilisé le graphe original sans enrichissement manuel. [Première trace](scenario-5-sans-ner.log) · [Trace complète du rejeu](scenario-5.log) · [Résultats structurés](resultats.json)

Aucune requête brute ou finale, tentative de correction, réponse SPARQL ou preuve issue d’une génération n’a été produite. Les critères d’évaluation de cette génération sont donc non évaluables. L’évaluateur a été exécuté sur la référence, et les tests couvrent aussi une requête valide qui retourne Charles avec une preuve dépourvue du type d’affectation. [Évaluation de la référence](evaluation-reference.json) · [Tests](test_reconstruction.py)

## Rejeu

Depuis la racine du dépôt, dans le Poetry existant.

```sh
poetry run python essai-05-q2forge/rejouer.py > essai-05-q2forge/controles.json
poetry run python -m unittest discover -s essai-05-q2forge -v
poetry run python essai-05-q2forge/endpoint.py
```

Installer [Ollama 0.40.18](https://github.com/ollama/ollama/releases/tag/v0.40.18) et démarrer le serveur dans un terminal séparé. Vérifier l’empreinte de l’archive et celles des manifestes des modèles avec `manifest.json`. Le téléchargement des poids se fait pendant l’installation. Dans les commandes qui suivent, `ollama` désigne le binaire de cette version.

```sh
OLLAMA_HOST=127.0.0.1:11434 OLLAMA_MODELS=/tmp/enabling-kgrag-ollama-models OLLAMA_NO_CLOUD=1 OLLAMA_MAX_LOADED_MODELS=1 ollama serve
```

Dans un autre terminal, télécharger les poids, préparer le backend depuis la racine du dépôt et exécuter le prétraitement, puis le scénario.

```sh
essai05="$PWD/essai-05-q2forge"
export OLLAMA_HOST=http://127.0.0.1:11434
ollama pull llama3.2:1b
ollama pull nomic-embed-text
git clone https://github.com/Wimmics/gen2kgbot.git /tmp/enabling-kgrag-gen2kgbot
git -C /tmp/enabling-kgrag-gen2kgbot checkout b9ffc3c67947e2d6f2e67ad35769d8079d9c40cf
/usr/bin/python3.12 -m venv "$essai05/.venv-backend"
"$essai05/.venv-backend/bin/python" -m pip install -r "$essai05/backend.freeze.txt"
cd /tmp/enabling-kgrag-gen2kgbot
export LANGSMITH_TRACING=false LANGCHAIN_TRACING_V2=false LANGFUSE_TRACING_ENABLED=false ANONYMIZED_TELEMETRY=false
"$essai05/.venv-backend/bin/python" -m app.preprocessing.gen_descriptions -p "$essai05/params-org.yml"
"$essai05/.venv-backend/bin/python" -m app.preprocessing.compute_embeddings -p "$essai05/params-org.yml" --model nomic-local --classes classes_with_instances_description.txt
PYTHONPATH="$PWD" "$essai05/.venv-backend/bin/python" "$essai05/scenario5.py" "$essai05/params-org.yml"
```

Une requête finale produite peut être évaluée depuis la racine en indiquant la variable projetée qui désigne la personne. L’évaluation rapporte séparément syntaxe, exécution, cible, contraintes, jointure, type et équivalence des ensembles. La preuve stricte ne reçoit aucun triplet ajouté après exécution.

```sh
poetry run python essai-05-q2forge/evaluer.py chemin/vers/requete-finale.rq --variable personne
```

## Suites à tester

Un essai séparé pourrait servir les ontologies ORG, FOAF et vCard dans un endpoint de schéma, conserver `org.ttl` comme graphe d’instances, puis mesurer si la sélection de classes déclenche la génération. Les versions, empreintes et conditions du schéma ajouté devraient être consignées. Un essai distinct avec le libellé du rôle pourrait ensuite mesurer l’effet de cet enrichissement lexical. Ces variantes restent des hypothèses expérimentales. Ce pilote établit la faisabilité de la reconstruction sur le fragment testé.
