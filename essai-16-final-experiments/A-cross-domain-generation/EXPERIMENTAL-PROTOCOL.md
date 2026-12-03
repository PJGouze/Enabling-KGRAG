# Protocole commun

Le pilote charge un N-Triples local, extrait les motifs et calcule les identités structurelles, sémantiques et topologiques. Il génère les templates multivariables avec la politique exhaustive bornée et un typage explicite dérivé d’un témoin vérifié. Au plus 240 templates entrent au catalogue et 24 sont profilés en alternant familles et nombres de paramètres. La configuration globale est identique pour les trois snapshots. Les contraintes d’extraction et les saturations sont conservées dans les résultats.

Le profil découvre des affectations sous budget. Par template, il instancie au plus dix positifs et teste des perturbations depuis trois parents au plus. Les plafonds de perturbation sont huit candidats par parent et 24 par template. L’oracle indépendant vérifie l’exhaustivité de Ga et les tuples corrélés avant l’entrée dans le pool. Une capacité exacte porte sur le périmètre explicitement profilé, notamment la cohorte de parents pour les négatifs. Les capacités sous budget sont des bornes d’observation ou des états inconnus. Une référence exhaustive reste possible dans une population de références incomplète.

## Configurations préspecifiées

Chaque bras vise 12 références. Le solveur prend uniquement des références vérifiées, avec une graine commune de 16.

| Bras | Distribution demandée |
|---|---|
| Structure | Quatre motifs directs, quatre chaînes et quatre étoiles |
| Taille de Ga | Deux à zéro, six entre un et quatre, quatre à partir de cinq |
| Multidimensionnel | Contraintes de structure et de taille simultanées, plus dix positifs et deux négatifs |

Si une cible est hors capacité, l’état de faisabilité et les déficits sont enregistrés. Le pilote n’approuve aucun ajustement automatique. Les cibles formelles réalisées ne sont pas réallouées après attrition linguistique. Le pipeline demande deux formulations contrôlées par instance puis crée deux contextes imbriqués pour chaque variante acceptée, avec des cibles 24 et 64 triplets qui peuvent être dépassées par Ga ou limitées par la source. Il exporte ensuite JSON, JSONL et RDF, avec validation par aller-retour et projection d’évaluation séparée. Un témoin d’intégration de six références vérifiées au maximum, sans quotas, est consigné séparément et exclu des résultats comparatifs.

Le moteur générique n’a reçu aucune nouvelle règle de domaine. Le lexique utilisé est celui du pipeline courant sans activation du mode optionnel de qualification Nobel de 14-D bis. Le comportement historique d’alias opaque Nobel demeure présent et est mesuré dans les traces. Il justifie de circonscrire la comparaison linguistique au logiciel et au lexique existants.

## Rejeu local

Depuis la racine du dépôt, après disponibilité des captures approuvées.

```bash
exp=essai-16-final-experiments/A-cross-domain-generation
PYTHONPATH=src .venv/bin/python "$exp/controles/acquire.py" wikidata "$exp/captures/wikidata" --rebuild
PYTHONPATH=src .venv/bin/python "$exp/controles/acquire.py" opencitations "$exp/captures/opencitations" --rebuild
PYTHONHASHSEED=0 PYTHONPATH=src .venv/bin/python "$exp/controles/run.py" nobel essai-08-macos-nobel/nobel/extraits/nobel-small.nt
PYTHONHASHSEED=0 PYTHONPATH=src .venv/bin/python "$exp/controles/run.py" wikidata "$exp/captures/wikidata/source.nt"
PYTHONHASHSEED=0 PYTHONPATH=src .venv/bin/python "$exp/controles/run.py" opencitations "$exp/captures/opencitations/source.nt"
PYTHONPATH=src .venv/bin/python "$exp/controles/manifest.py"
```

Les coûts sont des temps muraux par étape et des pics RSS cumulés du processus. Le changement de pic est fourni à titre descriptif. Le profil de capacité, l’instanciation et la construction de Ga partagent une même étape d’API. Les compteurs de recherche, construction, sérialisation et vérification de Ga sont disponibles pour les références vérifiées. Les horloges excluent le transfert réseau et ne permettent pas d’attribuer un écart causal au domaine. Aucun temps humain n’a été mesuré. Les résultats distinguent approbation d’acquisition, éditions par item et validation humaine.

Le test de reproductibilité relance les trois sources locales sous deux graines de hachage Python (0 et 191). Les résultats substantiels et les quatre manifests d’export par source sont identiques. La télémétrie de profilage reste dans les rapports de capacité et n’entre pas dans l’empreinte des références scientifiques remises à la verbalisation et à l’export. [Contrôle de reproductibilité](outputs/reproducibility.log)
