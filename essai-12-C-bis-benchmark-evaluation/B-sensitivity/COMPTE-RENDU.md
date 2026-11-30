# 12‑C bis‑B · Sensibilité aux politiques de sélection

## Protocole

Le facteur principal est P06. Nobel-small sert au développement, Nobel complet à l’expérience principale, ORG et ORG négatif aux contrôles. Les deux instantanés Nobel appartiennent au même domaine. Les cinq graines appariées sont 12, 42, 73, 101 et 202.

La population de chaque graphe est constituée à partir du catalogue ranked de 12‑B et de ses contraintes effectives. Les templates sont tirés par rotation entre strates famille × nombre de paramètres, après mélange avec la graine 811. Les budgets sont enregistrés avant sélection. L’admission exige un résultat non vide, portable, vérifié par rejeu SPARQL et exact pour les réponses, la recherche et l’export des preuves. La déduplication utilise l’empreinte du graphe et l’identifiant d’instance. Les capacités de génération restent bornées. Les effectifs de la population figée sont exactement connus pour cette population. [Protocole](configurations/protocole.json) · [Population](population-manifest.json)

La cible A prend la fréquence des familles dans le catalogue de motifs 09‑D. B attribue le même poids à chaque famille du catalogue. C reprend la pondération familiale expérimentale de l’essai 11, avec poids 4 pour cycle, tree et triangle et 1 ailleurs. Les poids individuels de motifs restent hors du contraste familial. Les familles du catalogue sans candidats restent dans les cibles. Les quotas sont arrondis selon Hamilton.

B0 prélève un préfixe d’une permutation uniforme des candidats distincts. B1 parcourt la même permutation et remplit les quotas jusqu’à la capacité disponible. B2 établit les quotas réalisables par famille avant de prendre les candidats. Les deux stratégies remplissent les places restantes selon le même ordre apparié. Leur équivalence découle de cette règle commune sur une population figée. Les rapports conservent quotas d’origine, allocations B2 et distributions produites ou admissibles.

Chaque cellule compare la même taille de sortie. L’échelle protocole demande 1 000 instances et sature si la population est plus petite. L’échelle commune conserve une réserve en demandant au plus la moitié de la population disponible. Une taille globale réalisable peut coexister avec des quotas familiaux irréalisables. Les déficits confirmés valent pour la population figée. Leur extrapolation au graphe complet reste indéterminée.

## Validation préalable

Les 119 tests historiques et les 7 tests bis‑A passent. Les 28 rapports historiques respectent le schéma et le rejeu bis‑A reproduit les octets sans réécrire les artefacts. Sur les unions Nobel, les décisions de portabilité restent ouvertes pour 3 instances de Nobel-small et 9 de Nobel complet en raison de réponses incomplètes. Les nombres connus admissibles sont respectivement 68 et 47. Le moteur laisse les totaux inconnus tant que certaines décisions restent ouvertes.

Pour M18, les unions bis‑A comptent respectivement 111, 154, 348 et 399 témoins valides pour ORG, ORG négatif, Nobel-small et Nobel complet. Les témoins invalides parmi ceux examinés sont au nombre de zéro. Les témoins indécidables sont respectivement 24, 122, 0 et 4. Le contrôle de rupture de jointure sur fixture vérifie que le moteur distingue un échec de validité d’une annotation inexploitable. [Contrôles](controles/prealable.json)

## Contrastes complémentaires

Le pilote Nobel-small oppose un choix uniforme de 12 templates à une allocation familiale équilibrée de 12 templates avant instanciation. Les budgets par template et la stratégie de paramétrage sont communs. Il s’agit d’un plafond commun en nombre de templates et en états par moteur de recherche, avec temps mesuré séparément. Le rejeu SPARQL externe peut coûter un temps différent selon les formes. À graine 12, les bras uniforme et planifié ont fourni respectivement 18 et 13 instances admissibles. Ce contrôle de développement ne suffit pas à établir un avantage computationnel.

Le contraste P05 conserve exactement les 12 templates du bras planifié, leurs contraintes, le graphe et les budgets. L’échantillonnage des tuples observés fournit 13 instances et la sélection déterministe 12. Le contraste P04 séparé utilise les paires relationnelles et typées de 12-C sous exactement les mêmes paramètres. Les sept paires ont les mêmes cardinalités de réponses et de liaisons dans les deux variantes. Ces références ciblées décrivent l’effet sur la taille syntaxique et sur les réponses de ces cas. P03 reste ouvert faute de cohortes d’orientations appariées. [Résultats du pilote](controles/pilotes.json) · [Contraste P04](controles/P04-contraintes.json)

## Rejeu local

```sh
d=essai-12-C-bis-benchmark-evaluation/B-sensitivity
poetry run python "$d/controles/prealable.py"
PYTHONHASHSEED=0 poetry run python "$d/controles/population.py"
PYTHONHASHSEED=0 poetry run python "$d/controles/reproduire_population.py"
PYTHONHASHSEED=0 poetry run python "$d/controles/pilote.py"
poetry run python "$d/controles/contraintes.py"
PYTHONHASHSEED=0 poetry run python "$d/controles/comparer.py"
poetry run python "$d/controles/verifier.py"
poetry run python "$d/controles/synthese.py"
Rscript "$d/controles/figures.R" "$d/figures"
poetry run python "$d/controles/synthese.py"
```

Le script historique des tests est `essai-11-dataset-composer/controles/historique.sh` avec `AUDIT_YAML_PATH` pointant vers la roue PyYAML verrouillée. Les tests bis‑A s’exécutent avec `poetry run python essai-12-C-bis-benchmark-evaluation/A-metrics/controles/verifier.py -v`. Les coûts par exécution figurent dans les traces. Le processus de comparaison conserve jusqu’à 4 096 requêtes analysées dans un cache partagé entre répétitions. Le chronométrage sépare la sélection et l’évaluation. La génération de la population est mesurée séparément. Le pic RSS est le maximum cumulé du processus à l’instant de mesure. Ces coûts locaux reflètent aussi les caches, l’ordre d’exécution et la charge de la machine. Les dates lexicalement invalides dans Nobel occasionnent des diagnostics RDFLib. Les termes des instantanés sont préservés.

## Résultats

Les populations admissibles figées contiennent nobel 1088, nobel-small 621, org 47, org-negatif 64.
Nobel complet est évalué à 1 000 et 544 instances. Les familles direct et triangle du catalogue n’ont aucun candidat admissible dans cette population.

| Cible Nobel | N | TV B0 → B1/B2 | Réalisation B0 → B1/B2 | Couverture B0 → B1/B2 | D₁ B0 → B1/B2 |
|---|---:|---:|---:|---:|---:|
| A | 544 | 0.153 → 0.067 | 0.846 → 0.932 | 0.932 → 0.955 | 68.987 → 68.851 |
| B | 544 | 0.542 → 0.413 | 0.459 → 0.588 | 0.932 → 0.945 | 68.987 → 66.618 |
| C | 544 | 0.590 → 0.457 | 0.410 → 0.544 | 0.932 → 0.930 | 68.987 → 65.870 |
| A | 1000 | 0.146 → 0.122 | 0.854 → 0.878 | 0.980 → 0.988 | 71.303 → 71.452 |
| B | 1000 | 0.540 → 0.529 | 0.460 → 0.472 | 0.980 → 0.988 | 71.303 → 71.546 |
| C | 1000 | 0.586 → 0.555 | 0.415 → 0.445 | 0.980 → 0.985 | 71.303 → 71.365 |

À 1 000 instances, les déficits de capacité confirmés par somme des strates sont A 122, B 528, C 555.

B1 et B2 ont sélectionné les mêmes identifiants dans les 120 comparaisons appariées. Le gain d’adéquation se lit avec la couverture des templates et leur diversité effective. M16 mesure séparément l’écart au catalogue de motifs et à la population admissible figée. Le catalogue et la population d’instances décrivent des distributions de référence différentes.

[Tableau complet](TABLEAU.md) · [Figure Nobel](figures/nobel-compromis.pdf) · [Différences appariées](resultats.json)
