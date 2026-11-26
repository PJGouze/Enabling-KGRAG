# Tableau de résultats

## Quotas structurels par famille

| KG | Scénario | Chain | Cycle | Direct | Star | Tree | Triangle | Motifs avec quota | Motifs favorisés, unités |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Nobel | A | 162 | 244 | 7 | 536 | 42 | 9 | 1000 | 382 |
| Nobel | B | 167 | 167 | 167 | 167 | 166 | 166 | 734 | 589 |
| Nobel | C | 67 | 267 | 67 | 67 | 266 | 266 | 648 | 866 |
| Nobel-small | A | 173 | 260 | 7 | 509 | 43 | 8 | 1000 | 408 |
| Nobel-small | B | 167 | 167 | 167 | 167 | 166 | 166 | 728 | 591 |
| Nobel-small | C | 67 | 267 | 67 | 67 | 266 | 266 | 642 | 866 |
| ORG | A | 6 | 0 | 1 | 1 | 9 | — | 17 | 14 |
| ORG | B | 4 | 4 | 3 | 3 | 3 | — | 17 | 10 |
| ORG | C | 2 | 6 | 2 | 1 | 6 | — | 16 | 14 |
| ORG négatif | A | 5 | 0 | 1 | 2 | 9 | — | 17 | 13 |
| ORG négatif | B | 4 | 4 | 3 | 3 | 3 | — | 17 | 10 |
| ORG négatif | C | 2 | 6 | 2 | 1 | 6 | — | 16 | 14 |

Les plans donnent, par famille et nombre d’arcs, les effectifs du catalogue et de la sélection, la part cible exacte et le quota entier.

## Diversité et sampling RDF

| KG | Motifs | Topologies | Identités sémantiques | Entrées enracinées | Liaisons explorées | Preuves distinctes explorées | Liaisons tirées | Preuves distinctes tirées | Parcours |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Nobel | 4260 | 109 | 4260 | 2318 | 100 | 100 | 10 | 10 | Plafond de liaisons |
| Nobel-small | 4201 | 109 | 4201 | 2200 | 39 | 39 | 10 | 10 | Exhaustif |
| ORG | 185 | 58 | 185 | 34 | 6 | 6 | 6 | 6 | Exhaustif |
| ORG négatif | 234 | 64 | 234 | 34 | 7 | 7 | 7 | 7 | Exhaustif |

## Temps par opération en millisecondes

| KG | Sélection | Validation | Arrondi Hamilton seul | Plan A complet | Préparation des tables A | Recompte | Sampling RDF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Nobel | 236.214 | 212.399 | 12.530 | 305.848 | 0.296 | 52.246 | 57.677 |
| Nobel-small | 172.303 | 175.628 | 12.908 | 270.144 | 0.068 | 8.558 | 9.434 |
| ORG | 6.363 | 6.253 | 0.504 | 10.328 | 0.056 | 0.300 | 0.420 |
| ORG négatif | 7.875 | 7.868 | 0.647 | 13.258 | 0.063 | 0.305 | 0.474 |

Pic RSS du protocole Python de 616.7 Mio.
Sur Nobel, l’allocation est apparue en 1.15 s après ouverture du Composer. Le RSS des processus Python du serveur était de 317.1 Mio au relevé.

Les distributions brutes et les répétitions figurent dans [resultats.json](resultats.json).
