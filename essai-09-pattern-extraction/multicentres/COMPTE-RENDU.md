# Essai 09-C — Motifs RDF multi-centres

**26 novembre 2026. La composition bornée retrouve automatiquement le noyau de N04 et son extension à cinq arcs sur les deux graphes Nobel.** L’architecture minimale proposée conserve les Characteristic Sets orientés de 09-B, leur ajoute la composition multi-centres et valide les motifs en SPARQL. sheXer peut enrichir le catalogue avec des profils sémantiques. GraMi reste une baseline de comparaison.

## Audit et exécution de GraMi

Mohammed Elseidy, Ehab Abdelhamid, Spiros Skiadopoulos et Panos Kalnis, « GRAMI: Frequent Subgraph and Pattern Mining in a Single Large Graph », *Proceedings of the VLDB Endowment*, 7(7), p. 517–528, 2014, DOI 10.14778/2732286.2732289. L’expérience prolonge les signatures de Thomas Neumann et Guido Moerkotte, ICDE 2011, p. 984–994, DOI 10.1109/ICDE.2011.5767868. [Article GraMi](https://repository.kaust.edu.sa/bitstreams/62cd2bc5-3d1a-4b9d-acb9-9824de8cacf8/download) · [Characteristic Sets](https://portal.fis.tum.de/en/publications/characteristic-sets-accurate-cardinality-estimation-for-rdf-queri/)

Le [dépôt officiel GraMi](https://github.com/ehab-abdelhamid/GraMi) a été audité au commit `d2875ae80afa2f141323a3f6b89a387787fcda38`, daté du 3 juin 2018. Le projet se présente comme GraMi v1. Le fichier de licence annonce GNU LGPL et contient le texte LGPL 2.1. Les en-têtes Java inspectés parlent de « version 2 » ou ultérieure. Le texte de la licence du logiciel est distinct de la licence de l’article. Le code tiers a été compilé dans un clone temporaire, sans être intégré au dépôt du projet.

Le dépôt fournit quatre variantes Java, orientées ou non, pour les sous-graphes ou les motifs avec relations à distance. Le programme d’extraction de sous-graphes orientés a été testé sous OpenJDK 21.0.9 ARM64. La compilation a d’abord échoué sur deux imports inutilisés retirés du JDK. La suppression de ces imports suffit à compiler le module, sans changement de logique. Le [correctif](grami/compatibilite-java21.patch) est archivé. La première mesure sous bac à sable a aussi montré que `/usr/bin/time -l` échouait à interroger `sysctl kern.clockrate`. Le rejeu autorisé a fourni les sorties et le RSS des exécutions terminées.

Le format `.lg` encode des identifiants entiers de sommets et des labels numériques de sommets et d’arêtes. La variante testée accepte les graphes orientés et ces deux types d’étiquettes. Son seuil est le **Minimum Node Image** (MNI), qui prend le minimum, sur les sommets du motif, du nombre d’images distinctes dans des correspondances injectives. Le fichier `Output.txt` contient le temps, le nombre de motifs et leurs listes de sommets/arcs. Il ne fournit ni les correspondances sommet–instance ni une mesure exacte par motif. Le lanceur permet de limiter la répétition d’un label de sommet. La variante inspectée ne propose pas de borne directe du nombre d’arcs RDF. Le filtre de 1 à 5 arcs est donc appliqué après décodage. Chaque processus GraMi est limité à 3 s et à un heap JVM de 384 Mio. La mémoire native est distincte du heap et le RSS est relevé quand le processus termine normalement.

## Transport RDF et contrôles synthétiques

Les dictionnaires archivés préservent les termes URI, les nœuds anonymes, les formes lexicales, datatypes et langues, les prédicats et les types explicites. `rdf:type` est conservé en métadonnées pendant la fouille structurelle. Le décodage des fichiers `.lg` et des métadonnées redonne exactement le graphe figé.

L’encodage direct exprime un triplet comme un arc orienté étiqueté. La fouille directe a omis la boucle du témoin et au moins une des arêtes parallèles du contrôle. L’encodage par incidence crée un sommet par assertion, étiqueté par le prédicat, et deux arcs orientés de rôles distincts. Le décodage d’un motif exige les deux rôles. Cette projection a retrouvé les boucles et arêtes parallèles sur les contrôles. Elle double le nombre d’arcs relationnels et ajoute un sommet par triplet projeté. Sur Nobel complet, 37 093 triplets hors type deviennent 74 186 arcs et 56 884 sommets. Sur l’extrait, 3 495 triplets deviennent 6 990 arcs et 5 562 sommets. Un motif d’incidence incomplet n’est pas une preuve RDF. Les tailles brutes de fouille sont séparées des tailles RDF.

Les [attendus synthétiques](controles/attendus.json) couvrent les relations directes, chaînes, étoile, motif à deux centres, triangle, cycle, parallèles, boucle et chemins convergents ou séparés. Le cas alias a une liaison BGP où l’origine et la destination sont la même URI. Sa correspondance injective a un MNI nul pour la chaîne à trois variables. La composition conserve l’identité réellement vue dans son témoin et produit alors le motif cyclique, tandis que la validation SPARQL accepte également la chaîne avec alias. Les correspondances injectives et les liaisons BGP sont comptées séparément.

## Composition et validation

La composition réutilise l’index et les signatures orientées de 09-B. Elle étend des étoiles par les arcs d’un voisin réellement observé, compose autour d’un terme partagé et protège les fermetures de triangles par un passage dédié. Une ressource répétée dans le témoin reste une variable unique. Les priorités utilisent la rareté des prédicats, des groupes de signatures et des plafonds par famille. Les références ne sont pas chargées pendant cette étape.

Le protocole borne les motifs à 5 arcs et 6 variables, les voisinages retenus à 48 arcs, le nombre de centres visités à 5 000 et la découverte à 10 s par graphe. Le plafond de 180 motifs par taille et famille est porté à 540 pour les cycles de 4 ou 5 arcs. Les profils des objets littéraux accompagnent les témoins. La canonicalisation conserve prédicats, constantes, orientations et identités partagées. Elle groupe les variables par incidence puis teste exhaustivement les permutations restant possibles. Un motif RDF, un motif avec centre distingué et un futur template avec variable de réponse désignée ont des identités séparées.

Chaque motif émis dispose d’un BGP archivé. Le parcours RDF borné compte liaisons distinctes, preuves distinctes et images par variable, avec MNI injectif recalculé lorsque le parcours est exhaustif. Aucun centre privilégié n’est inventé. La validation est limitée à 2 500 liaisons, 16 000 états ou 45 ms par motif, et à 14 s de comptage par graphe. Des témoins issus de la découverte restent vérifiés par appartenance quand le comptage global est interrompu. Le moteur historique a été utilisé sur une sélection de motifs et sur les références. Les contrôles historiques vérifient aussi les deux jointures négatives, dont Marie Curie en chimie en 1903.

## N04 et couverture du périmètre

Sur chacun des graphes Nobel, la composition a découvert le même triangle relationnel avec les deux voies convergeant vers **une même variable lauréat**. Elle a également découvert les extensions avec l’année, la catégorie et les deux réunies. Ces cinq arcs viennent de la découverte générique. Le premier témoin de ce motif ne portait pas nécessairement tous les types de référence.

Pour contrôler la preuve complète, les paramètres historiques ont été appliqués au BGP découvert. Les types explicites communs aux trois solutions ont alors été ajoutés automatiquement au profil de chaque variable. Ces profils contiennent les trois types Nobel attendus, ainsi que des types FOAF et DBpedia supplémentaires. La sélection des trois contraintes pour l’égalité stricte est guidée par la référence. La [requête assemblée](requetes/n04-assemble.rq) redonne **trois preuves exactes de huit triplets sur chacun des deux graphes**. La découverte du motif à cinq arcs est autonome. La sélection du paramètre et des trois types nécessaires à cette preuve exacte relève du contrôle.

La passe de composition seule est tronquée sur Nobel. Dans le rejeu observé, elle n’a pas réémis certaines étoiles ou chaînes qui figurent déjà dans le catalogue 09-B. Il faut donc conserver ce catalogue dans l’architecture proposée et ajouter les nouveaux motifs. Le moteur historique confirme N01, N02, N03, N04 et le contrôle année–catégorie sur les deux graphes. ORG Membership est retrouvé et le graphe ORG négatif ne donne aucune liaison pour les paramètres historiques.

## Comparaison et décision

GraMi par incidence et la composition couvrent les mêmes motifs RDF complets sur les petits contrôles terminés. En encodage direct, les motifs à boucle ou arêtes parallèles constituent des écarts vérifiés en faveur de la composition. Sur ORG au seuil MNI 5, GraMi trouve 15 motifs RDF décodés et la composition retrouve les mêmes au même seuil recalculé. Les encodages direct et par incidence donnent les mêmes 15 motifs. L’incidence produit 227 motifs bruts dont 212 sont incomplets au sens RDF. Cette différence est un effet du codage. Au seuil 5, la mesure observée est d’environ 0,51 s et 72 Mio de RSS en direct, contre 0,79 s et 154 Mio par incidence.

Les seuils 1 et 2 sur ORG et les seuils 1, 2 et 5 sur Nobel-small dépassent 3 s. Le Nobel complet n’a pas été lancé, conformément au garde-fou lié à l’extrait. Ces exécutions ne permettent pas d’estimer un écart de couverture sur Nobel. Dans les comparaisons terminées, aucun motif supplémentaire de GraMi n’a été établi. Les nombres de candidats de composition sur Nobel incluent des motifs rares et des comptages indéterminés, et ne servent pas de mesure relative de rappel face à GraMi.

Pour la soumission ESWC, le périmètre minimal proposé est **relations directes, étoiles typées, chaînes orientées bornées et un contrôle multi-centres N04**. Les Characteristic Sets et la composition forment le moteur principal expérimental. sheXer reste complémentaire pour les profils. GraMi ne justifie pas une intégration dans ce périmètre au vu des résultats mesurés. Cette décision pourra être réévaluée si la couverture de cycles plus longs ou l’exhaustivité de la fouille deviennent nécessaires. La génération textuelle et le resampling restent hors de l’essai.

## Rejeu

Le manifeste fixe les entrées, versions, seuils et budgets. Depuis la racine du dépôt, avec Python 3.12.3 et RDFLib 7.6.0 de Poetry.

```sh
b=essai-09-pattern-extraction/multicentres
PYTHONHASHSEED=0 poetry run python "$b/composer.py"
PYTHONHASHSEED=0 poetry run python "$b/grami_runner.py" /chemin/vers/classes-grami
PYTHONHASHSEED=0 poetry run python "$b/comparer.py"
PYTHONHASHSEED=0 poetry run python -m unittest discover -s "$b" -v
for f in "$b"/visualisations/*.dot; do dot -Tpng "$f" -o "${f%.dot}.png"; done
```

Pour compiler, utiliser le clone officiel au commit vérifié, appliquer `grami/compatibilite-java21.patch` dans le clone, lister les fichiers Java de `GRAMI_DIRECTED_SUBGRAPHS/src` dans un fichier d’arguments, puis lancer `javac -encoding ISO-8859-1 -d /chemin/vers/classes-grami @sources.txt`. Les résultats GraMi déjà archivés permettent de rejouer la comparaison sans recompiler. Les 43 tests historiques et les 11 nouveaux ont réussi. Les captures et le moteur historique ont été préservés. Aucun commit ni push n’a été effectué.
