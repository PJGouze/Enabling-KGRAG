# Essai 11 — Dataset Composer et resampling structurel contrôlé

Les allocations A, B et C totalisent chacune 1 000 unités structurelles sur Nobel et Nobel-small, et 17 sur ORG et ORG négatif. Les champs de capacité, de quota réalisable et de quota non satisfait valent `null`. Le compteur de questions générées vaut 0.

## Audit de départ

Les quatre exports de l’essai 10 se réimportent après validation de l’empreinte canonique du KG, de la version du moteur et de l’appartenance des identifiants au catalogue. Les quatre fichiers RDF et les quatre archives de catalogue concordent avec les SHA-256 de l’essai 09-E/F. Les sélections de l’essai 11 enregistrent aussi l’identité du catalogue. Les graphes, catalogues et résultats historiques ont été conservés.

Les catalogues distinguent l’identifiant topologique, l’identifiant relationnel, l’identifiant sémantique et les identités enracinées possibles. Les types et gardes effectifs entrent dans le BGP ou son filtrage. Les profils observés, la classification et la provenance permettent d’analyser les motifs. Les 8 880 entrées ont un statut de support archivé `unknown` au niveau du motif entier. Certaines possèdent des témoins, des bornes inférieures ou des mesures de centres de portée différente. Le recompte d’un BGP peut produire des résultats exacts dans le budget, ou une borne inférieure lorsque le parcours s’arrête.

## Allocations et diversité

Les trois scénarios sélectionnent tous les motifs de chaque catalogue. A pondère les familles selon leurs effectifs. B partage le poids entre les familles présentes à parts égales. C attribue un poids de famille de 4 à `cycle`, `tree` et `triangle` lorsqu’elles sont présentes, et un poids relatif de 5 aux motifs qui cumulent une provenance `composition` et le tag `multi_center`. C utilise donc un critère structurel et une provenance reproductibles.

Sur Nobel complet, A, B et C attribuent respectivement 382, 589 et 866 unités aux motifs correspondant au critère de C. Le nombre de motifs avec un quota positif passe de 1 000 à 734 puis 648. Ces valeurs décrivent l’effet de la pondération et de la granularité entière. Le [tableau des résultats](TABLEAU.md) détaille les quotas et la diversité.

Pour le sampling RDF, nous avons repris l’identifiant exploré dans l’essai 10 sur chaque KG, avec une seed de 42, une limite de 100 liaisons, une limite de 2 500 états et un échantillon maximal de 10 liaisons. La preuve de chaque liaison conserve les égalités de variables, les types et les gardes du motif. Nobel complet a atteint le plafond de liaisons. Ses dix résultats proviennent de la population explorée, avec un biais possible lié à l’ordre du parcours. Les trois autres parcours ont été exhaustifs dans ce budget. Un test à deux variables symétriques trouve deux liaisons distinctes avec la même preuve. Un autre combine boucle, relations parallèles, jointure, nœud anonyme, étiquette de langue et type explicite.

## Contrôles et performances

L’API contrôle les empreintes, les motifs absents, les familles absentes, les poids négatifs ou tous nuls, les allocations impossibles, les supports inconnus ou partiels et les plans altérés. Trois plans supplémentaires illustrent la pondération avec un recompte exact réel et l’exclusion explicite d’un motif de support inconnu. Le plan de l’interface Nobel a donné la même allocation après validation Python et rejeu CLI. Pour chaque KG, les deux processus CLI sous `PYTHONHASHSEED=1` et `777` ont reproduit l’allocation de l’API octet pour octet et obtenu les mêmes échantillons RDF.

Le parcours Chrome local a sélectionné les résultats d’une recherche sur Nobel complet, modifié un poids et le nombre cible, ouvert le Pattern Inspector et réimporté le plan. Le passage à ORG a effacé la sélection et restauré les paramètres par défaut. La réimportation du plan Nobel a été rejetée. Le contrôle navigateur a intercepté les requêtes HTTP et surveillé les WebSockets. Aucune requête externe ni erreur JavaScript n’a été observée. Les [captures de pondération](captures/nobel-ponderation.png) et de [distribution](captures/nobel-distributions.png) proviennent de ce parcours.

Les mesures ont été prises en local sous macOS 15.0 ARM64, Python 3.12.3, Poetry 2.5.2 et RDFLib 7.6.0. Les opérations légères comptent trois répétitions, après chargement des fichiers, dans un même processus. Le recompte et le sampling ont chacun une mesure par KG. Le pic RSS du protocole couvre le processus Python, avec lecture des graphes et des catalogues. Le RSS du navigateur est mesuré pour les processus Python du serveur. Les temps de préparation des tables sont des opérations Python et le temps d’apparition de l’allocation est mesuré séparément dans Chrome. Les observations décrivent ce parcours et ce matériel.

Les 82 tests historiques et les 9 nouveaux tests passent. Les cinq sorties JSON de l’essai 08-A correspondent octet pour octet à leurs références. Le verrou Poetry et la présence du module et du schéma dans la roue ont été vérifiés.

Le [guide en anglais](../docs/sampling.md) définit les unités, les stratégies, les biais et le contrat de génération. Les [commandes de rejeu](traces/commandes.md), les [mesures brutes](resultats.json) et le [manifeste](manifest.json) accompagnent les artefacts. Le plan réserve le champ `templates` à l’essai 12.
