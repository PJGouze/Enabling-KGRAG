# Essai 12-C · Instanciation, réponses et preuves

**27 novembre 2026.** Le moteur projette les liaisons RDF complètes sur les paramètres, déduplique ces tuples et produit les réponses et preuves associées. Il mesure séparément la capacité formelle et la capacité portable. Le checkpoint de départ est 98b9295733007b686ecc95b062e7c84081a7c737, tag checkpoint-2026-11-26.

## Audit et décisions

Le contrat, les contraintes et les identifiants de 12-A sont réutilisés. Le catalogue et les profils de 12-B fournissent les orientations et la stratification. Le moteur reprend Matcher, les gardes RDF et l’instanciation de triplets du validateur principal, ainsi que le principe de collecte bornée et de graine explicite de sampling. Le compilateur 12-A produit les deux SELECT. Le moteur historique reconstruit les preuves des paramétrages compatibles dont la recherche interne est terminée. Les gardes RDF restent évaluables en interne et le FILTER externe ORG reste hors du fragment historique.

La capacité portable exige des paramètres sérialisables sans perte d’identité et un ensemble complet et non vide de réponses entièrement portables. Les nœuds anonymes restent dans les preuves et dans les réponses internes. Une identité d’instance associe l’empreinte du graphe au template et à son tuple canonique. Les compteurs bruts restent distincts de ceux après quotient par les automorphismes préservant les rôles.

## Portefeuilles

- **A** reprend les orientations historiques relationnelles retrouvées automatiquement par 12-B. Les paramètres sont découverts dès le départ sur le graphe. Les valeurs historiques sont réservées aux contrôles de comparaison.
- **B** échantillonne des motifs de tout le catalogue par famille topologique, génère leurs orientations et sélectionne avec la graine 12 selon la famille, le nombre de paramètres et la nature RDF observée de la réponse.
- **C** prend quatre templates par graphe et politique dans les sorties 12-B, avec une sélection stratifiée commune. Ces portefeuilles mesurent les sorties retenues par les différentes politiques sous leurs limites historiques.
- **D-typed** sépare les variantes avec types sélectionnés explicitement des exécutions relationnelles automatiques.

Les 24 parcours couvrent quatre graphes et 106 occurrences de templates, dont 87 capacités formelles exactes et 19 bornes inférieures. Ils ont produit 276 documents, dont 206 vérifiés avec toutes leurs liaisons de preuve exportées. Ces effectifs peuvent inclure plusieurs occurrences d’une même instance dans différents portefeuilles.  A et D utilisent le plafond de 4 200 liaisons et 32 000 états pour la découverte. B et C utilisent 240 liaisons, 4 000 états et 96 tuples. Les documents des instances conservent au maximum 24 liaisons de preuve chacun. Un second budget de calcul par tuple borne séparément la recherche de preuves. Les artefacts indiquent les arrêts de parcours, les limites de conservation et les motifs d’inéligibilité. Les sommes par portefeuille décrivent ses occurrences et ne s’additionnent pas entre politiques.

## Contrôles de référence

- **ORG.** Les trois orientations relationnelles ont des capacités exactes de 4, 6 et 6, confirmées indépendamment. Les variantes typées donnent les mêmes capacités sur ce graphe. L’affectation historique de Charles produit trois triplets relationnels et quatre avec le type Membership. Le graphe négatif conserve des tuples satisfaisables mais aucun pour la paire Chief Research Officer et Research Department avec une affectation commune. Le BGP séparé et le contrôle externe RDFLib avec FILTER donnent une liaison.
- **Nobel.** Les cinq orientations relationnelles ont des capacités exactes sur l’extrait et le graphe intégral. Sur Nobel intégral, N04 passe de 634 tuples relationnels à 632 tuples typés. Année–catégorie–lauréat passe de 1 272 à 636. Les deux URI Chemistry distinctes restent présentes dans les rôles ou preuves appropriés. N03 rejoue une réponse littérale avec plusieurs liaisons. N04 conserve les jointures et ses preuves de huit triplets dans le contrôle typé.
- **RevOnt.** Les variantes sans rôle, sans catégorie ou sans année ainsi que le BGP à affectations séparées ont été rejoués sur les mêmes références formelles. Les URI des deux « John » produisent des instances distinctes avec les réponses Hopfield et Cornforth. L’identité d’un contrat reste distincte de la projection qu’il peut partager avec un autre contrat.
- **Synthétique et reproductibilité.** Les tests couvrent entre autres la capacité globale, les corrélations de paramètres, les formes lexicales numériques, les langues, les nœuds anonymes, les réponses mixtes, les gardes et les deux limites de preuve. Un cas symétrique compte quatre tuples bruts et trois classes. Le rejeu CLI sous deux graines de hachage produit des sorties identiques. Les deux stratégies de sélection de tuples parcourent la même population exacte ORG. Sur un préfixe incomplet, le tirage reproductible ne représente que le préfixe.

Le SELECT non lié du N04 typé sur le graphe intégral a été interrompu après création de grands intermédiaires. Le comptage indépendant utilise désormais evalBGP de RDFLib sur les mêmes triplets analysés, dans l’ordre des jointures. Les requêtes liées et le moteur historique sont restés intacts. Sur ce rejeu, les processus de portefeuille ont pris entre 0,18 et 23,08 s, pour des pics RSS de 44 à 335 Mio. Les temps incluent le chargement et les contrôles. Les limites internes ne constituent pas une limite dure pour RDFLib.

## Préparation du Composer

Un futur quota d’instances pourra s’appuyer sur la capacité par template et par graphe, la distribution des orientations, la portabilité demandée et les statuts de complétude. Un déficit confirmé et un déficit apparent sous budget demandent des décisions de redistribution différentes. Les instances doivent être dédupliquées par identité avant toute agrégation entre provenances. Les seize plans historiques et leur schéma sont préservés. Les capacités formelles ne prédisent pas le nombre de questions naturelles exploitables.

[Tableau](TABLEAU.md) · [Résultats](resultats.json) · [Documentation anglaise](../../docs/template-instantiation.md) · [Note ESWC](NOTE-ESWC.md) · [Commandes](traces/commandes.md)
