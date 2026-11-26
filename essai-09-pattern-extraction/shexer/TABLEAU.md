# Essai 09-A — Mesures et contrôles

| Configuration | Formes | Contraintes | Prédicats | Liens entre formes | ShExC (s) | Pic RSS (Mio) |
|---|---:|---:|---:|---:|---:|---:|
| nobel-0.25 | 9 | 80 | 29 | 9 | 0.389 | 87.4 |
| nobel-0.50 | 9 | 76 | 29 | 9 | 0.390 | 85.2 |
| nobel-0.75 | 9 | 65 | 26 | 9 | 0.387 | 85.0 |
| nobel-1.00 | 9 | 51 | 19 | 5 | 0.387 | 85.4 |
| nobel-small-0.25 | 9 | 80 | 29 | 5 | 0.034 | 68.4 |
| nobel-small-0.50 | 9 | 77 | 29 | 4 | 0.034 | 67.1 |
| nobel-small-0.75 | 9 | 67 | 27 | 5 | 0.034 | 66.2 |
| nobel-small-1.00 | 9 | 57 | 25 | 5 | 0.033 | 68.7 |
| org-0.25 | 6 | 15 | 10 | 5 | 0.003 | 65.6 |
| org-0.25-inverse | 6 | 20 | 10 | 7 | 0.001 | 64.6 |
| org-0.50 | 6 | 15 | 10 | 5 | 0.001 | 65.6 |
| org-0.75 | 6 | 15 | 10 | 5 | 0.001 | 64.8 |
| org-1.00 | 6 | 15 | 10 | 5 | 0.001 | 66.2 |
| org-negatif-0.25 | 6 | 15 | 10 | 5 | 0.001 | 62.6 |

| Contrôle | Résultat |
|---|---|
| ORG | Membership couvre la structure de référence, avec ciblage et contrainte de type explicite |
| Nobel N01, N03 et paramétré | Contenus dans une forme plus large ou à spécialiser |
| Nobel N02 et N04 | Combinaison de formes. Les requêtes 08-C rejouées retrouvent trois preuves exactes chacune sur les deux graphes |
| Jointure ORG négative | 7 structures génériques, zéro liaison pour le cas fixé |
| Jointure Nobel négative | Une attribution physique 1903, une chimie 1911, zéro liaison chimie 1903 |
| Catégories | Deux URI distinctes dans deux contextes, conservées par SPARQL |
| Ontologie séparée | Non évaluée, aucune interface dédiée |
| Visualisation | Texte PlantUML natif, rendu Graphviz local. Service distant non évalué |
| Tests | 7/7 nouveaux et 27/27 historiques |
