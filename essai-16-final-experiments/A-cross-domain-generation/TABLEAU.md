# Faisabilité et sorties

Chaque cellule donne les instances formelles sélectionnées, les instances automatiquement acceptées et les quintuplets exportés à deux contextes par formulation.

| Bras | Nobel-small | Wikidata | OpenCitations |
|---|---:|---:|---:|
| Structure | 12 → 12 → 48 | 12 → 0 → 0 | 12 → 3 → 12 |
| Taille de Ga | 12 → 11 → 44 | 12 → 0 → 0 | 12 → 3 → 12 |
| Multidimensionnel | 12 → 12 → 48 | 12 → 0 → 0 | 12 → 6 → 24 |
| Témoin d’intégration, hors comparaison | 6 → 6 → 24 | 6 → 0 → 0 | 6 → 2 → 8 |

| Coût de calcul indicatif | Nobel-small | Wikidata | OpenCitations |
|---|---:|---:|---:|
| Extraction des motifs | 1,72 s | 3,27 s | 0,08 s |
| Génération des templates | 3,21 s | 2,93 s | 1,85 s |
| Profilage, instanciation et Ga | 8,64 s | 2,34 s | 11,95 s |
| Somme des étapes instrumentées | 25,94 s | 10,19 s | 16,72 s |
| Pic RSS du processus | 142,6 Mio | 190,9 Mio | 103,2 Mio |

Ces mesures sont des observations locales sous budgets et volumes différents. Elles excluent le transfert des captures. Les temps détaillés, les compteurs d’intervention et la disponibilité par strate figurent dans les résultats. [Mesures](resultats.json)
