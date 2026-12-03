# Population et résultats

| Snapshot | Instances | Formulations | Quintuplets | Statut |
|---|---:|---:|---:|---|
| ORG | 17 | 34 | 68 | Vérifié |
| ORG-negative | 13 | 26 | 52 | Vérifié |
| Nobel-small | 48 | 96 | 192 | Vérifié |
| Nobel-full | 31 historiques | — | — | Snapshot et rapports 14-D bis absents |
| Total vérifié | 78 | 156 | 312 | 48 positifs et 30 négatifs |

| Vérification | Résultat |
|---|---|
| Référence inchangée et Ga exhaustif | 78 références vérifiées |
| Contextes positifs et négatifs | 156 contextes sur les 78 instances, chacun réutilisé pour deux formulations |
| Égalité des tuples sur G et Gq | Vérifiée sur tous les cas construits |
| Aller-retour de l'export | JSON, JSONL et RDF, pour les deux rôles |
| Séparation supervision/évaluation | Liste positive de champs à l'export et à l'import |
| Partitionnement exact | A, A robustesse et B atteignent 192/60/60 |
| Contrôles précédents | 164/174 passent |
| Nouveaux contrôles | 5 passent |

Les distributions et les mesures de temps, de mémoire et de stockage figurent dans les résultats. [Résultats et coûts](resultats.json)
