# Essai 09-E/F — Comparaison

| Graphe | Triplets | Characteristic Sets communs | Composition intégrée | Union ancienne | Union intégrée | Intersection | Écart | Deux provenances |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| org | 71 | 29 | 185 | 185 | 185 | 185 | 0 | 29 |
| org-negatif | 75 | 29 | 234 | 234 | 234 | 234 | 0 | 29 |
| nobel-small | 3997 | 2187 | 2521 | 4231 | 4201 | 4201 | 30 | 507 |
| nobel | 43881 | 2305 | 2403 | 4370 | 4260 | 4260 | 110 | 448 |

| Contrôle | Résultat |
|---|---|
| N01 à N04 et année–catégorie | Motifs structurels présents et trois preuves par requête de référence, sur les deux graphes Nobel |
| N04 | Cinq arcs découverts, huit triplets par preuve après paramétrage et contraintes historiques |
| Jointures négatives ORG et Curie | Zéro liaison |
| Synthétiques | Douze graphes, liaisons BGP et MNI conformes |
| Contrat JSON | 16 catalogues validés et tests positif/négatif du schéma |
| Non-régression | 54 tests historiques et 18 nouveaux réussis |
