# Comparaison des politiques

## Budget principal

| Graphe | Politique | Motifs traités / total | Brut théorique | Examinés | Canoniques | Doublons | Compilables | Après politique | Retenus | Tests KG | Temps (s) | Pic RSS (Mio) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| org | exhaustive_bounded | 43/185 | 19700 | 4096 | 3641 | 455 | 3641 | 3641 | 320 | 3/3 | 1.08 | 62 |
| org | anchored | 43/185 | 19700 | 4096 | 3641 | 455 | 3641 | 1985 | 308 | 3/3 | 1.02 | 61 |
| org | ranked | 43/185 | 19700 | 4096 | 3641 | 455 | 3641 | 3641 | 320 | 3/3 | 1.11 | 71 |
| org-negatif | exhaustive_bounded | 42/234 | 26224 | 4096 | 3683 | 413 | 3683 | 3683 | 320 | 3/3 | 1.13 | 68 |
| org-negatif | anchored | 42/234 | 26224 | 4096 | 3683 | 413 | 3683 | 1954 | 284 | 3/3 | 0.99 | 66 |
| org-negatif | ranked | 42/234 | 26224 | 4096 | 3683 | 413 | 3683 | 3683 | 320 | 3/3 | 1.12 | 72 |
| nobel-small | exhaustive_bounded | 80/4201 | 232380 | 4096 | 4045 | 51 | 4045 | 4045 | 320 | 3/3 | 1.34 | 229 |
| nobel-small | anchored | 80/4201 | 232380 | 4096 | 4045 | 51 | 4045 | 3514 | 320 | 3/3 | 1.36 | 230 |
| nobel-small | ranked | 80/4201 | 232380 | 4096 | 4045 | 51 | 4045 | 4045 | 320 | 3/3 | 1.45 | 241 |
| nobel | exhaustive_bounded | 77/4260 | 236724 | 4096 | 4069 | 27 | 4069 | 4069 | 320 | 3/3 | 1.34 | 245 |
| nobel | anchored | 77/4260 | 236724 | 4096 | 4069 | 27 | 4069 | 3686 | 320 | 3/3 | 1.46 | 243 |
| nobel | ranked | 77/4260 | 236724 | 4096 | 4069 | 27 | 4069 | 4069 | 320 | 3/3 | 1.50 | 250 |

Le brut théorique porte sur tous les motifs du catalogue. Les sorties sont bornées à 4 096 attributions examinées par ligne.
Les préfixes principaux n’atteignent aucun des motifs de référence. Le protocole ciblé mesure leur couverture.

## Rejeu ciblé et sensibilité au budget

| Graphe | Politique | Références relationnelles | Références exactes sans ajout | Retenus en budget resserré |
| --- | --- | ---: | ---: | ---: |
| org | exhaustive_bounded | 3/3 | 0/3 | 48 |
| org | anchored | 2/3 | 0/3 | 40 |
| org | ranked | 3/3 | 0/3 | 48 |
| org-negatif | exhaustive_bounded | 3/3 | 0/3 | 48 |
| org-negatif | anchored | 2/3 | 0/3 | 37 |
| org-negatif | ranked | 3/3 | 0/3 | 48 |
| nobel-small | exhaustive_bounded | 5/5 | 3/5 | 76 |
| nobel-small | anchored | 5/5 | 3/5 | 76 |
| nobel-small | ranked | 5/5 | 3/5 | 76 |
| nobel | exhaustive_bounded | 5/5 | 3/5 | 76 |
| nobel | anchored | 5/5 | 3/5 | 76 |
| nobel | ranked | 5/5 | 3/5 | 76 |

Le budget resserré examine 768 attributions par ligne. Les types explicitement ajoutés font l’objet de contrôles séparés dans les résultats JSON.
