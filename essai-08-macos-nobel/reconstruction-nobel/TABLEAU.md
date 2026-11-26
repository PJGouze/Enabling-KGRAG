# Essai 08-C — Résultats et limites

| Contrôle | Graphe complet | Extrait | Verdict |
|---|---|---|---|
| Entrées 08-B | 43 881 triplets, SHA-256 conforme | 3 997 triplets, SHA-256 conforme | réussi |
| Relation directe | 3 liaisons, 1 triplet par preuve | Identique | réussi |
| Chaîne | 3 liaisons, 2 triplets par preuve | Identique | réussi |
| Étoile | 3 liaisons, 3 triplets par preuve | Identique | réussi |
| Conjonction | 3 liaisons, 8 triplets par preuve | Identique | réussi |
| Contraintes proposées avec `terms/Chemistry` | 0 liaison | 0 liaison | La proposition ne retrouve aucun lauréat |
| Contraintes avec l’URI observée sur les attributions | 3 liaisons, 4 triplets par preuve, entier typé conservé | Identique | réussi |
| `UNION` et `BIND` | Rejet explicite sur `Union`, 6 preuves par requêtes séparées | Identique | réussi |
| `DISTINCT` | Rejet explicite, 3 entités et 3 preuves par requête auxiliaire | Identique | réussi |
| Rupture de jointure | 4 triplets réels, motif non satisfait | — | réussi |
| Jointure artificielle | Motif satisfait dans la preuve proposée, 1 triplet absent du KG | — | réussi |
| Suppression de contraintes | 4 variantes, chacune à un triplet manquant et motif non satisfait | — | réussi |
| Qwen sur ORG | 4 communs, 8 supplémentaires, rappel 1 et égalité stricte rejetée | — | réussi |
| Tests | 17 historiques et 10 nouveaux, tous réussis | — | réussi |
