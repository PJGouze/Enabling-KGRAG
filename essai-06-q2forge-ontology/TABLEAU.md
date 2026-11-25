# Tableau comparatif de l’essai 06

| Variante | Langue | Triplets d’instances | Classes instanciées | Classes décrites | Propriétés décrites¹ | Documents FAISS | Exécutions | Génération atteinte | Verdicts | Temps (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| A | fr | 71 | 6 | 0 | 0 | 0 | 1 | 0 | blocage de la sélection des classes × 1 | 20.2 |
| A | en | 71 | 6 | 0 | 0 | 0 | 1 | 0 | blocage de la sélection des classes × 1 | 21.1 |
| B | fr | 71 | 6 | 86 | 434 | 6 | 1 | 1 | erreur syntaxique × 1 | 200.0 |
| B | en | 71 | 6 | 86 | 434 | 6 | 1 | 1 | erreur syntaxique × 1 | 200.0 |
| C | fr | 72 | 6 | 0 | 0 | 0 | 1 | 0 | blocage de la sélection des classes × 1 | 20.5 |
| C | en | 72 | 6 | 0 | 0 | 0 | 1 | 0 | blocage de la sélection des classes × 1 | 20.7 |
| D | fr | 72 | 6 | 86 | 434 | 6 | 1 | 1 | erreur syntaxique × 1 | 173.5 |
| D | en | 72 | 6 | 86 | 434 | 6 | 1 | 1 | erreur syntaxique × 1 | 200.1 |

¹ Nombre de tuples retournés par le prétraitement amont. Plusieurs tuples peuvent concerner une même propriété.
