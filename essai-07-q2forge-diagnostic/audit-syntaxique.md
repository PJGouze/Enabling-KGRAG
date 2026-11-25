# Audit des huit propositions de l’essai 06

Les huit blocs SPARQL proviennent de **quatre exécutions**. Une même exécution peut produire plusieurs propositions via le routeur de correction du scénario 5. Aucun de ces blocs n’a été retenu comme requête finale.

## Provenance des points

Pour chaque tentative, le contenu de `generate_query.messages.content` concorde octet pour octet avec la sortie brute archivée. L’extraction effectuée avec `find_sparql_queries` du backend au commit `b9ffc3c67947e2d6f2e67ad35769d8079d9c40cf` reproduit à l’identique le fichier SPARQL de l’essai 06. Les quatre points figurent déjà dans le texte renvoyé par le modèle, y compris dans les premières tentatives. Le backend extrait le bloc avec son expression régulière et, lors de la validation, préfixe le texte avec des déclarations issues de la configuration. Ces déclarations préfixées n’ont pas de point. L’erreur RDFLib sur la première proposition brute est au premier point, ligne 2, colonne 49. Le décalage dans la trace amont vient du préambule ajouté pour la vérification.

Les premiers prompts contiennent des exemples de structure du graphe en Turtle, dont des déclarations `@prefix … .`. Les prompts de correction disponibles reprennent le texte précédent et le message du validateur. La présence de syntaxe Turtle dans le contexte et l’erreur sont observées ensemble. Cette trace ne permet pas d’établir que le contexte Turtle a causé la production des points. [Prompts, contexte et erreurs](resultats.json) · [Sorties brutes](requetes/brutes/)

## Examen par proposition

| Variante · langue · répétition · tentative | Première erreur après suppression des points | Contraintes et erreurs supplémentaires constatées |
| --- | --- | --- |
| B · anglais · 1 · 1 | Ligne 12, colonne 3. `?person ?organization a org:Role .` contient quatre termes. | Le motif attribué à `org:Membership` présente le même problème. Aucun lien valide n’ancre le rôle ou le département attendu. `?organization` reçoit aussi deux contraintes de type sans instance commune dans le graphe B. |
| B · français · 1 · 1 | Analyse et exécution réussies, zéro liaison. | Le texte contient `org:role` et `org:organization`, mais les deux objets ne sont reliés à aucun identifiant ou libellé attendu. Le sujet commun est typé `vcard:Home` et se donne lui-même comme organisation. Aucun `org:Membership` ni lien `org:member` ne complète le motif. |
| B · français · 1 · 2 | Analyse et exécution réussies, zéro liaison. | Le bloc SPARQL est identique à celui de la tentative 1. Le texte du modèle autour du bloc a changé. |
| D · anglais · 1 · 1 | Ligne 10, colonne 5. Un nouveau sujet apparaît après le point-virgule qui devait poursuivre la liste prédicat–objet de `?unit`. | Un second `WHERE` et un `AND` sont présents dans le bloc. Le texte cite « Research Department » comme libellé, sans relier cette unité et le rôle à une affectation. Il introduit les littéraux « John » et « Doe ». |
| D · anglais · 1 · 2 | Même erreur ligne 10, colonne 5. | Le bloc est identique à celui de la tentative 1. La présence du libellé du département dans un bloc mal formé ne valide pas la contrainte. |
| D · français · 1 · 1 | Ligne 15, colonne 1. Des accents graves subsistent après l’accolade finale dans le bloc extrait. | Le motif proposé ne contient aucun des deux ancrages. `?m` désigne une personne et est aussi employé comme prédicat. Le point final de `PREFIX` reste la première erreur native. |
| D · français · 1 · 2 | Analyse et exécution réussies, zéro liaison. | Le modèle a retiré les accents graves excédentaires. Aucun IRI ni libellé attendu, aucun `org:Membership`. Le prédicat variable `?m` est simultanément une personne. Les URI des personnes et celles des prédicats sont disjointes dans D. |
| D · français · 1 · 3 | Analyse et exécution réussies, zéro liaison. | Le bloc est identique à celui de la tentative 2. |

Les huit copies diagnostiques diffèrent uniquement par quatre caractères supprimés dans le prologue. Les espaces, les URI et le corps des requêtes sont conservés. Les copies qui s’exécutent sont acceptées par RDFLib dans l’environnement figé, dont la résolution de préfixes reconnaît `org:`. Les blocs ne déclarent pas eux-mêmes ce préfixe. Aucun préfixe supplémentaire n’a été écrit dans les copies. L’absence de solution signifie qu’aucun triplet de preuve n’a été instancié. [Diffs](requetes/corrigees/) · [Évaluations](preuves/)
