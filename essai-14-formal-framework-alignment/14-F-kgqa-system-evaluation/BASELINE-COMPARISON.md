# Comparaison des baselines

La baseline A résout les termes du texte contrôlé dans le graphe fourni et ses paramètres, récupère les prédicats correspondants dans un voisinage de profondeur trois puis joint les branches orientées. Le système vérifie ses propres contraintes de type et ses gardes, et conserve l’union des témoins des tuples produits. Le scorer réexécute ensuite le contrat natif de référence sur la preuve prédite filtrée par la source. Les deux calculs suivent des chemins indépendants.

| Configuration | Premier contexte | Second contexte | KG complet |
|---|---:|---:|---:|
| A avec Oracle EL | 88,0 % | 100 % | 100 % |
| A de bout en bout | 88,0 % | 100 % | 100 % |
| B, génération SPARQL par Ollama | Non mesurée | Non mesurée | Non mesurée |

Les taux sont des moyennes par instance. Dans le premier contexte, les 26 abstentions `unresolved_term` concernent huit formulations positives et dix-huit négatives. Elles touchent les quatre snapshots. Les 190 retours exacts et leurs preuves valides ne contiennent aucun triplet hors graphe. Les comparaisons appariées montrent un gain de 12,0 points du premier au second contexte, avec un intervalle bootstrap de 5,6 à 18,5 points sur les 108 instances. Le passage du second contexte au KG complet, et le remplacement d’Oracle EL par les paramètres prédits, donnent un écart observé de zéro sur ce lot. [Résultats appariés](resultats.json)

Les noms de rôle du linker sont une heuristique de vocabulaire ORG/Nobel. Elle fournit parfois un rôle générique alors que le terme exact a été trouvé. Le système accepte un appariement par identité RDF du terme, d’où des erreurs de rôle sans écart aval. Cet essai mesure la robustesse à la disponibilité des termes de la grammaire contrôlée. La calibration sur des formulations naturelles est un travail indépendant.

Le budget déterministe est de trois secondes par prédiction, avec une profondeur de trois et 100 000 étapes autorisées pour la jointure. Aucun timeout n’a été observé pour la baseline. Le rejeu complet a duré environ 24 s et atteint 360 Mio en pic RSS. L’ordre fixe Oracle puis bout en bout et la réutilisation de l’index peuvent affecter les coûts par bras. Le rapport enregistre séparément temps de prédiction et de notation. [Mesures](outputs/metrics.csv)

B transmet la question, les paramètres du bras et un résumé du vocabulaire du graphe au modèle local. Le SPARQL produit est analysé dans un fragment borné puis exécuté avec récupération des témoins de cette requête. Aucun modèle n’a été téléchargé. La sonde de l’inventaire d’Ollama a reçu un refus de connexion. [Sonde](outputs/ollama-probe.log) · [Contrôle de l’adaptateur](outputs/f13-tests.log)
