# Résultats de l’essai 05

| Cas | Syntaxe | Exécution | Entité / preuve | Verdict |
| --- | --- | --- | --- | --- |
| Référence sur le graphe original | Valide | Une solution | Charles, quatre triplets, rôle et département reliés par la même affectation typée | Équivalent à `Answers` |
| Référence sur le graphe dérivé | Valide | Zéro solution | Aucune affectation ne porte les deux contraintes | Contrôle négatif confirmé |
| Branches séparées sur le graphe dérivé | Valides | Une ligne côté rôle, trois côté département | Charles apparaît des deux côtés avec des affectations différentes | Tous les triplets existent. La preuve combinée est rejetée pour jointure rompue. |
| Affectation commune inventée sur le graphe dérivé | Sans objet | Sans objet | La forme du motif est satisfaite | Le triplet reliant cette affectation au département de recherche est absent. |
| Générique, projection partielle | Valide | Trois solutions | Deux preuves pour une cible et une preuve pour une autre | Alternatives conservées. |
| Scénario 5 sur le graphe original | Non évaluable | Le scénario s’arrête après la sélection de zéro classe | Aucune requête générée | Critères de génération non évaluables. |
