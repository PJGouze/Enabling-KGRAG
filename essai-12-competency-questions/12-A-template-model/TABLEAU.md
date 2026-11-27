# Rejeu des fixtures 12-A

| Fixture | Graphe | Réponses distinctes | Liaisons de preuve | Triplets par preuve |
| --- | --- | ---: | ---: | --- |
| ORG-personne | org | 1 | 1 | 4 × 1 |
| ORG-role | org | 1 | 1 | 4 × 1 |
| ORG-departement | org | 1 | 1 | 4 × 1 |
| N01 | nobel-small | 3 | 3 | 1 × 3 |
| N01 | nobel | 3 | 3 | 1 × 3 |
| N02 | nobel-small | 3 | 3 | 2 × 3 |
| N02 | nobel | 3 | 3 | 2 × 3 |
| N03 | nobel-small | 1 | 3 | 3 × 3 |
| N03 | nobel | 1 | 3 | 3 × 3 |
| N04 | nobel-small | 3 | 3 | 8 × 3 |
| N04 | nobel | 3 | 3 | 8 × 3 |
| year-category | nobel-small | 3 | 3 | 4 × 3 |
| year-category | nobel | 3 | 3 | 4 × 3 |
| C-ORG-branche | org | 3 | 3 | 3 × 3 |
| C-N-categorie | nobel-small | 3 | 3 | 3 × 3 |
| C-N-annee | nobel-small | 15 | 15 | 3 × 15 |
| C-ORG-commun-negatif | org-negatif | 0 | 0 | — |
| C-ORG-separe-bgp | org-negatif | 1 | 1 | 6 × 1 |
| C-N-alias-1037 | nobel-small | 1 | 1 | 2 × 1 |
| C-N-alias-247 | nobel-small | 1 | 1 | 2 × 1 |

Pour les tailles, `8 × 3` indique trois preuves de huit triplets.
Le contrôle externe ORG avec FILTER renvoie une liaison sur le graphe négatif. Le moteur historique rejette explicitement ce filtre.
Les seize plans historiques passent leur schéma et leur validateur. Leur champ `templates` exige un tableau vide.
