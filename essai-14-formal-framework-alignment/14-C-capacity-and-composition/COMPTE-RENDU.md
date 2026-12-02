# Essai 14-C · Capacités et composition multidimensionnelle

Le Composer peut désormais profiler les orientations sélectionnées et allouer des références exhaustives 0.3.0 selon plusieurs quotas simultanés. Il expose les capacités formelles, négatives, portables et vérifiées, ainsi que les histogrammes de tailles de Ga et de cardinalités de réponses. La taille zéro est réservée aux négatifs vérifiés. Une découverte complète peut établir la capacité formelle alors que l’histogramme reste une borne parce que seules certaines références ont été vérifiées. [Profils](CAPACITY-PROFILING.md)

## Résultats

- **14 orientations et 72 références vérifiées** sur ORG, ORG-negative, Nobel-small et Nobel-full. Les populations ORG couvrent les périmètres déclarés. Les profils Nobel comportent des références partielles au sens de couverture de la population, avec des graphes réponses complets pour chaque instance admise. [Tableau](TABLEAU.md)
- **Guidage des négatifs.** Sur cinq graines et huit exécutions par graine et stratégie, Nobel-small passe de 28 à 40 négatifs vérifiés sur 40. Nobel-full passe de 2 à 40. Sur Nobel-full, les 40 succès guidés correspondent à 11 instances distinctes. Les substitutions de catégorie et le recouvrement entre graines montrent un biais de sélection. Les 16 substitutions de 14-B portaient sur l’unique entrée prix de N04. Le nouveau contrôle porte sur les entrées année et catégorie du contrat typé. [Comparaison](NEGATIVE-GENERATION-COMPARISON.md)
- **Allocation.** Les cibles structure, taille de Ga et combinaison structure–taille–répondabilité, avec marge d’arité, ont été satisfaites pour les cinq graines. Sur le pool figé de références positives communes, l’ancien et le nouveau mode satisfont la cible faisable. En cas de déficit, le mode historique remplit sa réserve. Le nouveau mode enregistre une proposition et laisse la sélection vide avant approbation. Les comparaisons de découverte utilisent des budgets identiques par contrat et sont archivées séparément. Les capacités formelles concordent. Les ensembles émis peuvent différer car les deux modes échantillonnent dans des ordres et unités différents. [Spécification](COMPOSITION-SPECIFICATION.md)

Les mesures documentent séparément indexation du guide, exécution des candidats, profilage, allocation et pic RSS du processus. Les cibles sont construites à partir des cas pilotes pour éprouver l’allocation et ne constituent pas des réglages proposés aux utilisateurs. Les gains constatés ne sont extrapolés ni à d’autres templates ni à d’autres graphes. [Résultats et mesures](resultats.json)

## Vérification et usage

**153 tests de non-régression et 8 nouveaux tests passent** sous macOS, dont 13 contrôles historiques rejoués dans l’archive `5563e16`. La comparaison exhaustive des petits cas valide la recherche d’allocation. L’API, la CLI et le panneau Streamlit partagent les mêmes fonctions de profilage et d’allocation. Le rejeu des études est identique à l’octet près avec les graines de hachage 0 et 191, hors mesures. Le verrou, le build et les empreintes des essais précédents ont passé les contrôles. [Manifest](manifest.json)

Le HEAD reste `d1c4ccd`. Les sources non commitées héritées de 14-A et 14-B sont inventoriées avec leurs empreintes initiales. Le Composer historique conserve son comportement. Le nouveau mode se trouve dans le panneau **Verified multidimensional composition** et les commandes `profile-capacity` et `compose-verified`. Les réalisations linguistiques restent à mesurer après sélection des instances formelles.

## Rejeu

Depuis la racine du dépôt, exécuter `.venv/bin/python <dossier-14-C>/controles/run_new.py`.
Le pilote `controles/replay.py` accepte une extraction temporaire de `git archive HEAD`
complétée par les fixtures RDF locales et le chemin PyYAML verrouillé déjà extrait.
Les commandes, configurations, populations, allocations et approbations sont
archivées. Les études volumineuses se lisent avec `gzip -dc`.
