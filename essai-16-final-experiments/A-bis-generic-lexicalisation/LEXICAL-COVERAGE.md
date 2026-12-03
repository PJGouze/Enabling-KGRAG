# Couverture lexicale, ambiguïtés et coûts

Les dénominateurs comptent les termes distincts mobilisés par les contrats et paramètres des références sélectionnées, rôle par rôle. Une même IRI employée comme entité et comme prédicat est comptée dans chaque rôle.

| Snapshot | Rôle | L0 | L1 | L2 |
|---|---|---:|---:|---:|
| Nobel | Entité | 24/24 | 24/24 | 24/24 |
| Nobel | Prédicat | 14/14 | 14/14 | 14/14 |
| Nobel | Classe | 5/5 | 5/5 | 5/5 |
| Wikidata | Entité | 19/22 | 21/22 | 22/22 |
| Wikidata | Prédicat | 1/14 | 1/14 | 14/14 |
| Wikidata | Classe | 1/1 | 1/1 | 1/1 |
| OpenCitations | Entité | 16/29 | 16/29 | 19/29 |
| OpenCitations | Prédicat | 4/4 | 4/4 | 4/4 |
| OpenCitations | Classe | 3/3 | 3/3 | 3/3 |

Sur Wikidata, les treize prédicats directs précédemment bloqués trouvent un label via les entités de propriétés. Sur OpenCitations, L2 ajoute trois entités lexicalisables, dont une par identifiant dérivé. Les entités restantes sont des IRI de citation de l’Index. Pour Nobel, le contrôle d’exposition d’une réponse bloque encore une instance malgré la résolution de tous ses termes.

Aucune collision de surface résolue entre termes d’un même rôle ni aucun texte accepté associé à deux signatures distinctes n’est observé parmi les entrées de ces bras. Dans Wikidata L2, le rapport relève 11 emplois d’alias qualifiés parmi les entrées lexicales des 22 rapports distincts. Les deux contrôles synthétiques de titres partagés vérifient la réversibilité de l’alias, y compris avec identifiants dupliqués. Sur ce lot, l’association entre présence d’un alias et négativité donne phi ≈ 0,056 pour Wikidata L2 et 0,244 pour Nobel dans les trois modes. L’indicateur est indéfini pour OpenCitations et pour Wikidata L0, car aucun rapport n’a d’alias qualifié dans ces groupes. [Mesures](resultats.json)

Les coûts de transfert L2 sont de 23 réponses et 2 900 842 octets pour Wikidata et deux appels, une réponse exploitable et 9 874 octets pour OpenCitations. Les graphes RDF bruts sont chargés localement, puis la résolution ne consulte que les annotations nécessaires au rôle. Le rapport enregistre séparément le temps de lecture RDF, de construction initiale du lexique et de préparation/verbalisation, cette dernière incluant la consultation paresseuse de l’index. Le temps réseau total n’a pas été instrumenté. [Captures et coûts](resultats.json)
