# Essai 14-D bis — Verbalisation libre et validation sémantique

Sur ORG, ORG-negative et Nobel-small, le rejeu accepte automatiquement **156 formulations, dont 130 textes distincts, pour les 78 instances disponibles**. Sur ce même sous-ensemble, 14-D acceptait 92 formulations pour 46 instances. Les 32 instances récupérées comprennent 26 négatifs vérifiés et six positifs. Les 109 empreintes de références correspondent aux archives de 14-D. [Distributions](DISTRIBUTION-ATTRITION.md) · [Résultats](resultats.json)

Les 47 absences de verbalisation de 14-D surviennent au stade de la résolution lexicale. Une même surface désignait une ressource de catégorie Nobel et un terme de son vocabulaire. Le lexique de rejeu qualifie ces catégories par espace de noms et le parseur retrouve chaque IRI par son libellé complet. Le rejeu conserve deux formulations par instance et les règles de validation de 14-D. [Analyse des échecs](FAILURE-ANALYSIS.md)

La chaîne expérimentale de langage libre dispose d'une génération directe, d'une reformulation et de deux vérifications par modèle. La reconstruction reçoit la question seule. Les votes expérimentaux sont consignés à côté de la décision automatique existante. Les onze contrôles de 14-D et cinq cas réservés ont été rejoués avec les vérifications déterministes. Quatre nouveaux tests d'intégration locale passent avec des sorties construites pour tester le protocole. [Protocole](VALIDATION-PROTOCOL.md)

## Portée de la mesure

- Les 31 instances de Nobel-full restent dans le dénominateur historique. Le fichier du snapshot est absent, dont dépendent 15 récupérations potentielles et trois des onze cas appariés.
- Le serveur Ollama sur le port 11434 a refusé la connexion. La comparaison des trois modèles et l'évaluation empirique des deux validateurs assistés restent bloquées. Les seules observations Gemma proviennent de 14-D. [Comparaison](MODEL-COMPARISON.md)
- **160 contrôles historiques sur 170 passent**, dont 147 sur le code courant et 13 sur l'archive `5563e16`. Sept contrôles Streamlit et un contrôle de capture Nobel sont sautés. Deux contrôles rencontrent l'absence de `nobel.nt`. Le rejeu intégral 12-D, compté séparément, manque aussi de l'ontologie locale `nobel.rdf`. Le verrou et le build Poetry passent avec le binaire local compatible. [Détail](outputs/regression-summary.json) · [Commandes](outputs/replay-commands.json)
- La feuille d'annotation contient 210 lignes aux champs de jugement vides. Les étiquettes automatiques, la source et les identifiants formels restent dans la clé du coordinateur. [Feuille](HUMAN-ANNOTATION.csv) · [Clé](outputs/annotation-key.json)

La population contrôlée effectivement rejouée est disponible pour l'étape suivante. Une population acceptée sur les 109 instances exige encore le snapshot Nobel-full et la vérification des 31 références sur ce snapshot. [Rejeu contrôlé](outputs/controlled-replay.json) · [Manifest](manifest.json)
