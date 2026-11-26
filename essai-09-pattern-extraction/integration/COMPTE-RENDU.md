# Essai 09-E/F — Intégration du Pattern Extractor

**26 novembre 2026. Le package `enabling-kgrag` est installé localement et fonctionne sur ORG, Nobel et les douze contrôles synthétiques.** Il combine les Characteristic Sets avec la composition bornée, préserve les provenances et les racines possibles, et utilise le moteur 05 pour les preuves dans son fragment.

## Audit et décisions d’intégration

| Source | Composants repris | Adaptation |
|---|---|---|
| Essai 05 | Analyse BGP/VALUES, élargissement de projection, reconstruction et vérification d’appartenance | Copie du moteur dans `evidence/reconstruction.py`, avec seul changement du docstring de module. Le script historique reste à sa place. |
| Essai 09-A | Sorties SHACL et provenance sheXer | Adaptateur d’annotations locales. Le package ne charge pas sheXer. Aucune garde n’est corrigée ni promue en contrainte. |
| Essai 09-B | Index RDF, profils de termes, regroupement par signatures et énumération bornée | Interfaces sur un objet graphe générique, sans lecture de manifeste ni variable globale de normalisation à l’import. |
| Essai 09-C | Composition sur incidences réelles, canonicalisation, comptage BGP borné et témoins | Budgets centralisés, séparation entre chronométrage et limite d’opérations, modèle commun et export versionné. GraMi reste externe. |

Les fonctions de validation et de reconstruction sont séparées de la découverte. Les chemins de dépôt et les références ne figurent que dans le script expérimental `rejouer.py`. Dans le package, l’ingestion accepte un chemin arbitraire ou un `Graph` RDFLib. L’ontologie locale, si fournie, reste distincte et aucune inférence n’est appliquée. Les formes lexicales encore présentes et les avertissements de RDFLib sont conservés. La normalisation RDFLib est désactivée pendant la lecture de fichiers, puis rétablie. Le [contrat de données](../../docs/catalogue.md) décrit la portée des empreintes, des racines, des identifiants et des nœuds anonymes.

Le projet n’a pas de licence choisie. La provenance du code repris est interne au projet et les droits d’auteur et d’attribution restent à valider avant publication. Les dépendances principales installées annoncent BSD-3-Clause pour RDFLib 7.6.0 et MIT pour pyparsing 3.3.3. sheXer et GraMi restent des outils expérimentaux séparés, sous les conditions déjà vérifiées en 09-A et 09-C. Les sources RDF et les artefacts qui les citent doivent faire l’objet d’une revue de droits distincte. Aucun nouveau graphe externe n’a été acquis.

## Résultats intégrés

Les empreintes des quatre graphes concordent avec 09-C. Les motifs de 09-B, une fois canonicalisés sans centre distingué, sont **tous présents** avec leur provenance Characteristic Sets. L’union déduplique les motifs relationnels en conservant la provenance de composition et les racines possibles. Les 16 catalogues ont été validés contre le schéma Draft 2020-12. Chaque témoin des catalogues sur les quatre graphes et les douze contrôles a été vérifié par les triplets et les liaisons du modèle commun.

| Graphe | Union 09-B/09-C | Moteur intégré | Intersection | Provenance des deux méthodes |
|---|---:|---:|---:|---:|
| ORG | 185 | 185 | 185 | 29 |
| ORG négatif | 234 | 234 | 234 | 29 |
| Nobel-small | 4 231 | 4 201 | 4 201 | 507 |
| Nobel complet | 4 370 | 4 260 | 4 260 | 448 |

Les écarts Nobel concernent la composition. Le profil intégré par défaut s’arrête à 180 000 tentatives déterministes. Le rejeu 09-C s’arrêtait au délai mural ou aux autres bornes. Les 30 et 110 motifs manquants sont consignés comme différences du périmètre énuméré. Ils ne sont pas interprétés comme absents du graphe. Les familles et toutes les références ciblées sont conservées, dont le noyau et l’extension relationnelle à cinq arcs de N04. La reconstruction des huit triplets de N04 utilise toujours le paramétrage de référence et ses trois types explicites.

Les rejeux ORG, N01–N04 et année–catégorie concordent avec les références. Les deux contrôles négatifs renvoient zéro liaison. Les douze contrôles synthétiques concordent pour les liaisons BGP et le MNI injectif, y compris le cas d’alias. Le recalcul à la demande a été exécuté sur une étoile ORG et sur le motif N04 paramétré, avec comparaison indépendante SPARQL et reconstruction historique. L’adaptateur sheXer a chargé les six formes ORG de 09-A sans modifier les entrées découvertes.

## Contrat de validation et logiciel

Les catalogues distinguent `witness_status` et `support_status`. Les racines issues des signatures disposent d’un nombre exact de centres. Un témoin de composition établit l’existence du motif. Le support global initial du BGP reste inconnu, sans conversion en zéro. La commande `validate` et la fonction `recompute_support` acceptent un budget propre à la requête et renvoient les totaux exacts quand le parcours s’achève, sinon une borne inférieure ou un statut inconnu avec champs non calculés à `null`. La vérification SPARQL et le moteur de reconstruction utilisent un précontrôle du volume de liaisons. Celui-ci ne constitue pas un délai dur de l’évaluation RDFLib.

Les identifiants topologique, structurel, sémantique et enraciné sont distincts. La canonicalisation tient compte des automorphismes. L’identité de template reste réservée. Les annotations, labels d’affichage et futures coordonnées graphiques sont exclus des identifiants. La représentation permet d’afficher séparément motif abstrait et preuve RDF. Les [exemples DOT et PNG](visualisations/) montrent l’étoile ORG, un témoin ORG et N04 sur Nobel-small.

`pyproject.toml` déclare le package et la CLI. Le verrou a passé `poetry check --lock` sans changement. La roue et l’archive source ont été construites localement et n’incluent pas les données expérimentales. La CLI a été testée avec un chemin arbitraire. Les **54 tests historiques et les 18 nouveaux** ont réussi. Le test de reproductibilité compare des exports sur deux processus et deux valeurs de `PYTHONHASHSEED`. Le validateur JSON Schema a été installé dans un dossier temporaire dédié aux tests, sans ajout au package ou au verrou.

### Rejeu

La [documentation technique en anglais](../../docs/resources-track.md) décrit l’installation, l’API, la CLI et l’audit de publication. Les profils de configuration sont archivés dans [configurations](configurations/).

Pour rejouer la comparaison des catalogues, depuis la racine après installation locale du package.

```sh
b=essai-09-pattern-extraction/integration
poetry run python "$b/rejouer.py"
poetry run python -m unittest discover -s tests -v
```

Les commandes d’extraction, de construction et de rejeu historique figurent dans les [traces](traces/commandes.md). Le test de schéma requiert le validateur optionnel décrit dans ces traces. Les données, le verrou et les scripts historiques ont été préservés. La génération linguistique, le resampling et l’interface graphique restent pour les essais suivants. Aucun commit, push, choix définitif de licence ou publication n’a été effectué.
