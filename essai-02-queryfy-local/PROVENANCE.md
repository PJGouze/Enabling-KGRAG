# Source Queryfy et adaptation locale

Les fichiers du dossier `upstream/` proviennent du dépôt officiel [AKSW/LLMDatasetGenerator](https://github.com/AKSW/LLMDatasetGenerator), à la révision `e93c23bafd3eab1c159e19682f992d9b585842cc`. L’empreinte SHA-256 d’`upstream/org.ttl` est `011030d318ee20e5b98be3c6c4a95f8ddd8219f91d6e6008f37d03cb2f936297`. L’essai 01 lit ce même fichier. Son jeu de rejeu est une copie du fichier amont `paper/full_dataset.json` à la même révision.

Les deux variantes exécutées sont des fichiers ordinaires suivis dans le dépôt du projet. `pipeline-tinyllama.py` conserve l’extraction SPARQL d’origine. `pipeline.py` utilise l’extracteur local de `requete_locale.py`. Pour régénérer la seconde variante dans un fichier distinct et vérifier sa concordance, lancer depuis ce dossier :

```sh
sortie=$(mktemp)
python3 preparer-pipeline.py upstream/pipeline.py "$sortie"
python3 adapter-local.py "$sortie"
cmp pipeline.py "$sortie"
```

Le lanceur et les configurations utilisées sont détaillés dans le [compte rendu](COMPTE-RENDU.md). Les poids des modèles et l’environnement virtuel sont locaux à chaque machine.
