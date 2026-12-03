# Distributions et attrition

| Population | Instances sélectionnées | Positifs acceptés | Négatifs acceptés | Formulations acceptées | Textes exacts uniques |
|---|---:|---:|---:|---:|---:|
| 14-D, historique complet | 109 | 58 | 4 | 124 | 98 |
| 14-D, trois snapshots disponibles | 78 | 42 | 4 | 92 | 66 |
| 14-D bis, même sous-ensemble | 78 | 48 | 30 | 156 | 130 |

Sur le sous-ensemble apparié, l'attrition passe de 32/78 à 0/78. Les strates de taille de `Ga`, d'arité et de topologie sont intégralement conservées au niveau instance. Le plus grand `Ga` accepté passe de 28 à 96 triplets. Les 31 cas de Nobel-full contiennent 20 positifs et 11 négatifs. Parmi eux, 16 positifs avaient été acceptés par 14-D. Les références sont conservées et les quotas demeurent ceux de l'échantillon initial. [Histogrammes complets](resultats.json)

Les identifiants de formulations dépendent de l'instance et du texte exact. Pour l'audit, NFKC, casse et espaces sont normalisés. Le rejeu donne 26 groupes de texte partagé entre plusieurs instances et zéro groupe associant des signatures de contrats ancrés différentes. Le calcul appliqué aux 124 formulations historiques donne également 26 groupes entre instances et zéro entre signatures. Ce contrôle permet de distinguer la diversité linguistique de la multiplicité des identifiants formels. La proportion de bigrammes distincts est d'environ 2,53 % après correction et de 2,80 % dans la baseline appariée. Les libellés récupérés élargissent la couverture sous une grammaire répétitive. [Résultats](resultats.json)

La somme des temps mesurés dans les 78 appels contrôlés est d'environ 0,28 s. Le pic RSS du processus est d'environ 85 Mio. La mesure par appel exclut le chargement des snapshots et la construction du lexique initial. RSS inclut l'ensemble du processus jusqu'à chaque appel. [Trace](outputs/controlled-replay.json)
