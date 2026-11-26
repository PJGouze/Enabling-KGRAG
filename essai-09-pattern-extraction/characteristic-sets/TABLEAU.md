# Essai 09-B — Mesures

| Graphe | Signatures classiques | Signatures orientées | Signatures typées | CS commun | sheXer commun | Intersection | sheXer natif unique | ≥ 1 / 2 / 5 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| nobel | 14 | 45 | 81 | 2318 | 31 | 31 | 90 | 2318 / 2318 / 2318 |
| nobel-small | 27 | 56 | 159 | 2200 | 31 | 31 | 92 | 2200 / 2196 / 2089 |
| org | 5 | 7 | 7 | 34 | 20 | 20 | 24 | 34 / 33 / 25 |
| org-negatif | 5 | 7 | 7 | 34 | 12 | 12 | 18 | 34 / 33 / 25 |
| sans-types | 3 | 6 | 6 | 9 | 0 | 0 | 0 | 9 / 3 / 0 |

Le graphe synthétique a été traité par les Characteristic Sets. Aucune sortie sheXer 09-A ne lui correspond.

| Graphe | Extraction CS (s) | Normalisation et énumération (s) | Validation et comparaison (s) | Pic RSS cumulé (Mio) | SPARQL concordant / échu |
|---|---:|---:|---:|---:|---|
| nobel | 0.609 | 0.872 | 9.214 | 171.9 | 14 / 1 |
| nobel-small | 0.059 | 0.297 | 1.164 | 176.7 | 14 / 0 |
| org | 0.003 | 0.041 | 0.080 | 177.0 | 14 / 0 |
| org-negatif | 0.002 | 0.010 | 0.083 | 177.0 | 14 / 0 |
| sans-types | 0.001 | 0.000 | 0.014 | 177.0 | 4 / 0 |

Le [rapport JSON](resultats.json) contient également les chronos sheXer 09-A, les temps de projection et de support par méthode, les distributions de tailles, les prédicats et les profils marginaux par classe et seuil.
