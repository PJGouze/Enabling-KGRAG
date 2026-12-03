# Suivi Linux de l’essai 14-E

Le dataset étendu contient **108 instances, 216 formulations automatiquement acceptées et 432 quintuplets** sur ORG, ORG-negative, Nobel-small et Nobel-full. Les 312 quintuplets de l’essai Linux initial ont été comparés par identifiant et sont identiques dans les exports de supervision et d’évaluation. Les 78 rapports linguistiques initiaux ont été conservés à l’identique et leurs résultats reproduits hors mesures de temps et de mémoire. Les archives antérieures restent disponibles à leur emplacement d’origine. [Vérification](resultats.json) · [Manifest du dataset étendu](rejeu-14e/dataset/manifest.json)

## Restauration et comparaison des versions

La projection d’incidence archivée de l’essai 09 a permis de reconstruire les 43 881 triplets, y compris les types stockés à part. Le N-Triples reconstruit correspond octet pour octet au fichier historique. Son empreinte de graphe, indépendante de l’ordre des triplets, correspond à celle des références Nobel-full de 14-D. La capture SPARQL originale et l’ontologie ont également été restaurées après vérification de leur empreinte historique. Les trois sources restent locales. [Empreintes du snapshot](outputs/restored-snapshot.json) · [Empreintes des sources](resultats.json)

Le code linguistique courant correspond aux cinq fichiers de l’arbre Linux archivé `5fadfd2` qui ont été vérifiés. Par rapport au socle macOS 14-D `649779b`, 14-D bis ajoute les qualifications de catégories Nobel, leur résolution indépendante et une construction de phrase contrôlée supplémentaire. Le module de langage libre ajoute un chemin expérimental distinct. Le filtre de décision historique dans `pipeline.py` est identique. Le dépôt distant et les archives Git locales vérifiées ne fournissent aucune version macOS distincte de 14-D bis. Le rejeu Linux atteint les 108 instances et 216 formulations annoncées, mais une comparaison fichier par fichier avec un éventuel 14-D bis macOS reste ouverte. [Vérification du code](resultats.json)

Les 31 références Nobel-full ont été rejouées. Trente instances donnent 60 formulations acceptées. Pour le positif restant, les trois variantes satisfont les contrôles grammaticaux et formels, mais le contrôle référentiel détecte une divulgation de réponse et les rejette. Les routes de génération par LLM et d’annotation humaine restent des chantiers indépendants. F11 et F12 utilisent les formulations contrôlées acceptées. [Audit avant partitionnement](outputs/prepartition-audit.json)

## Audit avant partitionnement

Les taux sont calculés par instance, hors répétitions dues aux formulations ou aux contextes. Parmi les 46 instances de l’ensemble étendu portant une qualification de catégorie Nobel, 37 sont des négatifs et 9 des positifs. Les 32 instances avec un alias de prix opaque sont toutes positives dans cette population. Les associations existent à l’intérieur des deux snapshots Nobel.

| Périmètre | Phi, catégorie qualifiée et négatif | Phi, alias opaque et négatif |
|---|---:|---:|
| Linux initial | +0,734 | −0,402 |
| Étendu | +0,754 | −0,508 |
| Nobel-small | +0,769 | −0,769 |
| Nobel-full | +0,813 | −0,813 |

Une valeur phi positive indique une association avec la classe négative, et une valeur négative une association avec la classe positive. Les libellés peuvent donc servir d’indice de répondabilité indépendamment de la structure des réponses. L’audit recense 26 groupes de textes répétés entre instances dans la population initiale et 32 dans la population étendue. Aucun groupe n’associe des signatures de contrats ancrés différentes. Le jeu étendu contient 184 textes exacts distincts. [Audit par snapshot et groupes de collision](outputs/prepartition-audit.json)

Les exports JSON, JSONL et RDF passent l’aller-retour sur le lot étendu. Les contextes restent imbriqués et chaque réponse est vérifiée sur l’ensemble de son snapshot et sur ses contextes. Avec les cibles 264/84/84, les politiques par question et par instance sont réalisables. Les tailles exactes restent irréalisables par template, motif ou topologie. [Distributions et coûts](rejeu-14e/resultats.json) · [Audit des partitions](rejeu-14e/outputs/partition-audits.json)

## Dix contrôles historiques non réussis

| Causes initiales | Nombre | Rejeu |
|---|---:|---|
| Snapshot absent pour characteristic sets et multicentres | 2 | Passés avec le fichier exact restauré |
| Capture et ontologie Nobel absentes | 1 | Passé avec les fichiers exacts restaurés |
| Marqueur optionnel Explorer partagé avec l’interface | 2 | Corps de test non graphiques passés avec JSON Schema et Pillow déjà disponibles |
| Tests AppTest utilisant réellement Streamlit | 5 | Encore sautés, dépendance absente |

Le total passe à **169 contrôles réussis sur 174**, dont 156 sur code courant et 13 sur l’archive historique. Les cinq cas résolus relevaient de l’environnement. Aucun échec fonctionnel n’a été observé dans les contrôles exécutables. Le rejeu distinct de 12-D reproduit également 11 artefacts octet pour octet. Les cinq contrôles F11–F12 passent séparément. [Régression](outputs/regression-summary.json) · [Explorer hors GUI](outputs/explorer-non-gui.log) · [Rejeu 12-D](outputs/12d-replay.log) · [Tests F11–F12](outputs/dataset-tests.log)

## Replay from the repository root

```bash
study=essai-14-formal-framework-alignment/14-E-contexts-export-and-splitting
follow="$study/suivi-linux"
bis=essai-14-formal-framework-alignment/14-D-bis-free-form-validation
PYTHONPATH=src .venv/bin/python "$follow/controles/restore_snapshot.py"
PYTHONHASHSEED=0 PYTHONPATH=src .venv/bin/python "$bis/controles/experiment.py" \
  --output "$follow/rejeu-14d-bis"
PYTHONPATH=src .venv/bin/python "$follow/controles/prepare_population.py"
PYTHONHASHSEED=0 PYTHONPATH=src .venv/bin/python "$study/controles/study.py" \
  --reports "$follow/rejeu-14d-bis/merged-controlled-replay.json" --output "$follow/rejeu-14e"
```

The three restored Nobel files keep their original local paths. The controlled replay, merged population and the extended dataset stay in the local follow-up folders. The experimental model and human-review results remain independent.
