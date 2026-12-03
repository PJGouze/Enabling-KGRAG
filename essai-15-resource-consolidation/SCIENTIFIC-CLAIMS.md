# Affirmations scientifiques et portée des preuves

| Affirmation soutenue | Preuve | Portée |
|---|---|---|
| Le pipeline RDF produit des quintuplets liés à des références vérifiées. | 14-E étendu, 108 instances et 432 quintuplets. Installation et rejeu complet sur un Turtle synthétique. | Fragment RDF/BGP déclaré, snapshot gelé. |
| Exactitude, validité des triplets, suffisance, exhaustivité et rappel joint distinguent des cas différents. | Contrôles 14-F, notamment omission de branche, rupture de jointure et témoin alternatif. | Mesures observables. Une preuve suffisante ne démontre pas son utilisation interne. |
| Le second contexte améliore la couverture de cette baseline sur la population gelée. | 190/216 puis 216/216 formulations exactes par mode, 13 instances améliorées. | Variantes appariées, système spécialisé en surface contrôlée. L’effet de la taille seule reste indéterminé. |
| Un contrôle des noms de rôle peut pénaliser des liaisons sémantiquement correctes. | Mesure technique 76/108 dans 14-F. 108/108 instances alignées avec les rôles structurels ici. | L’alignement est effectué après prédiction sur ce corpus contrôlé. |
| Les alias sont associés à la répondabilité sur cette population. | 37 négatifs sur 46 instances à catégorie qualifiée et 32 positifs sur 32 à alias opaque. | Fréquences de ce lot. Corrélation descriptive. |

## Séparation des étapes

Le générateur contrôlé reçoit le cadre sémantique et le lexique autorisé, qui exposent les obligations du contrat à verbaliser. Le filtrage de référence peut intervenir lors de la validation de la formulation produite. Le système KGQA reçoit la question, les paramètres du bras étudié et le graphe fourni. Le scoreur seul reçoit les réponses, Ga et le template formel. Le test synthétique contrôle les champs du payload de génération, l’immuabilité de la référence et la projection d’évaluation. L’audit authentifie aussi les deux exports 14-E utilisés par 14-F. Cette séparation fonctionnelle suppose des adaptateurs Python de confiance.

La baseline lexicale et le contrôle linguistique de la génération partagent le parseur contrôlé. Toutes les formulations acceptées utilisent l’une des deux têtes attendues, 108 chacune. Une modification de l’enveloppe phrastique en conservant toutes les clauses RDF produit **216 abstentions syntaxiques sur 216** dans le contrôle du parseur. Cette sensibilité de surface est une mesure de couverture grammaticale. Elle ne permet pas d’évaluer la fidélité des reformulations humaines.

## Rôles, dénominateurs et incertitude

Le diagnostic établit une bijection de variables entre le contrat de référence et le contrat reconstruit avant de comparer les valeurs. Elle préserve la direction des relations, les gardes, les positions de réponse et les catégories paramètre/existentiel. La recherche d’alignement ignore les noms techniques et les valeurs des paramètres. Les 216 formulations admettent un alignement unique et correct. Le protocole distingue séparément les symétries résiduelles.

| Mesure Oracle EL | Premier contexte | Second contexte | KG complet |
|---|---:|---:|---:|
| Exactitude sur les exécutions ayant répondu | 190/190 | 216/216 | 216/216 |
| Exactitude sur la population complète | 190/216 | 216/216 | 216/216 |
| Suffisance sur les positifs ayant répondu | 126/126 | 134/134 | 134/134 |
| Suffisance établie sur tous les positifs | 126/134 | 134/134 | 134/134 |

Le bootstrap à 5 000 tirages conserve ensemble les liens de filiation. Avec 69 composantes, l’intervalle percentile à 95 % est de 2,9 à 17,9 points. En reliant aussi les questions normalisées identiques, 53 composantes subsistent et l’intervalle est de 2,7 à 18,5 points. La plus grande composante compte 26 instances. Ces intervalles décrivent la sensibilité du gain à un rééchantillonnage interne de la population.

Une revendication de supériorité, de généricité interdomaines, de généralisation après apprentissage ou de qualité linguistique humaine attend les comparaisons prévues. [Audit chiffré](controles/scientific-audit.json) · [Résultats 14-F](../essai-14-formal-framework-alignment/14-F-kgqa-system-evaluation/resultats.json)
