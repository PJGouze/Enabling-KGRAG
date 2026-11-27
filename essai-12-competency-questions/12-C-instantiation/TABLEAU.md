# Capacités et preuves de 12-C

## Portefeuilles et périmètres

| Graphe | Portefeuille | Scope | Sélectionnés / traités¹ | K formel exact / borné / inconnu | Tuples observés | Portables confirmés | Instances / vérifiées complètes | Réponses² | Liaisons² | Preuves² | s¹ | Mio¹ |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| org | A | parameterized | 3/3 | 3/0/0 | 16 | 16 | 9/9 | 10 | 10 | 10 | 0.22 | 44 |
| org | B | global | 8/8 | 3/0/0 | 3 | 1 | 3/2 | 14 | 66 | 54 | 1.10 | 59 |
| org | B | parameterized | 8/8 | 5/0/0 | 24 | 6 | 14/11 | 20 | 31 | 28 | 1.10 | 59 |
| org | C-exhaustive_bounded | global | 4/4 | 1/0/0 | 1 | 1 | 1/1 | 6 | 6 | 6 | 0.75 | 53 |
| org | C-exhaustive_bounded | parameterized | 4/4 | 3/0/0 | 14 | 0 | 8/5 | 12 | 16 | 14 | 0.75 | 53 |
| org | C-anchored | parameterized | 4/4 | 4/0/0 | 20 | 0 | 11/5 | 15 | 43 | 26 | 0.75 | 52 |
| org | C-ranked | global | 4/4 | 1/0/0 | 1 | 1 | 1/1 | 2 | 6 | 6 | 0.80 | 55 |
| org | C-ranked | parameterized | 4/4 | 3/0/0 | 14 | 14 | 8/8 | 12 | 12 | 12 | 0.80 | 55 |
| org | D-typed | parameterized | 3/3 | 3/0/0 | 16 | 16 | 9/9 | 10 | 10 | 10 | 0.18 | 44 |
| org-negatif | A | parameterized | 3/3 | 3/0/0 | 18 | 18 | 9/9 | 10 | 10 | 10 | 0.21 | 45 |
| org-negatif | B | global | 8/8 | 1/0/0 | 1 | 0 | 1/1 | 7 | 7 | 7 | 1.17 | 62 |
| org-negatif | B | parameterized | 8/8 | 7/0/0 | 77 | 0 | 20/4 | 45 | 160 | 125 | 1.17 | 62 |
| org-negatif | C-exhaustive_bounded | parameterized | 4/4 | 4/0/0 | 20 | 0 | 11/8 | 17 | 71 | 40 | 0.95 | 52 |
| org-negatif | C-anchored | parameterized | 4/4 | 4/0/0 | 23 | 2 | 11/2 | 24 | 35 | 31 | 0.70 | 51 |
| org-negatif | C-ranked | parameterized | 4/4 | 4/0/0 | 21 | 2 | 11/8 | 11 | 79 | 43 | 0.85 | 55 |
| org-negatif | D-typed | parameterized | 3/3 | 3/0/0 | 18 | 18 | 9/9 | 10 | 10 | 10 | 0.18 | 45 |
| nobel-small | A | parameterized | 5/5 | 5/0/0 | 387 | 387 | 15/15 | 15 | 15 | 15 | 1.73 | 56 |
| nobel-small | B | global | 8/8 | 4/0/0 | 4 | 2 | 4/0 | 191 | 451 | 451 | 2.88 | 226 |
| nobel-small | B | parameterized | 8/8 | 3/1/0 | 248 | 155 | 12/12 | 12 | 18 | 18 | 2.88 | 226 |
| nobel-small | C-exhaustive_bounded | parameterized | 4/4 | 3/1/0 | 272 | 242 | 12/11 | 20 | 83 | 83 | 2.26 | 59 |
| nobel-small | C-anchored | parameterized | 4/4 | 2/2/0 | 243 | 87 | 12/12 | 45 | 48 | 48 | 2.24 | 62 |
| nobel-small | C-ranked | global | 4/4 | 1/0/0 | 1 | 1 | 1/0 | 115 | 115 | 115 | 1.64 | 63 |
| nobel-small | C-ranked | parameterized | 4/4 | 2/1/0 | 120 | 108 | 9/7 | 17 | 105 | 105 | 1.64 | 63 |
| nobel-small | D-typed | parameterized | 2/2 | 2/0/0 | 74 | 74 | 6/6 | 7 | 7 | 7 | 0.65 | 54 |
| nobel | A | parameterized | 5/5 | 5/0/0 | 4834 | 4834 | 15/15 | 15 | 15 | 15 | 23.08 | 184 |
| nobel | B | global | 8/8 | 3/0/0 | 3 | 0 | 3/0 | 121 | 384 | 384 | 4.95 | 335 |
| nobel | B | parameterized | 8/8 | 0/5/0 | 480 | 12 | 15/12 | 22 | 22 | 22 | 4.95 | 335 |
| nobel | C-exhaustive_bounded | global | 4/4 | 2/0/0 | 2 | 1 | 2/0 | 153 | 256 | 256 | 3.01 | 182 |
| nobel | C-exhaustive_bounded | parameterized | 4/4 | 0/2/0 | 99 | 3 | 6/3 | 93 | 410 | 410 | 3.01 | 182 |
| nobel | C-anchored | parameterized | 4/4 | 0/4/0 | 273 | 11 | 12/9 | 17 | 135 | 135 | 3.34 | 190 |
| nobel | C-ranked | global | 4/4 | 1/0/0 | 1 | 0 | 1/0 | 30 | 128 | 128 | 2.89 | 188 |
| nobel | C-ranked | parameterized | 4/4 | 0/3/0 | 124 | 8 | 9/6 | 14 | 81 | 81 | 2.89 | 188 |
| nobel | D-typed | parameterized | 2/2 | 2/0/0 | 1268 | 1268 | 6/6 | 7 | 7 | 7 | 7.94 | 183 |

¹ Ces colonnes concernent tout le processus du portefeuille et sont répétées lorsque deux scopes existent.
² Sommes des compteurs observés des instances produites. Les histogrammes de taille, les exclusions et les nombres d’identifiants distincts figurent dans resultats.json.
Les compteurs de lignes distinctes ne sont pas additionnés entre portefeuilles. Les mêmes instances peuvent avoir plusieurs provenances.

## Contrôles exhaustifs de capacité

| Graphe | Orientation | K formel relationnel | K portable relationnel | K formel typé |
| --- | --- | ---: | ---: | ---: |
| org | ORG-personne | 4 | 4 | 4 |
| org | ORG-role | 6 | 6 | 6 |
| org | ORG-departement | 6 | 6 | 6 |
| org-negatif | ORG-personne | 4 | 4 | 4 |
| org-negatif | ORG-role | 7 | 7 | 7 |
| org-negatif | ORG-departement | 7 | 7 | 7 |
| nobel-small | N01 | 215 | 215 | — |
| nobel-small | N02 | 50 | 50 | — |
| nobel-small | N03 | 24 | 24 | — |
| nobel-small | N04 | 24 | 24 | 24 |
| nobel-small | year-category | 74 | 74 | 50 |
| nobel | N01 | 1658 | 1658 | — |
| nobel | N02 | 634 | 634 | — |
| nobel | N03 | 636 | 636 | — |
| nobel | N04 | 634 | 634 | 632 |
| nobel | year-category | 1272 | 1272 | 636 |
