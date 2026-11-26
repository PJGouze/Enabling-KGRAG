# Essai 08-C — Généralisation inter-KG des preuves

**26 novembre 2026 · Les références obtenues permettent de commencer l’essai 09-A.** Le moteur historique de l’essai 05 a produit les mêmes preuves exactes sur le graphe complet et l’extrait Nobel pour les quatre structures testées. Les hypothèses H1 à H7 sont étayées sur ces cas et dans les conditions décrites ci-dessous.

## Entrées et méthode

Les captures ont été lues localement avec Poetry 2.5.2, Python 3.12.3 ARM64 et RDFLib 7.6.0. Les deux nombres de triplets et SHA-256 attendus ont été vérifiés, ainsi que les empreintes des six requêtes et des résultats 08-B. Les copies de requêtes utilisées dans l’essai sont identiques octet pour octet aux originaux archivés. Le moteur `essai-05-q2forge/reconstruction.py` a été importé directement. Aucun téléchargement ni aucune inférence n’a eu lieu.

Les références proviennent des motifs RDF transcrits dans le script à partir de chaque requête, instanciés avec les liaisons de 08-B et contrôlés indépendamment par appartenance dans le KG. Les références du cas année–catégorie ajoutent la catégorie effectivement utilisée sur les attributions. Le moteur reçoit ensuite les requêtes et élargit la projection aux variables nécessaires, ce qui permet de comparer la preuve par liaison avec la référence indépendante. La comparaison des résultats SPARQL utilise un multiensemble de liaisons. La [configuration](references/configuration.json) fixe les variables cibles. L’étoile a pour réponses les attributions. Les cas centrés sur les personnes ont pour réponses les lauréats.

## Hypothèses et résultats

| Hypothèse | Résultat |
|---|---|
| H1 · Portabilité | Même moteur, preuves exactes sur ORG et sur les cas Nobel testés. |
| H2 · Structures | Les preuves directe, en chaîne, en étoile et conjonctive contiennent respectivement 1, 2, 3 et 8 triplets. Chacune a trois liaisons sur chaque graphe. Les preuves complètes et extraites coïncident, liaisons comprises. |
| H3 · Termes typés | La reconstruction de l’étoile, de la conjonction et du contrôle paramétré préserve `2014^^xsd:integer`. Le contrôle paramétré préserve aussi l’URI de catégorie. |
| H4 · Réponses multiples | La projection des lauréats sur la requête auxiliaire donne exactement les trois entités de `SELECT DISTINCT`. Les trois preuves restent disponibles. |
| H5 · Alternatives | Trois lauréats ont chacun une preuve directe et une preuve via attribution. Les six preuves correspondent aux six liaisons de la requête avec `UNION`. |
| H6 · Jointures invalides | Un jeu de faits réels peut perdre une jointure. Une jointure construite par substitution peut rétablir le motif en introduisant un faux triplet. |
| H7 · Mesures de preuve | Les métriques distinguent l’égalité, les contraintes manquantes et la couverture complète avec faits supplémentaires. Le cas Qwen reproduit 4 communs et 8 supplémentaires. |

Les deux preuves alternatives appuient, pour le prix fixé, la lecture manuelle de la question canonique « Who received the 2014 Nobel Prize in Chemistry? ». Le triplet direct exprime l’attribution du prix à la personne, tandis que le chemin la documente par son attribution individuelle reliée à ce prix. L’égalité des trois réponses observées est vérifiée séparément. Elle n’établit pas l’équivalence générale des deux requêtes sur d’autres prix ou d’autres graphes. Le moteur rejette le `UNION` de la requête contenant aussi `BIND` et rejette le `SELECT DISTINCT` dans sa forme originale. Les branches ont été évaluées séparément et comparées à chaque référence, sans fusionner leurs triplets.

## Contraintes instanciées et contrôles négatifs

La proposition originale avec `VALUES (2014 n:Chemistry)` est archivée et renvoie zéro liaison sur les deux graphes. Le prix de chimie 2014 porte `http://data.nobelprize.org/terms/Chemistry`. Les attributions de ce prix portent `http://data.nobelprize.org/resource/category/Chemistry`. La première construction des références paramétrées a échoué sur cette divergence et a conduit à vérifier les deux objets dans les N-Triples. La variante fondée sur l’URI d’attribution produit trois preuves de quatre triplets, sans fixer d’URI de prix. La lecture des noms dans les triplets FOAF confirme Eric Betzig, Stefan W. Hell et William E. Moerner.

Le contre-exemple réel part de Marie Curie, lauréate en physique en 1903 et en chimie en 1911. Pour le motif « Curie, chimie, 1903 », déplacer la catégorie vers le sujet de l’attribution de 1911 laisse quatre triplets présents dans Nobel mais brise la jointure sur une attribution unique. Forcer cette catégorie sur l’attribution de 1903 rétablit formellement la jointure au prix d’un triplet absent. La requête de vérification renvoie zéro liaison. Les essais négatifs ont été effectués sur le graphe complet. Sur une référence valide de 2014, retirer un à un le type, l’année, la catégorie ou le lien vers le lauréat produit quatre preuves partielles. Chacune a un rappel de 0,75 et perd la satisfaction du motif à quatre contraintes.

## Mesures et représentation

Les métriques travaillent sur des ensembles de triplets. Les URI et littéraux sont comparés par identité RDF. Pour les anonymes, l’intersection maximise les triplets communs sous un renommage injectif cohérent et l’appartenance anonyme se vérifie sous un même témoin dans le KG. Le coût du calcul du meilleur renommage limite cette méthode aux petites preuves visées ici. La satisfaction du motif vérifie des variables partagées, avec les paramètres déjà liés. Elle est évaluée séparément de l’appartenance. Sur ORG, le rejeu Qwen donne une précision de 1/3, un rappel de 1 et un F1 de 0,5. La référence est couverte, sans égalité stricte et sans conclusion sur la minimalité ou l’équivalence générale.

Le chargement a pris environ 0,52 s pour le graphe complet et 0,04 s pour l’extrait. Les mesures par requête incluent les temps SPARQL natifs, les temps du moteur historique et le pic RSS cumulé du processus, avec un maximum d’environ 108 Mio pendant le traitement des cas Nobel. La reconstruction historique exécute à nouveau la requête native et sa projection élargie. Ces mesures ponctuelles ne permettent pas de classer les performances des deux graphes. Les avertissements RDFLib sur les dates partielles de 08-B sont conservés dans les traces.

Les [trois quintuplets pilotes](dataset-pilote/quintuplets.json) associent une question canonique rédigée pour chaque cas à des URI de paramètres `E_q`, des URI de réponses `E_a`, des preuves `G_a` regroupées par réponse et une référence hachée à `nobel-small` pour `G_q`. L’année entière figure en métadonnée littérale séparée. Les deux voies restent distinctes dans `G_a`. Aucune génération de dataset n’a été lancée.

## Rejeu

Depuis la racine du dépôt, avec le venv 08-A actif dans Poetry.

```sh
base=essai-08-macos-nobel/reconstruction-nobel
poetry run python "$base/reconstruire.py"
poetry run python -m unittest discover -s "$base" -v
poetry run python -m unittest discover -s essai-08-macos-nobel/nobel -v
```

Les tests historiques 05 à 07 ont été rejoués avec `essai-08-macos-nobel/rejeu/lancer.sh`, un dossier de sortie temporaire et `AUDIT_YAML_PATH` pointant vers la roue PyYAML déjà préparée. Le résultat Qwen de ce rejeu est archivé localement pour permettre de recalculer ses métriques hors ligne. Les 17 tests antérieurs et les 10 nouveaux ont réussi. Les fichiers des essais précédents sont préservés et aucune modification du moteur, du verrou ou du dépôt distant n’a été faite. Le [tableau](TABLEAU.md), les [résultats structurés](resultats.json) et le [manifeste](manifest.json) donnent les détails du rejeu.
