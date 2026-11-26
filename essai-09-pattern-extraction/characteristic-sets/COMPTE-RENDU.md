# Essai 09-B — Characteristic Sets et comparaison avec sheXer

**26 novembre 2026. Les Characteristic Sets retrouvent les étoiles ciblées sans supervision. Leur variante orientée retrouve aussi la chaîne N02 en prenant l’attribution pour centre. La conjonction N04 reste un cas multi-centres à étudier en 09-C.**

## Méthode et audit

Thomas Neumann et Guido Moerkotte introduisent les Characteristic Sets pour estimer la cardinalité des requêtes RDF comportant plusieurs jointures. La signature originale d’un sujet est l’ensemble exact de ses prédicats sortants. Le regroupement et les multiplicités d’objets permettent d’estimer des cardinalités. Les directions entrantes, les profils RDF explicites, l’ablation des types et l’énumération de motifs validés sur les instances sont des extensions de cet essai. Référence vérifiée dans les actes IEEE ICDE 2011, p. 984–994, DOI 10.1109/ICDE.2011.5767868. [Article des auteurs](https://www.csd.uoc.gr/~hy561/papers/storageaccess/optimization/Characteristic%20Sets.pdf) · [Notice bibliographique de la TUM](https://portal.fis.tum.de/en/publications/characteristic-sets-accurate-cardinality-estimation-for-rdf-queri/)

Lothbrok-Java, sous licence MIT, utilise les signatures pour fragmenter et interroger des graphes décentralisés. Son prototype dépend de ColChain ou PIQNIC et requiert Docker ou Java, Maven et un serveur applicatif. GH-RDF3X est une extension publique du moteur RDF-3X compilée via Makefile. Sa licence n’a pas été confirmée à partir des fichiers de tête et de l’API GitHub consultés. Les deux projets s’inscrivent dans une architecture de moteur de requêtes. L’implémentation minimale locale utilise la bibliothèque standard et RDFLib, déjà installé. Aucun code de ces projets n’a été intégré. [Lothbrok-Java](https://github.com/dkw-aau/Lothbrok-Java) · [Licence MIT](https://github.com/dkw-aau/Lothbrok-Java/blob/main/LICENSE) · [GH-RDF3X](https://github.com/gh-rdf3x/gh-rdf3x)

Les quatre graphes ont été vérifiés d’après les empreintes et nombres de triplets de 09-A. L’index fonctionne sur le graphe RDF explicite. Il inclut les sujets anonymes et conserve `rdf:type` dans les signatures classiques. Les signatures orientées incluent aussi les URI et nœuds anonymes qui apparaissent seulement en objet. Les littéraux restent des valeurs terminales. La variante sans types retire les arcs `rdf:type` et la variante typée enregistre séparément les types du centre, les types explicites du voisin et la nature, le datatype et la langue des littéraux. Les multi-types restent des ensembles. Aucune ontologie, classe implicite ou inférence n’est ajoutée.

## Budget et supports

La découverte énumère des sous-ensembles observés de 1 à 4 arcs, séparément par variante. Elle parcourt au plus 420 sous-ensembles par signature et taille, dans l’ordre lexicographique des arcs. Elle conserve ensuite au plus 900 motifs uniques par taille et variante, ordonnés par nombre de centres des signatures effectivement parcourues, puis par leur ordre lexicographique. Sur les deux graphes Nobel, le parcours orienté est tronqué à quatre arcs. Sur le complet, 1 026 combinaisons de signatures n’ont pas été parcourues et 428 candidats uniques rencontrés ont été écartés par le plafond. Sur l’extrait, ces nombres sont 951 et 304. Ces deux compteurs mesurent des opérations différentes et ne s’additionnent pas comme un nombre de motifs uniques manqués.

Le support d’un motif déjà émis est recalculé sur tout le graphe. Le support exact compte les centres dont la signature relationnelle complète correspond à celle du motif, en versions sortante et orientée. Le support par inclusion compte les centres avec tous ses arcs. Le support avec gardes ou types réduit ensuite cette intersection. Les liaisons exactes se calculent par la somme des produits des multiplicités par centre, après les gardes. Le nombre de preuves distinctes est calculé jusqu’à 2 500 liaisons. Au-delà, le catalogue fournit le support et le nombre exact de liaisons issus de l’index, un témoin RDF et une valeur indéterminée pour le nombre de preuves distinctes. Une sélection de motifs a été vérifiée indépendamment par SPARQL, avec la même limite d’une seconde qu’en 09-A. Les résultats SPARQL concordent quand ils aboutissent. Un contrôle sur Nobel complet a dépassé cette limite.

Les types du centre sont explorés pour au plus 120 structures par taille, et 24 profils de témoins par graphe ajoutent des types de voisins, gardes de datatype ou de nature. La variante enrichie réévalue le support conjoint de ces gardes sur toutes les données. Le catalogue compte les seuils absolus 1, 2 et 5 après calcul exact du support. L’index et les profils ont coûté environ 0,7 s sur Nobel complet. La validation et la comparaison incluent les comptages, les requêtes de contrôle et les diagnostics de cooccurrence. Le RSS est un maximum **cumulé** du processus 09-B. Les mesures sheXer natives sont celles des processus isolés de 09-A. Les temps de reprise et de validation par index des projections de sheXer sont mesurés séparément dans les résultats.

## Références et cooccurrences

| Référence | Découverte et limite |
|---|---|
| ORG Membership | Signature relationnelle exacte, 6 centres. La contrainte `org:Membership` est aussi représentée dans des candidats typés. |
| Nobel N01 | Relation `laureate` retrouvée. Une signature relationnelle exacte existe dans le graphe sans contrainte de classe du prix. |
| Nobel N02 | Sous-ensemble orienté retrouvé avec `hasPart` entrant et `laureate` sortant. Support structurel de 1 018 centres sur le complet et 67 sur l’extrait. |
| Nobel N03 | Sous-ensemble `year/category/hasPart` retrouvé. Support de 636 centres sur le complet et 24 sur l’extrait, avant paramétrage. |
| Nobel N04 | Conjonction multi-centres hors périmètre. Le même lauréat doit être joint à la fois au prix et à l’attribution. |
| Nobel année–catégorie | Sous-ensemble `year/category/laureate` retrouvé sur les deux graphes. L’enrichissement borné a émis une variante compatible avec le type LaureateAward sur le complet. Les paramètres sont appliqués au stade de validation. |

Les références ont été consultées après la découverte. Le rejeu indépendant des cinq requêtes Nobel a retrouvé trois liaisons et trois preuves historiques par requête sur chaque graphe. Ce rejeu ne transforme pas N04 en motif découvert. Le cas ORG négatif garde sept centres génériques et zéro liaison paramétrée. Le cas Nobel garde 1 022 centres génériques typés `LaureateAward` et zéro liaison pour Marie Curie, chimie 1903. SPARQL conserve les deux URI distinctes de Chemistry et les compte séparément par classe.

Le [graphe synthétique](controles/sans-types.ttl) ne contient aucun type. Ses trois prédicats ont chacun deux centres sur trois, leurs paires sont observées et le triplet de prédicats a un support conjoint nul. Sur Nobel complet, l’union des prédicats représentés dans la forme `dbo:Award` au seuil 0,25 a zéro centre conjoint malgré un minimum marginal de 636. Le prédicat `nobel:university` des attributions a 753 centres sur le complet, mais disparaît de cette forme à 1,00. Pour `nobel:motivation`, le problème est différent. Sur le complet, 1 022 attributions ont 2 034 liaisons avec une valeur de langue. Le support tombe à zéro avec la garde `xsd:string` proposée par sheXer. Les arcs sont présents et la garde élimine leurs valeurs.

## Comparaison et suite

Le périmètre commun compare des arcs simples et orientés, dans des étoiles de 1 à 4 arcs sans types ni gardes, à centre distingué. Les sorties 09-A sont dédupliquées par graphe et projetées dans ce périmètre. Les candidats hors taille ou sans un arc relationnel sont comptés à part. Les contraintes sémantiques effacées, les familles, les tailles et les statuts natifs dédupliqués sont conservés dans les résultats. Les identifiants des étoiles sont calculés à partir des arcs et contraintes triés. Pour les motifs sheXer natifs, la déduplication tient compte du renommage des variables et des gardes.

Dans ce périmètre, toutes les projections sheXer sont retrouvées par les Characteristic Sets. L’union n’augmente donc pas le nombre de structures couvertes. Les Characteristic Sets ajoutent notamment des combinaisons mixtes entrantes et sortantes, dont N02 et les couples `org:member` entrant avec `foaf:firstName` ou `foaf:surname` sortant. Hors de la projection commune, sheXer apporte des liens entre formes, des cardinalités, des contraintes de cible et des cas à plus de quatre arcs. Ces informations fournissent des pistes de classement et de composition, avec les limites de datatype observées. Un bénéfice hybride en **couverture structurelle** n’a pas été mesuré ici. L’apport sémantique de ces métadonnées mérite une évaluation séparée.

Les étoiles ORG et année–catégorie, ainsi que la chaîne orientée N02, ont des témoins et constituent des candidats pour de futures competency questions. Pour le périmètre minimal de la soumission, **GraMi n’est pas nécessaire** si les références retenues sont des étoiles et des chemins à deux arcs avec centre commun. Si N04 et d’autres motifs à plusieurs centres doivent être découverts automatiquement, il faut comparer une composition explicite et une méthode de fouille multi-centres. L’architecture définitive reste ouverte.

## Rejeu

Depuis la racine du dépôt, avec l’environnement Poetry 08-A.

```sh
b=essai-09-pattern-extraction/characteristic-sets
PYTHONHASHSEED=0 poetry run python "$b/comparer.py"
PYTHONHASHSEED=0 poetry run python -m unittest discover -s "$b" -v
for f in "$b"/visualisations/*.dot; do dot -Tpng "$f" -o "${f%.dot}.png"; done
```

Les 34 tests historiques ont été rejoués avec les scripts des essais précédents et les 9 nouveaux tests ont réussi. Les fichiers de 09-A, les graphes, le verrou et le moteur historique ont été préservés. Aucun nouveau KG, LLM, commit ou push n’a été utilisé.
