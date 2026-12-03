# Contrôles sémantiques disponibles

L’inventaire renvoie aux **16 cas archivés** du validateur contrôlé. Les 11 cas de 14-D comptent deux formulations valides et neuf altérées. Les cinq cas réservés de 14-D bis ajoutent une projection alternative valide, trois altérations et une paraphrase valide pour laquelle la grammaire s’abstient. Les décisions historiques sont trois acceptations, douze rejets et une abstention. Aucun cas n’a été rejoué ici. [Cas et décisions archivés](../../../essai-14-formal-framework-alignment/14-D-bis-free-form-validation/outputs/validator-cases.json)

| Phénomène | Contrôles historiques | Ce qu’ils couvrent |
|---|---|---|
| Omission | `branch_omission`, `incomplete_projection` | Suppression d’une branche ou d’une colonne de réponse. |
| Ajout | `extra_constraint_same_answers` | Ajout d’une classe qui laisse les mêmes réponses sur le snapshot, tout en changeant le contrat. |
| Inversion | `reversed_relation` | Permutation des extrémités d’une relation. |
| Rupture de jointure | `broken_join` | Renommage d’une seule occurrence d’un référent partagé. |
| Modification de rôle | `swapped_columns`, `wrong_parameter` | Permutation de la projection et remplacement d’un ancrage. La permutation est un contrôle des positions de réponse. Le remplacement vérifie l’identité d’un paramètre. |
| Ambiguïté | `ambiguous_entity` | Un label correspond à plusieurs entités, ce que signale la reconstruction indépendante. |

Les cas `intact`, `reordered` et `alternate_projection` servent de contrôles positifs. Les autres contrôles couvrent le mauvais type, la divulgation de réponse et les indices injustifiés de répondabilité. Les tests de 16-A bis documentent aussi l’ambiguïté lexicale de titres identiques et leur qualification par identifiant ou alias opaque. Ils relèvent du résolveur lexical. [Tests lexicaux](../../A-bis-generic-lexicalisation/controles/test_lexical_resources.py)

## Contrôles manquants pour 16-C

- **Changement de rôle à terme constant.** Tester séparément l’échange d’un rôle d’entrée avec un rôle de réponse ou existentiel, et la permutation de deux paramètres avec projections inchangées.
- **Jointure et ambiguïté en langue libre.** Couvrir pronoms, rattachements et portées, avec une lecture fidèle et une lecture altérée. Inclure la fusion de deux référents initialement distincts, même si leurs valeurs peuvent coïncider.
- **Contraintes RDF.** Isoler l’omission ou l’altération d’une garde, du type ou de la langue d’un littéral, et les effets sur des réponses corrélées à deux ou trois colonnes. Le mauvais type de classe est déjà couvert.
- **Contrôles fidèles appariés.** Étendre la couverture de paraphrases valides hors grammaire, assorties de variantes minimales erronées, et distinguer l’invalidité d’une abstention du parseur.
- **Covariables historiques.** Réserver des contrôles pour les négatifs, l’alias opaque et les lexiques incomplets, avec répartition par arité et structure. Les six instances pilotes sélectionnées sont positives. Les négatifs du corpus multivariable accepté de 14-D bis sont indisponibles pour cette sélection.

Cette liste fixe des dimensions à couvrir. Les questions, variantes et annotations correspondantes restent à construire dans l’essai suivant.
