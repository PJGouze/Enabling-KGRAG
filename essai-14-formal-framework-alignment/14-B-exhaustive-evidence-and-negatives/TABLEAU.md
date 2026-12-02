# Résultats sur fixtures

| Fixture | Contrat | Arity | Tuples | Affectations | Témoins | Liaisons retenues | Ga (triplets) | Vérification |
|---|---|---:|---:|---:|---:|---:|---:|---|
| org | ORG-personne | 1 | 1 | 1 | 1 | 1 | 4 | verified |
| org | ORG-personne | 2 | 3 | 3 | 3 | 3 | 12 | verified |
| org | ORG-personne | 2 | 1 | 1 | 1 | 1 | 4 | verified |
| org | ORG-personne | 3 | 6 | 6 | 6 | 6 | 24 | verified |
| org-negative | ORG-personne | 1 | 0 | 0 | 0 | 0 | 0 | verified |
| org-negative | ORG-personne | 2 | 3 | 3 | 3 | 3 | 12 | verified |
| org-negative | ORG-personne | 2 | 2 | 2 | 2 | 2 | 8 | verified |
| org-negative | ORG-personne | 3 | 7 | 7 | 7 | 7 | 28 | verified |
| nobel-small | N01 | 1 | 3 | 3 | 3 | 3 | 3 | verified |
| nobel-small | N02 | 2 | 3 | 3 | 3 | 3 | 6 | verified |
| nobel-small | N03 | 2 | 1 | 3 | 3 | 3 | 5 | verified |
| nobel-small | N04 | 3 | 3 | 3 | 3 | 3 | 18 | verified |
| nobel-small | year-category | 2 | 15 | 15 | 15 | 15 | 60 | verified |
| nobel-full | N01 | 1 | 3 | 3 | 3 | 3 | 3 | verified |
| nobel-full | N02 | 2 | 3 | 3 | 3 | 3 | 6 | verified |
| nobel-full | N03 | 2 | 1 | 3 | 3 | 3 | 5 | verified |
| nobel-full | N04 | 3 | 3 | 3 | 3 | 3 | 18 | verified |
| nobel-full | year-category | 2 | 198 | 198 | 198 | 64 | 792 | verified |
| nobel-full | year-category-retention-zero | 2 | 198 | 198 | 198 | 0 | 792 | verified |

| Génération | Tentatives | Négatifs | Encore positifs | Indéterminés | Capacité |
|---|---:|---:|---:|---:|---|
| nobel-full | 8 | 0 | 8 | 0 | 0 (unknown) |
| nobel-small | 8 | 0 | 8 | 0 | 0 (unknown) |
| org | 4 | 3 | 1 | 0 | 3 (exact) |
