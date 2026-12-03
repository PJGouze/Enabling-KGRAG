# Analyse des échecs observés

| Cause | Observation |
|---|---|
| Couverture lexicale | Dix instances OpenCitations restent bloquées sur un terme non résolu. |
| Divulgation potentielle | Une instance Nobel est filtrée avant génération. Ce blocage est distinct d’un échec de résolution. |
| Ambiguïté | Le contrôle historique vise un homonyme. Le nouveau contrôle vise le rattachement d’un rôle dans la phrase, avec un verdict indéterminé. |
| Limitation du parseur | Une paraphrase fidèle hors grammaire s’abstient dans chaque suite. Plusieurs perturbations invalides sont indéterminées du seul point de vue du parseur. |
| Erreur de génération ou du juge LLM | Aucune exécution de ces composants sur le corpus courant. Les textes libres archivés du pilote conservent leur provenance. |

Les contrôles rédigés ajoutent des changements de rôle à terme constant, des paramètres permutés, des gardes omises, des formes littérales modifiées et une jointure cyclique à trois colonnes. Les négatifs fidèles et l’alias opaque sont représentés par des fixtures. Les cas à lexique incomplet proviennent du corpus gelé et restent inadmissibles aux appels de génération. [Détails](outputs/authored-controls.json) · [Population](outputs/M0-index.json)
