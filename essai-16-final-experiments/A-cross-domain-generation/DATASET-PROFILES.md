# Profils des extraits et attrition

| Mesure | Nobel-small | Wikidata | OpenCitations |
|---|---:|---:|---:|
| Triplets | 3 997 | 4 000 | 1 788 |
| Entités IRI ou blank nodes en position sujet/objet | 814 | 1 278 | 891 |
| Prédicats distincts | 29 | 786 | 5 |
| Classes distinctes observées comme objets de RDF type | 9 | 2 | 8 |
| Triplets RDF type | 502 | 11 | 452 |
| Motifs sémantiques découverts avant variantes typées | 713 | 1 021 | 29 |
| Familles structurelles | 4 | 3 | 3 |
| Topologies orientées / non orientées | 21 / 7 | 9 / 5 | 9 / 4 |
| Templates émis / profilés | 240 / 24 | 240 / 24 | 240 / 24 |
| Références positives vérifiées | 148 | 84 | 142 |
| Négatifs vérifiés | 164 | 61 | 153 |
| Taille maximale de Ga positif observée | 402 | 73 | 482 |

Sur Wikidata, P31 reste un prédicat d’instance du vocabulaire source et les deux classes du tableau sont les types RDF natifs observés. Les motifs et templates comptés dépendent des plafonds de génération. Le plafond commun de 240 empêche d’utiliser l’égalité du nombre de templates émis comme comparaison de richesse. Le catalogue Nobel comprend des triangles dans les motifs en plus des trois familles ciblées par les quotas. [Statistiques et budgets](resultats.json)

## Portée de la capacité

| Nombre de templates profilés | Nobel-small | Wikidata | OpenCitations |
|---|---:|---:|---:|
| Capacité positive exacte | 23 | 24 | 5 |
| Capacité positive sous forme de borne inférieure | 1 | 0 | 19 |
| Capacité négative exacte sur la cohorte spécifiée | 1 | 12 | 0 |
| Capacité négative sous forme de borne inférieure | 13 | 4 | 11 |
| Capacité négative inconnue | 10 | 8 | 13 |

Les références vérifiées sont des cas exhaustifs individuellement. Les limites de profilage empêchent de considérer leurs effectifs comme la capacité totale des KG. Les histogrammes de Ga, observations et exclusions par template sont accessibles dans les résultats. Un Ga négatif vide est ici associé à une référence vérifiée. [Capacités](resultats.json)

## Réalisation des cibles

Tous les bras sélectionnent exactement 12 références formelles. Après validation automatique de la langue, les effectifs cumulés et dédupliqués entre bras sont de **18 instances et 36 textes** pour Nobel-small, **7 instances et 14 textes** pour OpenCitations et **0** pour Wikidata. Les totaux par bras comptent les chevauchements. Le témoin d’intégration reste séparé.

Pour OpenCitations, le bras multidimensionnel conserve les deux négatifs et quatre des dix positifs. Les familles direct/chaîne/étoile passent de 4/4/4 à 4/1/1 et les tranches Ga 0, 1–4 et 5+ passent de 2/6/4 à 2/3/1. Pour Nobel-small, les distributions de ce bras sont conservées. Dans le bras taille Nobel, la perte d’une instance dans la tranche 5+ fait passer 2/6/4 à 2/6/3. Les références rejetées ou indéterminées restent dans les archives locales. [Distributions avant et après verbalisation](resultats.json)

Dans Wikidata, toutes les tentatives contrôlées des trois bras s’abstiennent avec le motif unresolved_term. Les 16 à 19 entrées bloquantes de type prédicat IRI par bras dominent les diagnostics. Les relations directes utilisent wdt:P…, tandis que les libellés de propriété sont des descriptions d’entités distinctes. Dans OpenCitations, les entrées bloquantes relèvent des entités IRI, avec 6 à 9 entrées par bras. Le diagnostic compte des entrées lexicales par rapport d’instance et non des IRI uniques. Sur Nobel-small, le comportement historique d’alias opaque intervient dans trois entrées lexicales sur les trois bras cumulés. Aucun résultat de validation humaine n’est associé à ces formulations.
