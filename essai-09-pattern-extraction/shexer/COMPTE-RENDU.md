# Essai 09-A — Découverte de motifs RDF avec sheXer

**26 novembre 2026 · sheXer est un générateur de candidats à valider sur les instances.** Il fournit un profil structurel par classe, des types de valeurs, des propriétés entrantes et sortantes et des liens entre formes. Ses fréquences et ses cardinalités ne suffisent pas pour établir la cooccurrence des branches, relier les mêmes variables dans plusieurs formes ou retrouver les paramètres d’une question. L’intégration définitive reste à comparer en 09-B.

## Audit et installation

sheXer 2.7.3.1 a été installé dans `.venv-shexer`, créé avec le CPython 3.12.3 ARM64 de 08-A. La distribution PyPI est une roue Python universelle. La dépendance `lightrdf` 0.4.0 a compilé une roue macOS ARM64. RDFLib 7.6.0 est installé dans les deux environnements. La licence **Apache-2.0** a été vérifiée sur GitHub et dans la roue. Le tag GitHub `2.7.3.1` pointe vers `bfa82aebe8479eb42f5dfba054f221c72e7c21d3`. Les empreintes PyPI et le gel des dépendances sont archivés. [Dépôt officiel](https://github.com/weso/shexer) · [Version installée](https://pypi.org/project/shexer/2.7.3.1/)

L’API Python expose `Shaper` et l’installation ne déclare aucun point d’entrée CLI sheXer. La documentation décrit les entrées locales Turtle et N-Triples, les graphes RDFLib, les chaînes, les fichiers distants et les endpoints SPARQL. Les sorties ShExC et SHACL Turtle ont été testées. Le choix des nœuds peut se faire par classe, en mode toutes classes ou par ShapeMap. Le [contrôle ShapeMap](formes/groupe-org.smap) a généré une forme ShEx en regroupant deux URI explicites. Il est indépendant des extractions par classe. Les profils distinguent les types de valeurs et les cardinalités, y compris les nœuds anonymes et les littéraux. Les essais ORG et Nobel ont utilisé uniquement les fichiers locaux figés.

La référence scientifique vérifiée est Daniel Fernandez-Álvarez, Jose Emilio Labra-Gayo et Daniel Gayo-Avello, « Automatic extraction of shapes using sheXer », *Knowledge-Based Systems*, vol. 238, article 107975, 28 février 2022, DOI 10.1016/j.knosys.2021.107975. [Article](https://doi.org/10.1016/j.knosys.2021.107975)

## Protocole et adaptateur

Chaque graphe et chaque seuil ont été traités dans un processus neuf. `acceptance_threshold` est le minimum inclusif de la proportion des instances cibles soutenant une contrainte candidate lors du profilage. Le regroupement et la simplification peuvent ensuite modifier la contrainte émise et sa cardinalité. Le mode qui cherche à rendre toutes les instances conformes a été désactivé. Les contraintes candidates sont des fréquences marginales. Le support conjoint publié dans le catalogue compte les **centres distincts** qui satisfont le BGP projeté et ses gardes. Les nombres de liaisons, de liaisons distinctes et de sous-graphes distincts sont séparés.

L’adaptateur construit des branches et une étoile par forme à partir des chemins simples orientés. Les propriétés à variantes ambiguës restent des branches séparées. Il conserve le centre partagé, les valeurs fixes simples, les types explicites, les gardes de datatype et de nature du nœud, et les annotations d’origine. Un lien `sh:node` est projeté comme un type explicite de la cible référencée. Les cardinalités restent des métadonnées. Les disjonctions, négations et chemins complexes sont hors projection. La projection évalue l’existence de faits RDF et ne valide pas la conformité intégrale à une forme SHACL.

La version testée émet `sh:dataType` et place le chemin inverse sous un `sh:property` imbriqué. L’adaptateur reconnaît ces deux conventions de sérialisation et conserve les sorties brutes. L’appel public `profile_graph` échoue avec un `TypeError` dû à des arguments manquants. L’expérience archive le profil déjà calculé via le sérialiseur interne de la même version. Les sources sheXer n’ont pas été modifiées.

Chaque requête est archivée. Sous le budget, le moteur historique reconstruit le BGP, puis les gardes sont appliquées aux liaisons. Les résultats sont comparés au multiensemble produit par SPARQL avec les mêmes gardes. Au-delà d’un majorant de 2 500 liaisons ou d’une seconde de calcul, le rejeu recherche un centre URI témoin et vérifie ses triplets avec une requête bornée. Le délai de secours est aussi d’une seconde. Les comptages hors budget sont laissés vides même lorsqu’un témoin existe. Une étoile sur le Nobel complet a conduit à interrompre le premier calcul sans borne de durée. Les dates mal formées signalées en 08-B restent dans la source et les avertissements RDFLib figurent dans les traces.

## Résultats mesurés

Sur ORG, les quatre seuils donnent 6 formes et 15 contraintes. L’option inverse porte ce total à 20 contraintes, dont cinq chemins inverses. L’étoile projetée autour de Membership a six centres. Sur l’ORG négatif, le motif générique a sept instanciations, les branches historiques rôle et département donnent respectivement une et trois liaisons, et la jointure paramétrée en donne zéro.

Sur Nobel, les neuf classes explicites, dont Laureate, LaureateAward et NobelPrize, sont représentées aux quatre seuils. Sur le complet, relever le seuil de 0,25 à 1,00 réduit les contraintes de 80 à 51 et les prédicats représentés de 29 à 19. L’extrait passe de 80 à 57 contraintes et de 29 à 25 prédicats. Les branches `laureate`, `year`, `category` et `hasPart` nécessaires aux références ciblées restent couvertes. Des propriétés comme `university`, `affiliation` et `deathPlace` disparaissent du profil à 1,00 sur les deux graphes. Le [tableau](TABLEAU.md) donne les mesures par seuil. L’extraction ShExC est de l’ordre de 0,39 s sur le Nobel complet, pour un pic RSS inférieur à 90 Mio lors des extractions mesurées.

Le catalogue contient **722 entrées par configuration**. Parmi elles, **587** ont une instanciation et un comptage exhaustif, **75** n’ont aucune solution sous la projection retenue et **60** sont hors budget. **26** de ces dernières ont un témoin vérifié, et **34** restent sans témoin établi. Un exemple d’écart est `nobel:motivation` sur les attributions. sheXer émet `xsd:string`, alors que les 2 034 triplets correspondants du Nobel complet ont une langue. La garde RDF stricte ne retrouve donc aucune liaison pour cette branche. Le même candidat sans cette garde n’aurait pas la même signification.

ORG, N01, N03 et la structure année–catégorie sont contenus dans une forme plus large ou nécessitent de fixer des paramètres. N02 et N04 peuvent être reconstruits en combinant plusieurs formes. Les compositions ont été rejouées a posteriori avec les requêtes 08-C. Chacune redonne trois preuves exactes sur les deux graphes. N04 exige notamment de réutiliser le **même** lauréat dans le lien direct et dans la branche d’attribution. Cette identité n’est pas découverte par la lecture isolée des formes. Aucune référence paramétrée n’a été émise telle quelle.

## Références et jointures

Les références 04, 05 et 08-C ont été consultées après l’extraction. La comparaison BGP utilise le renommage injectif des variables avec prédicats, orientations et constantes fixes. Le diagnostic par forme contrôle aussi la compatibilité des gardes avec les témoins archivés. Il distingue la couverture dans un BGP déjà produit, la couverture de branches d’une même forme et la combinaison de plusieurs formes. Les paramètres concrets des références restent externes à sheXer. Ce test ciblé ne constitue pas un catalogue exhaustif.

ORG retrouve la forme `Membership` avec `member`, `role` et `organization`. Le ciblage `sh:targetClass org:Membership` et la contrainte séparée `rdf:type` vers la valeur `org:Membership` sont tous deux présents. L’extraction inverse a également trouvé des arcs entrants observés depuis les personnes, rôles et unités. Les affectations de l’ORG négatif conservent la structure générique, alors que la jointure avec les paramètres historiques échoue. Le cas Marie Curie confronte aussi une structure proposée à deux faits réels séparés, physique 1903 et chimie 1911. Le moteur historique et SPARQL retournent zéro preuve pour chimie 1903.

Les formes Nobel détectent `category` sur les contextes de prix et d’attribution. Sur les données, SPARQL conserve séparément `http://data.nobelprize.org/terms/Chemistry` et `http://data.nobelprize.org/resource/category/Chemistry`, et l’inventaire les compte par classe. Sur le complet, 118 prix utilisent la première URI et 198 attributions la seconde. L’extrait donne respectivement 6 et 15. La génération future doit conserver la classe du sujet, l’orientation du prédicat, les URI candidates et leurs labels, ainsi que la preuve que chaque URI satisfait la jointure attendue. Un libellé partagé ou un suffixe identique ne justifie pas une fusion d’URI.

## Visualisation, ontologie et comparaison 09-B

La génération native construit bien du PlantUML. Le transport vers le serveur de rendu distant a été remplacé dans l’appel expérimental par une capture locale du texte natif. Le rendu à distance reste non évalué. Les fichiers DOT et PNG représentent localement les liens typés entre formes. L’API inspectée ne propose pas de paramètre pour enrichir l’extraction avec une ontologie séparée. `instances_file_input` fournit des assertions d’instanciation séparées et n’applique pas d’axiomes. La variante ontologique est donc non évaluée.

En 09-B, des **Characteristic Sets** peuvent mesurer directement les ensembles de prédicats cooccurrents par ressource, dont les étoiles qui perdent du support quand leurs branches marginales sont combinées. Une méthode de sous-graphes fréquents comme **GraMi** peut être comparée sur la chaîne prix → attribution → lauréat, sur la conjonction où le même lauréat est atteint par deux voies et sur les motifs à plusieurs centres. Les contrôles SPARQL d’instanciation restent utiles dans les deux cas.

## Rejeu

Depuis la racine du dépôt, utiliser le Python 3.12.3 de 08-A pour créer le venv d’extraction. Le gel [requirements.txt](requirements.txt) fixe les dépendances installées. L’adaptation et les tests utilisent le venv principal du projet.

```sh
b=essai-09-pattern-extraction/shexer
.venv/bin/python -m venv "$b/.venv-shexer"
"$b/.venv-shexer/bin/python" -m pip install -r "$b/requirements.txt"
for g in org nobel-small nobel; do
  for s in 0.25 0.50 0.75 1.00; do
    PYTHONHASHSEED=0 "$b/.venv-shexer/bin/python" "$b/extraire.py" "$g" "$s"
  done
done
PYTHONHASHSEED=0 "$b/.venv-shexer/bin/python" "$b/extraire.py" org 0.25 --inverse
PYTHONHASHSEED=0 "$b/.venv-shexer/bin/python" "$b/extraire.py" org-negatif 0.25
PYTHONHASHSEED=0 .venv/bin/python "$b/valider.py"
for g in org nobel-small nobel; do dot -Tpng "$b/visualisations/$g.dot" -o "$b/visualisations/$g.png"; done
.venv/bin/python -m unittest discover -s "$b" -v
```

Les 27 tests historiques et les 7 tests de l’adaptateur ont réussi. Le moteur 05, les graphes et le verrou du projet ont été préservés. Aucun KG supplémentaire, LLM, commit ou push n’a été utilisé.
