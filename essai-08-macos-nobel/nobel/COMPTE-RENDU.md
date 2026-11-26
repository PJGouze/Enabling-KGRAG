# Essai 08-B — Acquisition et préparation du KG Nobel

**26 novembre 2026 · Verdict favorable pour l’essai 08-C.** Le graphe d’instances officiel compte 43 881 triplets. L’extrait reproductible `nobel-small` en contient 3 997. Six exemples SPARQL exécutés sur les deux graphes fournissent des cas concrets pour la généralisation du moteur de reconstruction.

## Provenance et acquisition

La recherche par noms, extensions RDF et mentions dans le dépôt et ses répertoires locaux associés (`../Enabling_KGRAG` et `../cluster`) n’a trouvé aucune version Nobel antérieure. Les essais Queryfy et Q²Forge archivés utilisent ORG. Aucune version de référence Nobel n’a donc été identifiée localement pour établir une comparaison avec ces outils.

L’ancien dump `dump.nt`, référencé par LOD Cloud, a répondu HTTP 200 en servant une page HTML. L’interface officielle `/sparql` donne accès au service `/store/sparql`. Les demandes `CONSTRUCT` en Turtle, RDF/XML, N-Triples et JSON-LD ont toutes répondu HTTP 406. Le repli a été un seul `SELECT ?s ?p ?o` par graphe nommé, en SPARQL Results JSON. Ce format transporte les termes RDF (URI, types, langues et identifiants anonymes) depuis SPARQL. La conversion locale les a préservés. [Interface officielle](https://data.nobelprize.org/sparql) · [Fiche LOD Cloud](https://lod-cloud.net/dataset/nobelprizes/)

Le service donne 43 937 lignes dans le graphe par défaut. La requête par graphes nommés en rend 43 881 dans `store/6` (instances) et 56 dans `store/7` (catalogue DCAT), soit la même somme. Les deux réponses donnent exactement les nombres attendus de lignes et de triplets RDF distincts. Le catalogue est archivé séparément. Les prix observés couvrent 1901 à 2026. La capture est datée et hachée, car le service vivant ne fournit pas d’identifiant de version immuable. Les 88 792 triplets indiqués sur LOD Cloud se rapportent à une autre observation et leur écart avec la capture ne quantifie pas une perte de données.

Le catalogue officiel indique **CC0 1.0** pour sa distribution Linked Data. La **documentation 2.0**, datée du 29 juin 2021, indique **CC BY 4.0**. Le fichier OWL servi séparément par `/terms` annonce **version 0.1** et ne porte pas de déclaration de licence explicite. Il est conservé localement. Aucun vocabulaire complémentaire n’a été nécessaire. [Portail Nobel Linked Data](https://data.nobelprize.org/) · [Spécification courante](https://data.nobelprize.org/specification/) · [Spécification 2.0](https://data.nobelprize.org/specification/2.0/) · [Fichier OWL](https://data.nobelprize.org/terms)

## Inventaire RDF

| Mesure | Graphe complet | Extrait |
|---|---:|---:|
| Triplets | 43 881 | 3 997 |
| Sujets distincts | 4 127 | 648 |
| Objets distincts | 19 757 | 1 861 |
| URI distinctes | 4 214 | 831 |
| Nœuds anonymes | 64 | 12 |
| Littéraux distincts | 15 551 | 1 262 |
| Prédicats distincts | 29 | 29 |
| Classes instanciées | 9 | 9 |
| Ressources multitypées | 2 661 | 208 |
| Ressources avec au moins une annotation lexicale | 4 127 | 294 |
| Sommets du graphe structurel | 4 249 | 814 |
| Composantes faibles | 1 | 1 |

Les termes distincts sont comptés par identité RDF. Le compte d’URI comprend les trois positions. Les valeurs distinctes sont comptées avec leur forme lexicale, leur datatype et leur langue. Les annotations lexicales visées sont `rdfs:label`, `skos:prefLabel`, `skos:altLabel` et `foaf:name`. Les relations entre classes comptent chaque paire de types explicites sur les extrémités d’un triplet hors `rdf:type`. Un triplet peut contribuer à plusieurs paires. Les histogrammes de degré et les composantes utilisent les sujets et objets non littéraux, nœuds anonymes compris. Chaque triplet non littéral contribue un arc, y compris `rdf:type`, et les composantes ignorent l’orientation. Les quantiles utilisent le rang supérieur et incluent les degrés nuls.

Le chargement des instances prend environ une demi-seconde, pour un pic RSS du processus d’environ 90 Mio à la fin du chargement. Le détail mesuré se trouve dans [chargement.json](statistiques/chargement.json). Le RSS est un maximum cumulé du processus et la mesure de l’ontologie inclut donc les étapes qui la précèdent. RDFLib conserve les 33 littéraux `xsd:date` distincts mal formés et avertit lors de leur conversion en valeurs Python. Les traces consignent ces avertissements. Toute évaluation ultérieure de filtres temporels devra tenir compte de ces dates partielles.

## Ontologie

Le fichier OWL contient 96 triplets, 4 classes déclarées, 9 propriétés déclarées et aucun `owl:imports`. Il couvre 3 des 9 classes instanciées et 9 des 29 prédicats. L’[inventaire ontologique](statistiques/ontologie.json) détaille classes, propriétés, sous-classes, domaines, ranges, annotations, axiomes et couvertures lexicales. Les déclarations sont comparées uniquement aux types explicites. Par exemple, le domaine de `nobel:category` est `nobel:NobelPrize`, alors que le prédicat apparaît aussi sur 1 022 attributions. Le domaine déclaré de `nobel:share` et `nobel:sortOrder` est `dbo:LaureateAward`, tandis que les 1 022 sujets correspondants portent d’autres types explicites, dont `nobel:LaureateAward`. Ces écarts de vocabulaire ne constituent pas des erreurs d’inférence. Aucun raisonnement ni aucune matérialisation n’a été exécuté.

## Extrait et comparaison

La population candidate comprend les 4 127 URI Nobel qui apparaissent comme sujets. Les candidats sont triés par SHA-256 de la graine `nobel-08b-v1`, d’un séparateur nul et de l’URI, avec l’URI comme départage. Les 22 ancres effectivement retenues figurent dans les [métadonnées de l’extrait](extraits/echantillonnage.json). L’algorithme visite les liens entrants et sortants jusqu’à deux transitions, puis conserve les triplets incidents aux sommets visités. Les littéraux et types sortants sont conservés comme attributs. Les liens `rdf:type` ne sont pas traversés, et les types entrants ne sont pas collectés. Les URI de degré relationnel supérieur à 40 sont conservées aux frontières. Les nœuds anonymes rencontrés sont suivis au-delà de la limite si nécessaire pour préserver leurs liens incidents. Un voisinage qui ferait dépasser 4 000 triplets est écarté en bloc. Un candidat déjà sujet de l’extrait n’est plus pris comme ancre.

Les identifiants anonymes sont rendus stables par leurs lignes incidentes quand aucun nœud anonyme n’en référence un autre, ce qui est le cas ici. L’inclusion a été vérifiée dans le graphe source sous le même renommage, puis la relecture de l’export N-Triples a été vérifiée par isomorphisme. Le rejeu indépendant depuis la capture donne les mêmes octets pour le graphe converti et l’extrait.

L’extrait couvre les 9 classes et les 29 prédicats, avec 117 lauréats, 67 attributions et 24 prix explicitement typés contre respectivement 1 003, 1 022 et 636 dans la source. Les distances en variation totale sont de 0,198 pour les classes et 0,178 pour les prédicats. La part des assertions de type `nobel:Laureate` augmente de 8,53 points, celle de `nobel:NobelPrize` diminue de 4,59 points et celle des triplets `rdfs:label` diminue de 7,41 points. Le degré moyen passe de 4,82 à 2,69. Le budget et la règle sur les hubs favorisent des voisinages de taille modérée. Les frontières laissent aussi des objets sans leurs propres annotations. L’extrait sert à développer et rejouer des cas, et sa représentativité statistique n’est pas établie. [Comparaison détaillée](statistiques/comparaison.json)

## Préparation de l’essai 08-C

Les six requêtes archivées ciblent le [prix de chimie 2014](https://data.nobelprize.org/resource/nobelprize/Chemistry/2014). Les deux graphes donnent les mêmes liaisons pour ces requêtes. Le prix pointe directement vers trois lauréats par `nobel:laureate`. Il pointe aussi par `dcterms:hasPart` vers trois attributions qui portent chacune `nobel:laureate` vers l’un des mêmes lauréats. Les deux voies donnent donc deux preuves candidates par lauréat. Les arcs `nobel:year` vers `2014` typé `xsd:integer` et `nobel:category` vers `http://data.nobelprize.org/terms/Chemistry` fournissent les branches de l’étoile et des contraintes de jointure. Les URI exactes des attributions et des lauréats ainsi que les solutions figurent dans [les résultats SPARQL](controles/resultats.json). La requête avec `UNION` sert à constater les voies alternatives. Leur reconstruction par le moteur relève de 08-C.

## Reproduction

Depuis la racine du dépôt, avec Poetry 2.5.2 et le `.venv` de 08-A.

```sh
racine_nobel=essai-08-macos-nobel/nobel
poetry run python "$racine_nobel/acquisition.py"
poetry run python "$racine_nobel/analyser.py"
poetry run python -m unittest discover -s "$racine_nobel" -v
```

Une nouvelle capture peut être effectuée avec `acquisition.py --telecharger --racine <nouveau-dossier>` puis analysée avec `analyser.py --racine <nouveau-dossier>`. Pour un rejeu historique exact, utiliser les octets locaux et les empreintes du [manifeste](manifest.json). Le JSON brut des instances, sa version N-Triples et le fichier OWL sont ignorés localement par Git. Le test d’intégration nécessite la capture préparée localement.

Les quatre tests Nobel et les treize tests historiques ont réussi. Les cinq résultats JSON historiques comparés concordent avec 08-A. Les fichiers de 08-A sont conservés. Le rejeu n’a utilisé aucun LLM. [Rejeu historique](traces/historique.log) · [Reproductibilité](traces/reproductibilite.log)
