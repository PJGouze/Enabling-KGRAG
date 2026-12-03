# Comparaison des générateurs

La grille est indexée par les onze instances du pilote 14-D. Elle prévoit un appel direct par instance et un appel de paraphrase quand un texte contrôlé accepté existe. Tous les modèles utilisent la graine 14, une température nulle, 192 jetons prédits au maximum et un délai de 100 secondes. Les révisions proviennent de l'inventaire local et sont enregistrées avec les appels. La configuration choisit un validateur commun. [Population appariée et paramètres](resultats.json)

| Bras | Couverture observée | Acceptation automatique | Provenance |
|---|---|---|---|
| Anglais contrôlé après correction lexicale | 8/8 disponibles parmi les 11 | 16 formulations, 14 textes | Rejeu local |
| Gemma 3 1B, premier essai | 11/11 | 0/11 formulations | Archive 14-D, consigne à grammaire imposée |
| Gemma 3 1B, avec reprise | 11/11 | 0/21 formulations | Archive 14-D, consigne à grammaire imposée |
| Gemma 3 1B, direct et reformulation | Non mesurée | Non mesurée | Ollama local indisponible |
| Gemma 3 4B, direct et reformulation | Non mesurée | Non mesurée | Ollama local indisponible |
| Llama 3.2, direct et reformulation | Non mesurée | Non mesurée | Ollama local indisponible |

Les 11 identifiants de formulations du premier bras historique correspondent à 10 textes exacts. Avec reprise, 21 identifiants correspondent à 20 textes exacts. Le rejeu contrôlé couvre 8 cas avec 2 négatifs. Les trois cas Nobel-full demandent le snapshot original pour intégrer la comparaison appariée. [Audit des tentatives](outputs/failure-audit.json)

Le serveur n'écoute pas à l'adresse loopback testée, et la commande `ollama` est absente du PATH. Le pilote accepte une autre origine HTTP loopback via `--ollama`. Il vérifie l'inventaire et consigne les générations bloquées, tronquées, les délais et la télémétrie disponible. Aucun modèle n'a été téléchargé. [Pilote](controles/experiment.py)
