# Essai 01 — Queryfy sur `org.ttl`

| Étape | Statut | Trace |
| --- | --- | --- |
| Lecture du graphe | Réussie, 71 triplets | [rdf-sparql.log](outputs/rdf-sparql.log) |
| Exécution SPARQL | Réussie, contrôle de Charles et rejeu de l’entrée 11 | [rdf-sparql.log](outputs/rdf-sparql.log) |
| Génération de nouvelles questions | Bloquée au contrôle de compatibilité avant chargement du modèle, 0 question nouvelle | [diagnostic-calcul-terminal.log](outputs/diagnostic-calcul-terminal.log) |

## Machine et compatibilité

MacBook Air MacBookAir10,1, macOS 15.0 (24A335), arm64, Python 3.12.6. Apple M1 avec 8 cœurs CPU, dont 4 de performance et 4 d’efficacité, 8 cœurs GPU, 8 Go de mémoire unifiée et 58 Gio disponibles lors du relevé enregistré. macOS détecte Metal. PyTorch 2.15.0 exécute un calcul sur CPU et sur MPS hors sandbox. Dans le sandbox, le test MPS échoue faute d’accès au GPU. CUDA est absent de la compilation PyTorch dans les deux cas. [Relevé matériel](outputs/machine.log) · [Diagnostic sandbox](outputs/diagnostic-calcul.log)

Le premier appel à `AutoModelForCausalLM.from_pretrained` demande une quantification bitsandbytes FP4 avec double quantification, calcul FP16 et `device_map="auto"`. Les trois étapes d’inférence transfèrent ensuite les entrées vers `cuda` explicitement. Le test minimal de ce transfert donne `AssertionError: Torch not compiled with CUDA enabled`. Le précontrôle chronométré dans le sandbox a pris 5,680 s. Le pipeline a été écarté à ce stade, avant installation de la pile d’inférence, téléchargement de poids ou appel externe. Il n’y a donc ni temps de génération ni JSON de génération locale.

## Circuit des données

Dans la révision `e93c23bafd3eab1c159e19682f992d9b585842cc`, le README demande de régler `config.yaml` puis de lancer `python pipeline.py`. Le script accepte aussi le chemin de configuration en premier argument. Le constructeur lit le Turtle comme texte et le pipeline insère ce texte intégral dans les prompts de génération des questions, des réponses textuelles et des requêtes. Ensuite, le pipeline charge le fichier dans un graphe RDFLib, extrait le bloc de code des sorties, normalise la requête en supprimant notamment ses déclarations de préfixes et passe la chaîne à `Graph.query`. Les résultats ou erreurs sont enregistrés dans `05-sparql_queries_executed/merged.json`. [README](../essai-02-queryfy-local/upstream/README.md) · [Configuration des auteurs](../essai-02-queryfy-local/upstream/config.yaml) · [Pipeline](../essai-02-queryfy-local/upstream/pipeline.py)

## Reproduire depuis le dossier de l’essai

L’environnement isolé `.venv` est déjà présent. Pour le recréer dans une nouvelle copie de l’essai, utiliser Python 3.12 et les dépendances enregistrées.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Une fois l’environnement en place, relancer les deux commandes suivantes.

```sh
set -o pipefail
.venv/bin/python diagnostic_calcul.py 2>&1 | tee outputs/diagnostic-calcul-terminal.log
.venv/bin/python controle_rdf.py 2>&1 | tee outputs/rdf-sparql.log
```

Le contrôle écrit pour l’essai sélectionne `foaf:firstName` de `:charles` et retourne le littéral RDF `"Charles"`, sans langue ni datatype explicite dans RDFLib. Le dump montre aussi le rattachement de `:researchDep` à `:wonderOrg` et le rôle `:chiefResearchOfficer` de Charles.

Le **rejeu** utilise l’entrée 11 du jeu publié. OpenChat 3.6 a proposé la question, la requête et la réponse textuelle « Charles Turner:charles ». Le script soumet la requête nettoyée publiée à RDFLib avec les préfixes du graphe et retrouve le littéral `"Charles Turner"`, identique à la valeur publiée. La requête sélectionne la personne qui occupe le rôle demandé dans le service de recherche et concatène son prénom et son nom. La requête répond donc à la question. [Jeu publié](sources/full_dataset.json) · [Sortie locale](outputs/rdf-sparql.log)

## Plus petite adaptation pour un essai distinct

Utiliser un nœud Linux avec GPU NVIDIA et vérifier PyTorch CUDA et le backend 4 bits de bitsandbytes avant tout téléchargement de poids. Reprendre le modèle ouvert du YAML des auteurs, `microsoft/Phi-3-mini-128k-instruct`, avec `ttl_path: ./org.ttl`, `number_of_questions: 3` et `gpt_versions: []`. Lancer `python -u pipeline.py ../config-essai.yaml` depuis la copie amont dans l’environnement du nœud, en chronométrant et en capturant les deux flux. Pour cette révision, précréer `04-enriched_with_gpt/` dans le répertoire de lancement. Même avec la liste GPT vide, le code écrit un JSON dans ce dossier, alors que sa création est dans la branche réservée aux appels GPT. Ce contournement permet de tester le pipeline d’origine sans modifier son code.
