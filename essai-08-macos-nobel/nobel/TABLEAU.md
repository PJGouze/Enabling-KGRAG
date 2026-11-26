# Essai 08-B — Contrôles

| Contrôle | Attendu | Observé | Statut |
|---|---|---|---|
| Recherche locale | Identifier les captures Nobel préexistantes | Aucune capture identifiée dans le périmètre inspecté | réussi |
| Dump historique | Obtenir une réponse RDF | HTTP 200, corps HTML | échoué |
| CONSTRUCT RDF | Obtenir une sérialisation RDF du service | HTTP 406 pour quatre formats | échoué |
| Export SPARQL typé | Exporter toutes les instances du graphe nommé | 43 881 lignes et 43 881 triplets distincts. 56 lignes DCAT mises à part | réussi |
| Acquisition OWL | Récupérer et charger le vocabulaire | Version 0.1, 96 triplets | réussi |
| Licence propre au fichier OWL | Identifier une déclaration explicite | Aucune déclaration trouvée dans le fichier OWL | non évalué |
| Inventaire RDF | Statistiques et comparaison déclarations/usages | Effectifs, relations de classes, degrés, composantes et inventaire de l’ontologie archivés | réussi |
| Extrait | 1 000 à 5 000 triplets, inclusion RDF et relecture | 3 997 triplets, inclusion canonique et isomorphisme vérifiés | réussi |
| Reproductibilité | Réexport identique à capture constante | Résultats déterministes comparés octet pour octet | réussi |
| Généralisation | Six exemples de structures avec liaisons observées | Six requêtes exécutées et résultats concordants sur les deux graphes | réussi |
| Tests Nobel | Chargement, mesures, identité, appartenance et sérialisation | 4/4 | réussi |
| Rejeu historique | Contrôles 04 à 07 et conservation des sorties de référence | 13/13 tests unitaires et cinq résultats JSON identiques à 08-A | réussi |
