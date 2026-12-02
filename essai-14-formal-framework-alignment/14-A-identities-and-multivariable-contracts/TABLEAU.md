# Contrôles sur fixtures

| Fixture | Contrat | Colonnes | Paramètres | Tuples moteur / RDFLib | Liaisons | Témoins | Statut |
|---|---|---|---:|---:|---:|---:|---|
| org | ORG-personne | personne | 2 | 1 / 1 | 1 | 1 | verified |
| org | ORG-personne | personne · role | 1 | 3 / 3 | 3 | 3 | verified |
| org | ORG-personne | departement · role | 1 | 1 / 1 | 1 | 1 | verified |
| org | ORG-personne | personne · departement · role | 0 | 6 / 6 | 6 | 6 | verified |
| org-negative | ORG-personne | personne | 2 | 0 / 0 | 0 | 0 | no_solution |
| org-negative | ORG-personne | personne · role | 1 | 3 / 3 | 3 | 3 | verified |
| org-negative | ORG-personne | departement · role | 1 | 2 / 2 | 2 | 2 | verified |
| org-negative | ORG-personne | personne · departement · role | 0 | 7 / 7 | 7 | 7 | verified |
| nobel-small | N01 | laureat | 1 | 3 / 3 | 3 | 3 | verified |
| nobel-small | N02 | attribution · laureat | 1 | 3 / 3 | 3 | 3 | verified |
| nobel-small | N03 | categorie · annee | 1 | 1 / 1 | 3 | 3 | verified |
| nobel-small | N04 | laureat · categorie · annee | 1 | 3 / 3 | 3 | 3 | verified |
| nobel-small | year-category | laureat · annee | 1 | 15 / 15 | 15 | 15 | verified |
| nobel-full | N01 | laureat | 1 | 3 / 3 | 3 | 3 | verified |
| nobel-full | N02 | attribution · laureat | 1 | 3 / 3 | 3 | 3 | verified |
| nobel-full | N03 | categorie · annee | 1 | 1 / 1 | 3 | 3 | verified |
| nobel-full | N04 | laureat · categorie · annee | 1 | 3 / 3 | 3 | 3 | verified |
| nobel-full | year-category | laureat · annee | 1 | 198 / 198 | 198 | 198 | verified |

Les colonnes sont affichées dans l’ordre canonique exporté. Les cas exacts ont passé la comparaison d’ensembles avec RDFLib.
