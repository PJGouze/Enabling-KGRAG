# Analyse d’erreurs et interventions contrôlées

Les contrôles utilisent une fixture avec deux témoins pour le même tuple corrélé, une branche sans jointure valide et une classe leurre. Les prédictions sont construites séparément des résultats de la baseline. Chaque intervention est vérifiée par réexécution du contrat sur le graphe proposé après intersection avec la source.

| Intervention | Diagnostic vérifié |
|---|---|
| Réponse et Ga exacts | Exacte, suffisante et exhaustive |
| Branche omise | Réponse exacte, preuve insuffisante |
| Jointure rompue | Deux branches présentes, aucun tuple dérivable du graphe proposé |
| Mauvaise entité d’entrée | Réponse et preuve incorrectes pour le paramètre de référence |
| Relation inversée | Triplet connu de la source, jointure du contrat échouée |
| Classe omise | Réponse supplémentaire erronée malgré une preuve suffisante pour la référence |
| Témoin alternatif | Réponse exacte et suffisante avec couverture partielle de Ga |
| Distracteurs valides | Preuve suffisante, précision triple réduite |
| Fait hors graphe | Fait compté comme invalide, aucun crédit de grounding |
| Réponse exacte sans preuve | Exact match sans suffisance |
| Fausse réponse négative | Retour non vide pour un négatif vérifié |
| Réponse vide valide | Bonne réponse au négatif avec métriques de preuve positive indéfinies |
| Abstention et interruption | Statuts distincts, sans crédit de réponse exacte |

Les tests couvrent aussi l’identité lexicale d’un entier RDF, l’ordre des colonnes, l’isolation des entrées, la qualité des rôles et le refus du SPARQL fédéré par l’adaptateur. Le test d’adaptateur emploie une requête de fixture, sans génération par modèle. [Mesures diagnostiques](outputs/diagnostics.json) · [Contrôles](outputs/f13-tests.log)
