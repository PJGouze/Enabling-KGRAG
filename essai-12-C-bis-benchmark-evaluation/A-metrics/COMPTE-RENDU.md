# 12-C bis-A · Évaluation des benchmarks KGQA

Le moteur expose une API Python et la commande `enabling-kgrag evaluate`. Les 28 cartes du registre reprennent le référentiel Work du 30 novembre 2026. Les rapports couvrent six portefeuilles par graphe et leur union dédupliquée. Nobel-small et Nobel complet sont deux instantanés d’un même domaine.

L’inventaire réutilise les empreintes du manifeste 12-C. L’union compte 262 identifiants dans leurs graphes respectifs sur 276 lignes archivées. Le moteur conserve les divergences de complétude par identifiant quand elles existent. Les exportations de preuves restent distinctes des compteurs issus de la recherche. [Inventaire](controles/inventaire-12c.json) · [Rapports](resultats.json)

M14 utilise les contrats 12-A figés et rejoués en 12-C, avec l’oracle positif d’ORG réutilisé sur ORG négatif. Le dénominateur inclut les variantes relationnelles et typées et les contrôles supplémentaires du fichier de référence. C’est une couverture ciblée de contrats déclarés. M15 et M16 sont vérifiées sur des données synthétiques. Les portefeuilles historiques ne portent pas de quotas ni de référence de distribution alignés sur l’unité d’instance produite. M20 mesure la rétention des tuples bruts observés par parcours au sein des portefeuilles. L’union évite d’additionner ces parcours chevauchants. [Tableau](TABLEAU.md) · [Faisabilité](feasibility-matrix.md)

Le rejeu indépendant avec RDFLib confirme les ensembles de réponses et les témoins archivés pour 27 références et variantes sur les quatre graphes. Sur huit contrôles ORG à réponse non vide, le test de sous-requêtes M13 trouve un sous-motif de même dénotation sous la règle locale de suppression. Le test conserve la variable réponse et les entrées fixes et ne porte que sur la redondance relative à l’instantané. [Contrôles](controles/references.json)

Les cas sans contrat SPARQL exploitable peuvent fournir des compteurs archivés et rester indécidables pour la vérification M18. Les classes locales enracinées portent l’identifiant EKA-M03, distinct de M03. RDFLib signale des dates RDF lexicalement invalides présentes dans les données Nobel. Le rejeu conserve les termes d’origine. [Documentation technique](../../docs/benchmark-evaluation.md)

## Rejeu local

```sh
d=essai-12-C-bis-benchmark-evaluation/A-metrics
poetry run python "$d/controles/inventorier.py"
poetry run python "$d/controles/registre.py"
poetry run python "$d/controles/verifier.py" -v
/usr/bin/time -p poetry run python "$d/controles/references.py"
/usr/bin/time -p poetry run python "$d/controles/rejouer.py"
poetry run python "$d/controles/synthetiser.py"
```

Les contrôles utilisent Python 3.12.3 et RDFLib 7.6.0. La validation du schéma utilise jsonschema 4.26.0. Le rejeu de 24 portefeuilles dure environ quatre secondes sur macOS ARM64, chargement RDF compris. Le rejeu des références dure environ deux secondes. Le manifeste consigne les SHA-256 des entrées et de la spécification. La suite de non-régression reprend le script historique du Composer avec le PyYAML verrouillé. [Traces](traces/) · [Manifeste](manifest.json)
