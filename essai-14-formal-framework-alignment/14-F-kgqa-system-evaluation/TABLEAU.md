# Résultats et dénominateurs

Les deux conditions EL donnent les mêmes comptes ci-dessous. Chaque ligne représente 108 instances et 216 formulations. Les colonnes de preuve portent sur 134 formulations positives attendues par condition.

| Graphe fourni au système | Exactes | Abstentions | Exactes avec preuve suffisante | Exactes avec preuve exhaustive |
|---|---:|---:|---:|---:|
| Premier contexte | 190/216 | 26 | 126/134 | 126/134 |
| Second contexte | 216/216 | 0 | 134/134 | 134/134 |
| KG complet | 216/216 | 0 | 134/134 | 134/134 |

| Contrôle | Résultat |
|---|---|
| Corpus de référence | 108 instances, 216 formulations, 432 contextes |
| Exécutions KGQA déterministes | 1 296, dont 1 244 réponses exécutées |
| Entity Linking | F1 terme 1,000 sur 106 instances avec paramètres, F1 rôle 0,698 |
| Mappage des rôles exact | 76/108 instances, questions globales incluses |
| Vérifications historiques | 174/179 passent, dont 13 sur l’archive historique |
| Nouveaux contrôles F13 | 6/6 passent |
| Modèle SPARQL local | Adaptateur vérifié sur fixture, évaluation du modèle bloquée |

Les taux de suffisance et d’exhaustivité calculés conditionnellement à une exécution positive s’élèvent à 100 % dans les trois conditions. Les comptes ci-dessus gardent les abstentions dans le dénominateur du corpus. Les métriques JSON et CSV rendent disponibles les dénominateurs et effectifs par dimension. [JSON](outputs/metrics.json) · [CSV](outputs/metrics.csv)
