# Essai 08-A — Migration macOS et validation d’Enabling-KGRAG

**26 novembre 2026 · Verdict favorable pour l’essai 08-B.** Le noyau RDF et SPARQL fonctionne sur macOS ARM64 avec les versions de référence. Les 13 tests unitaires et les contrôles complémentaires ont réussi.

## État initial et synchronisation

L’audit a été réalisé à la racine du dépôt sur le MacBook Air M1, sous macOS 15.0 (24A335), avec 8 Gio de mémoire et 57 Gio disponibles au début. Le shell d’audit utilisait Python 3.12.6 de Homebrew en ARM64. `VIRTUAL_ENV` et `CONDA_DEFAULT_ENV` étaient vides. Le répertoire `.venv` était absent, donc sa provenance dans le terminal décrit par le ticket n’a pas pu être établie. Une session zsh interactive a également été contrôlée après désactivation de Conda et du virtualenv lorsqu’ils étaient actifs. La configuration Conda a été conservée.

`git fetch origin` puis `git pull --ff-only` ont confirmé que `main` était déjà à jour. Le commit initial, `origin/main` récupéré et le commit utilisé sont tous `5563e16359e20a2da90bb6da8871eacf70cad1ba`. Ce commit du 25 novembre contient les essais 04 à 07. Aucun commit local en avance, aucune divergence et aucune modification initiale n’ont été détectés.

## Environnement Python

Poetry 2.3.3 était installé sous `~/.local/bin`, hors du PATH initial. La version 2.5.2 était disponible sur PyPI et a été installée avec le Python Homebrew dans `~/.local/share/enabling-kgrag/poetry`. Son chemin a été ajouté à `~/.zshrc` après vérification des entrées existantes, puis vérifié dans une nouvelle session zsh. Ce chemin expose également le Python 3.12.6 du venv de Poetry comme Python de shell. Le projet utilise l’interpréteur 3.12.3 sélectionné par Poetry.

`pyproject.toml` exige précisément Python 3.12.3. Les versions 3.12.6 de Homebrew et 3.12.2 du framework système ne satisfaisaient pas ce pin. Après vérification des emplacements locaux, uv 0.13.10 a installé un CPython 3.12.3 natif depuis la distribution macOS aarch64 de Python Build Standalone. L’installation est isolée dans `~/.local/share/enabling-kgrag/python`.

```sh
export PATH="$HOME/.local/share/enabling-kgrag/poetry/bin:$PATH"
poetry check --lock
poetry env use "$HOME/.local/share/enabling-kgrag/python/cpython-3.12.3-macos-aarch64-none/bin/python3.12"
poetry install
poetry run python -m pip check
```

Les commandes ont créé le `.venv` local et installé RDFLib 7.6.0 et pyparsing 3.3.3. Le verrou original a été utilisé avec succès sur macOS. Les scripts déterministes 06 et 07 importent PyYAML depuis le groupe optionnel `inference-locale`. Seule la roue ARM64 de PyYAML 6.0.3 a été installée dans un répertoire temporaire pour le rejeu, avec contrôle des empreintes tirées de `poetry.lock`. Le groupe d’inférence complet et le backend Gen²KGBot restent non évalués.

## Ollama

L’application et son processus serveur étaient présents. La première interrogation depuis le bac à sable a renvoyé `Operation not permitted`. Une première vérification autorisée a émis un avertissement de connexion pour `ollama --version`, alors que la liste et les API répondaient. Le contrôle répété a répondu normalement et a confirmé la version 0.24.0 côté client et serveur.

| Modèle local | Taille |
|---|---:|
| `gemma3:4b` | 3,3 Go |
| `gemma3:1b` | 815 Mo |
| `llama3.2:latest` | 2,0 Go |

Qwen 2.5 3B est absent de l’inventaire local. Le contrôle de l’essai 07 a utilisé exclusivement sa requête SPARQL archivée. Aucune inférence et aucun téléchargement de modèle n’ont été lancés.

## Rejeu et intégrité

Le [tableau des contrôles](TABLEAU.md) et les [résultats](resultats.json) résument les vérifications. Le script extrait les entrées du commit contrôlé dans un répertoire temporaire, car les tests 05 et 06 réécrivent respectivement le graphe négatif et le graphe annoté. La requête Qwen a été exécutée sur le graphe D archivé avant ces écritures. Le test a retrouvé Charles Turner et les quatre triplets de référence dans une preuve de douze triplets. Le vérificateur d’égalité stricte a rejeté les huit triplets supplémentaires.

Le premier rejeu a terminé avec un avertissement de locale de `tar`, et `shasum` a échoué avec la locale initiale `C.UTF-8`. La locale `C` et le mode UTF-8 explicite de Python ont permis un second rejeu sans cet avertissement, avec des sorties JSON et SPARQL identiques. Les fichiers suivis du projet sont identiques au commit de départ.

Pour rejouer depuis la racine, après activation du chemin de Poetry et avec un nouveau répertoire de sortie dont le parent existe.

```sh
bash essai-08-macos-nobel/rejeu/lancer.sh essai-08-macos-nobel/rejeu/nouvelles-sorties
```

Le rejeu télécharge uniquement la roue PyYAML vérifiée si aucun emplacement temporaire préparé n’est fourni via `AUDIT_YAML_PATH`. Les commandes exécutées et les difficultés sont détaillées dans les [traces](traces/). Les artefacts de l’essai 08-A sont à revoir avant commit. Le travail sur le KG Nobel peut commencer dans le cadre de l’essai 08-B.
