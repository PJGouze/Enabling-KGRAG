# Essai 12-A · Modèle et validation des templates

**27 novembre 2026.** Le package expose un contrat de question indépendant du texte. Une attribution explicite des rôles à un motif du catalogue produit un template sérialisable et canonique, une projection de réponse et une projection de preuve. Les fixtures manuelles ORG et Nobel concordent avec les références. L’essai s’arrête au modèle formel et à sa validation.

## Point de départ et audit

Le point de départ est `98b9295733007b686ecc95b062e7c84081a7c737`, référencé par `checkpoint-2026-11-26`. Les graphes, catalogues et plans historiques conservent leurs empreintes. Les artefacts 09-D servent de contrôles de discrimination.

| Composant audité | Réutilisation en 12-A |
| --- | --- |
| `patterns/model.py` | `Pattern`, `Guard`, termes RDF et encodeur/décodeur commun. Les identifiants structurel et sémantique restent accessibles |
| `patterns/canonicalization.py` | Recherche d’isomorphisme réutilisée avec une couleur de rôle par variable et un départage lexical activé par le template. Le parcours historique garde ses paramètres par défaut |
| `semantic_profiles.py` | Types observés, labels, cardinalités et profils sheXer restent des annotations. Chaque type choisi dans les fixtures vient d’une référence et a une provenance |
| `catalogue/schema.json` et `Catalogue.pattern` | Motifs réels relus par identifiant et alignés dans l’espace de noms des requêtes de référence. Les témoins des catalogues gardent leurs propres termes et identifiants |
| `validation.py` | Comparaison interne des gardes, recherche bornée et vérification de témoins. Le constructeur de SELECT accepte une projection et un sérialiseur optionnels |
| `evidence/reconstruction.py` | Reconstruction historique réutilisée sans changement. SELECT local simple, BGP et jointure de BGP/VALUES, avec ORDER BY optionnel sur variables |
| `sampling/__init__.py` et `sampling/schema.json` | Le schéma 0.1 exige `templates: []` et le validateur recalcule cette valeur. Les 16 plans passent. L’ajout simulé d’une référence à chacun est explicitement refusé par le schéma et le validateur |

## Résultats et différences de périmètre

- ORG Membership produit trois identifiants distincts pour personne, rôle et département. La même affectation fournit les quatre triplets historiques, dont le type explicitement sélectionné. Sur le graphe négatif, la conjonction commune donne zéro liaison. Le BGP à deux variables d’affectation a un identifiant distinct. Le contrôle externe RDFLib avec `FILTER (?m != ?m2)` trouve une liaison. Le fragment du moteur historique rejette ce filtre. Les deux variables peuvent en principe être liées au même nœud dans le BGP seul.
- Les références Nobel N01 à N04 et année–catégorie–lauréat ont été rejouées sur le graphe intégral et l’extrait. Les projections SPARQL concordent avec RDFLib et les preuves concordent avec les requêtes historiques et les témoins figés. N03 donne un entier distinct et trois preuves. N04 donne trois lauréats et trois preuves de huit triplets. Les trois types N04 sont sélectionnés d’après la référence. Les URI distinctes de Chemistry dans les structures NobelPrize et LaureateAward sont vérifiées sur les deux graphes.
- Les omissions 09-D de rôle, de catégorie et d’année changent les identifiants des contrats. Les deux ressources étiquetées « John » utilisent un même template, deux IRIs de paramètre et deux réponses littérales distinctes. La valeur d’un paramètre ne contribue pas à l’identité du template.
- Les cas synthétiques couvrent le renommage, la permutation, les automorphismes, les boucles, les relations parallèles et le partage de variables, la conservation des constantes, datatypes et langues, les contrats invalides et l’absence de solution. Les identités et obligations sont stables sous trois valeurs de `PYTHONHASHSEED`. Le cas lexical de deux écritures du même entier a motivé un départage en canonicalisation pour rendre le résultat indépendant de l’ordre interne des ensembles.
- Les gardes RDF sont évaluables en interne. Les nœuds anonymes peuvent être des valeurs de réponse ou de paramètre locales au graphe. Le compilateur refuse un nœud anonyme dans `VALUES` et rejette une sérialisation qui échoue au contrôle de relecture RDFLib. Les résultats de preuve restent attachés à l’empreinte du graphe. La faisabilité linguistique reste non évaluée.

Le rejeu cumulé confirme 91 tests historiques et 10 nouveaux tests. Soixante-deux artefacts de rejeu sont identiques octet pour octet sous deux graines de hachage. La roue construite contient le module et son schéma JSON. Les 20 exécutions ORG et Nobel sont enregistrées dans le tableau.

L’insertion de références dans le Composer exigera une évolution versionnée. Le passage des quotas de motifs aux quotas de templates devra définir l’unité à compter et la distribution entre orientations. Ce pilote n’estime aucune capacité de génération.

[Documentation anglaise](../../docs/question-templates.md) · [Note ESWC](NOTE-ESWC.md) · [Tableau](TABLEAU.md) · [Résultats bruts](resultats.json) · [Rejeu](traces/commandes.md)
