# Essai 09-C — Mesures

| Graphe | Motifs 09-B sans centre distingué | Composition | Nouveaux vs 09-B | Union | Supports exhaustifs | Témoins vérifiés | Découverte (s) | Normalisation (s) | Validation (s) | Pic RSS cumulé (Mio) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| org | 29 | 185 | 156 | 185 | 185 | 185 | 0.129 | 0.005 | 0.098 | 230.0 |
| org-negatif | 29 | 234 | 205 | 234 | 234 | 234 | 0.197 | 0.008 | 0.132 | 230.0 |
| nobel-small | 2187 | 2551 | 2044 | 4231 | 2295 | 2551 | 10.000 | 0.258 | 14.037 | 230.0 |
| nobel | 2305 | 2513 | 2065 | 4370 | 310 | 2513 | 10.000 | 0.210 | 14.432 | 230.0 |

Les identifiants 09-B ci-dessus sont dédupliqués à nouveau sans centre distingué. Les statuts de troncature et les familles sont détaillés dans les résultats.

| GraMi | Seuil MNI | Statut | Motifs RDF distincts | Motifs bruts | Durée (s) | RSS (Mio) |
|---|---:|---|---:|---:|---:|---:|
| nobel-incidence-s1 | 1 | non exécuté, seuil 5 hors budget sur l’extrait | — | — | — | — |
| nobel-incidence-s2 | 2 | non exécuté, seuil 5 hors budget sur l’extrait | — | — | — | — |
| nobel-incidence-s5 | 5 | non exécuté, seuil 5 hors budget sur l’extrait | — | — | — | — |
| nobel-small-incidence-s1 | 1 | hors délai | — | — | 3.009 | — |
| nobel-small-incidence-s2 | 2 | hors délai | — | — | 3.005 | — |
| nobel-small-incidence-s5 | 5 | hors délai | — | — | 3.009 | — |
| org-direct-s1 | 1 | hors délai | — | — | 3.007 | — |
| org-direct-s2 | 2 | hors délai | — | — | 3.008 | — |
| org-direct-s5 | 5 | sortie produite | 15 | 15 | 0.566 | 72.3 |
| org-incidence-s1 | 1 | hors délai | — | — | 3.005 | — |
| org-incidence-s2 | 2 | hors délai | — | — | 3.008 | — |
| org-incidence-s5 | 5 | sortie produite | 15 | 227 | 0.790 | 154.3 |

| Contrôle | Résultat |
|---|---|
| N04 sur Nobel et extrait | Triangle, extensions à 4 et 5 arcs, trois preuves exactes de huit triplets après paramétrage et sélection des types |
| ORG + Curie | Zéro liaison pour les deux jointures négatives |
| Injectivité | 1 liaison BGP sans correspondance injective pour le témoin alias |
| Non-régression | 43/43 historiques, 11/11 nouveaux |
