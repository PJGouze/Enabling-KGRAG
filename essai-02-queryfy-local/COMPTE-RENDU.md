# Essai 02 — Queryfy sur Mac M1

Le graphe est la copie intégrale de l’essai 01, avec **71 triplets**. La source Queryfy est la révision `e93c23bafd3eab1c159e19682f992d9b585842cc`. SHA-256 de `org.ttl` :

```text
011030d318ee20e5b98be3c6c4a95f8ddd8219f91d6e6008f37d03cb2f936297
```

## Choix du modèle et adaptations

Le Mac dispose de 8 Gio de mémoire unifiée. Le relevé avant l’essai indiquait 36 % de mémoire libre selon `memory_pressure -Q` et 58 Gio de disque disponibles. Phi-3 Mini 128K compte 3,8 milliards de paramètres, soit environ 7,6 Go de poids seuls en float16. Je l’ai écarté au profit de TinyLlama 1.1B, dont le cache Hugging Face contenait déjà un fichier de poids de 2,0 Gio. Le cache Ollama contenait aussi Gemma 3 et Llama 3.2. [Relevé](outputs/memoire.log) · [Fiche Phi-3](https://huggingface.co/microsoft/Phi-3-mini-128k-instruct)

La copie locale réutilise une seule instance du modèle, sans bitsandbytes ni quantification, avec l’attention `eager`. Les entrées sont placées sur le même appareil que le modèle. Les exécutions utilisent **PyTorch MPS en float16**. Le lanceur accepte aussi `cpu` en float32. Les prompts Queryfy et le Turtle intégral sont conservés. Le décodage est glouton, avec 256 nouveaux tokens au maximum pour une réponse de génération de questions et 128 pour chacune des réponses et requêtes. `gpt_versions: []` désactive l’enrichissement et l’inférence lit les poids hors ligne. Les points de sauvegarde conservent les étapes partielles.

## TinyLlama

La génération courte sur MPS a terminé sur « Paris ». Le lot a duré **66,85 s** et a produit trois questions, trois réponses textuelles et trois requêtes brutes. Les trois requêtes avaient une clôture Markdown sans ouverture. L’extracteur Queryfy a retourné une chaîne vide et les trois exécutions ont échoué avec `Expected {SelectQuery | ConstructQuery | DescribeQuery | AskQuery}  (at char 0), (line:1, col:1)`.

J’ai conservé les sorties de ce premier lot et réexécuté les trois requêtes générées après extraction du texte SPARQL. Les trois s’exécutent et reviennent vides. Les motifs générés ne correspondent pas au schéma d’appartenance du graphe et les réponses textuelles attribuent aux services ou à leurs titulaires des responsabilités que le graphe ne décrit pas. [Tableau](outputs/tinyllama-mps/TABLEAU.md) · [Journal](outputs/tinyllama-mps/pipeline.log) · [JSON de la réexécution](outputs/tinyllama-mps/relecture-rdf.json)

Pour reproduire, depuis ce dossier dans le Terminal du Mac :

```sh
bash lancer.sh test mps fe8a4ea1ffedaf415f4da2f062534de366a451e6 TinyLlama/TinyLlama-1.1B-Chat-v1.0
QUERYFY_PIPELINE=pipeline-tinyllama.py bash lancer.sh pipeline mps fe8a4ea1ffedaf415f4da2f062534de366a451e6 config-tinyllama.yaml tinyllama-repro
.venv/bin/python relire-rdf.py outputs/tinyllama-repro > outputs/tinyllama-repro/relecture-rdf.json
.venv/bin/python tableau.py outputs/tinyllama-repro
```

L’environnement isolé est déjà installé dans `.venv`. Dans une autre copie, le recréer avec `python3 -m venv .venv` et `.venv/bin/python -m pip install -r requirements.txt`. Chaque lot exige un nouveau nom de sortie. [Dépendances](requirements.txt)

## Qwen2.5 0.5B

Pour vérifier le pipeline avec un deuxième modèle, j’ai téléchargé Qwen2.5 0.5B dans le cache de l’essai. Sa génération courte sur MPS a donné « Paris ». J’ai utilisé un extracteur qui accepte un bloc SPARQL fermé ou une requête ouverte et retire un éventuel point-virgule final. Il conserve les préfixes et les motifs générés. [Fiche Qwen](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) · [Téléchargement](outputs/telechargement-qwen.log) · [Test court](outputs/test-qwen.log)

| Exécution | Questions demandées | Questions obtenues | Requêtes brutes | RDFLib réussies | Résultats vides |
| --- | ---: | ---: | ---: | ---: | ---: |
| TinyLlama, extracteur d’origine | 3 | 3 | 3 | 0 | 0 |
| TinyLlama, réexécution des mêmes requêtes | — | — | 3 reprises | 3 | 3 |
| Qwen2.5, extracteur local | 3 | 3 | 3 | 1 | 1 |

Pour Qwen, deux requêtes ont échoué à l’analyse syntaxique. RDFLib signale `Expected end of text, found '='  (at char 207), (line:9, col:20)` et `Expected SelectQuery, found '?'  (at char 85), (line:4, col:37)`. Le temps écoulé figure en fin de journal. [Tableau avec appréciations](outputs/qwen-mps/TABLEAU.md) · [Journal](outputs/qwen-mps/pipeline.log) · [JSON RDFLib](outputs/qwen-mps/05-sparql_queries_executed/merged.json)

### Exemple complet produit localement

**Question** — What is the address of Charles Turner's home?

**Réponse du modèle** — `vcard:Home`.

**SPARQL proposé et exécuté** après retrait des délimiteurs Markdown :

```sparql
SELECT ?address WHERE {
  ?person vcard:hasAddress ?address .
  FILTER (strstarts(?address,"vcard:Home"))
}
```

**Résultat RDFLib** — `[]`, aucune ligne. La requête ne sélectionne pas Charles et filtre l’adresse comme si son type RDF était un préfixe textuel. Le graphe représente le domicile de Charles par un nœud anonyme de type `vcard:Home` dont le pays est `"UK"`. L’essai valide le parcours local de la génération à RDFLib. Les deux lots ont produit des exemples qui ne permettent pas de valider un benchmark KGQA.

### Reproduire le lot Qwen

```sh
export HF_HUB_CACHE="$PWD/model-cache"
bash lancer.sh test mps 7ae557604adf67be50417f59c2c2f167def9a775 Qwen/Qwen2.5-0.5B-Instruct
bash lancer.sh pipeline mps 7ae557604adf67be50417f59c2c2f167def9a775 config-qwen.yaml qwen-repro
.venv/bin/python tableau.py outputs/qwen-repro
```
