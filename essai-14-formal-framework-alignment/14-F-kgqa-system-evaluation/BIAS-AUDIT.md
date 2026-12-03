# Audit des signaux de répondabilité

Le 14-E étendu contient 37 négatifs parmi les 46 instances portant une catégorie Nobel qualifiée et 32 positifs parmi les 32 instances à alias opaque de prix. La forme de l’alias est visible dans la question et peut donc fournir une information sur la classe, indépendamment de la récupération de connaissances. Certaines strates lexicales contiennent une seule classe. La comparaison par snapshot et forme d’alias figure dans la dimension `snapshot_alias` des métriques. [Audit avant partitionnement](../14-E-contexts-export-and-splitting/suivi-linux/outputs/prepartition-audit.json) · [Métriques](outputs/metrics.json)

Les sondes déterministes utilisent trois entrées possibles, la classe majoritaire du snapshot, la famille d’alias repérable dans la question ou la taille effective du contexte. Chaque estimation de majorité exclut toute la composante liée par instance, filiation ou texte normalisé. Les deux contextes sont traités séparément. En l’absence d’observations pour une valeur d’alias ou de taille, la sonde revient à la majorité du snapshot dans les composantes restantes. Cette procédure sert à l’analyse des indices et n’emploie aucune partition A–E pour l’entraînement de KGQA.

| Premier contexte | Majorité | Alias seul | Taille seule | KGQA |
|---|---:|---:|---:|---:|
| ORG, 17 instances | 76,5 % | 76,5 % | 76,5 % | 88,2 % |
| ORG-negative, 13 instances | 100 % | 100 % | 100 % | 84,6 % |
| Nobel-small, 48 instances | 0,0 % | 33,3 % | 4,2 % | 89,6 % |
| Nobel-full, 30 instances | 63,3 % | 53,3 % | 63,3 % | 86,7 % |

La table mesure la répondabilité sur toutes les instances, abstentions comprises. ORG-negative contient uniquement des références positives dans ce lot. Sur Nobel-small, les 26 négatifs rattachés par filiation changent la classe majoritaire lorsqu’on retire leur composante, ce qui explique le résultat de la sonde majoritaire. La faible performance de la sonde par alias dans ce protocole n’efface pas l’association descriptive de départ. Le rapport JSON détaille les rappels par classe et l’exactitude équilibrée lorsqu’elle est définie. [Données de l’audit](outputs/bias.json)

Le split B gelé de 14-E comporte des recouvrements de questions normalisées de 8, 4 et 8 entre paires de partitions, sans recouvrement de filiation ni fuite interdite par B. Les résultats F13 portent sur l’ensemble de la population contrôlée. [Audit du split](outputs/frozen-partition-audit.json)
