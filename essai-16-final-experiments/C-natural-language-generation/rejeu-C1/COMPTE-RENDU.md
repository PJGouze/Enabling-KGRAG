# Essai 16-C.1 — Rejeu expérimental

**Exécution bloquée avant la première inférence.** Le port 11434 a refusé la connexion sur IPv4 et IPv6 pour `/api/version` et `/api/tags`. Aucun exécutable Ollama ni répertoire de modèles n'a été trouvé aux emplacements usuels vérifiés. La liste des modèles, leurs révisions et quantifications restent inconnues. Le relevé brut des sondes figure dans `ollama-probe.json`.

## Environnement et budget

| Ressource | Observation |
|---|---|
| CPU | Intel Core Ultra 7 265U, x86-64, 14 processeurs logiques |
| RAM | 62 Gio au total, 52 Gio disponibles lors de l'inventaire, 8 Gio de swap |
| GPU | Contrôleur Intel Arrow Lake-U visible via PCI, périphériques d'accélération absents de l'environnement examiné |
| Paramètres par modèle | Modèle local déjà installé, température 0, limite de 192 tokens de sortie, délai de 100 s par appel, deux tentatives par instance et par méthode |
| Charge maximale | 240 requêtes d'inférence pour le pilote et les 32 contrôles, puis 1 200 pour les instances admissibles restantes |

Les besoins du serveur en RAM et en accélération dépendent du modèle, de sa quantification et du contexte. Le lanceur relève le temps mural et le pic RSS cumulatif du processus Python. Les traces historiques du client rapportent aussi les durées et compteurs de tokens quand Ollama les fournit. La mémoire du serveur et celle du GPU restent à mesurer sur l'hôte d'inférence.

## Vérifications hors ligne

Les 14 empreintes des fichiers sources gelés et les 25 empreintes du manifeste historique de 16-C concordent. Les 56 contrats natifs admissibles et les 168 projections de prompts ont été vérifiés avec le script existant. Les quatre tests de séparation des entrées ont réussi. L'audit porte sur les entrées construites et leur séparation. Le risque de divulgation dans les sorties reste à évaluer.

Le pilote utilise trois instances univariables des trois KG L2 et trois instances multivariables historiques. Il couvre six snapshots, quatre familles topologiques, des arités de un à trois et deux négatifs vérifiés. Ses identifiants sont figés avant toute inférence. Les 32 contrôles sont répartis entre 11 cas de développement de 14-D, cinq cas réservés de 14-D bis et 16 cas d'évaluation de 16-C. Ces deux derniers groupes ont déjà servi à des vérifications déterministes et restent gelés pour le rejeu.

## Rejeu et résultats

Depuis la racine du dépôt, sur un hôte où Ollama expose un modèle local, exécuter une fois par modèle avec un nouveau dossier de traces.

```bash
PYTHONPATH=src .venv/bin/python essai-16-final-experiments/C-natural-language-generation/rejeu-C1/replay.py \
  --model NOM_EXACT_DU_MODELE_LOCAL --output /tmp/16C1-traces
```

Le lanceur réutilise le générateur, les deux directions d'entailment, le parseur indépendant, la comparaison formelle et le budget de reformulation de 16-C. Il écrit les traces par instance et les verdicts des contrôles par groupe. Le pilote exige une génération exploitable pour les 18 couples méthode–instance, des appels de validation techniquement aboutis et au moins un contrat comparé avec un résultat déterminé. La règle d'acceptation historique demeure celle appliquée par le script de 16-C. Le passage au corpus complet réutilise les observations du pilote et inclut les 11 cas lexicalement bloqués dans le dénominateur de 67.

M0 reste la référence archivée avec 56 instances acceptées et 112 formulations acceptées. Pour M1–M3, la génération, les verdicts, la diversité, l'effet de la reformulation et l'attrition par strate sont non mesurés. Le complément d'annotation contient uniquement les colonnes du document historique. Les nouvelles formulations et l'annotation indépendante restent en attente.
