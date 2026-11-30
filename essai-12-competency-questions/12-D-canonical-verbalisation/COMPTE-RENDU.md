# 12‑D · Verbalisation canonique anglaise

La baseline déterministe reçoit le contrat formel, la variable projetée et les paramètres. La projection à la frontière de l’API écarte les valeurs des réponses et les preuves. Les identifiants d’instance sont conservés. Les cas hors grammaire conservent une description formelle séparée quand le contrat est récupérable. Les annotations lexicales proviennent des graphes et de leurs ontologies locales. Le module générique conserve la provenance des labels et n’ajoute aucune connaissance au contrat.

L’audit RevOnt a guidé les contrôles sur l’orientation, les branches, la coréférence et les homonymes. Les trois orientations ORG donnent des formulations différentes. Le test partagé/séparé distingue une affectation sous deux conditions et deux variables d’affectation sans contrainte d’inégalité. Les références N01–N04 sont verbalisées sur Nobel-small et Nobel complet. N04 maintient ses deux liens au même lauréat et le prix nommé. Les variations d’année et de catégorie restent distinguées dans les frames. La variante année–catégorie s’abstient quand « Chemistry » désigne deux URI distinctes dans le graphe et dans l’ontologie. Les alias « John » restent détectables. Les deux références de patronyme utilisent leurs noms complets observés. [Audit RevOnt](../../essai-09-pattern-extraction/revont/COMPTE-RENDU.md) · [Références](controles/references.json)

## Pilote

La graine 12 fixe 60 instances sur une population admissible dédupliquée de 2 248 identifiants dans leurs instantanés. La stratification utilise famille, graphe, orientation et provenance archivistique. Elle réserve un cas par famille disponible avant le tirage par rotation. Les six familles sont représentées. Nobel-small et Nobel complet appartiennent au même domaine. Le pilote compte 20 orientations globales, 40 paramétrées et 27 instances à réponses multiples. Les cardinalités servent uniquement à l’analyse.

Le moteur produit **41 questions sur 60**. Onze contrats nécessitent de répéter une variable non nommée en dehors de la grammaire. Sept instances ont une lexicalisation insuffisante et une présente une ambiguïté. Il produit **22 questions sur 27 contrôles**. L’audit indépendant du SELECT archivé retrouve **462/462 obligations** du pilote et **197/197 obligations** des références dans leurs frames. Parmi elles, 292 et 161 obligations, respectivement, appartiennent aux sorties produites avec une trace de réalisation. Aucune collision de question normalisée entre instances distinctes n’a été détectée au sein d’un même instantané. Sur le pilote, la variation totale entre les distributions par famille avant et après génération est de 0,145. L’attrition est la plus forte pour les cycles. [Résultats](resultats.json) · [Audit des frames](controles/audit-frames.json) · [Tableau](TABLEAU.md)

## Revue humaine

Le CSV prépare une ligne par question produite et par évaluateur, avec 41 questions et deux évaluateurs. Les cadres et les clauses RDF sont référencés par graphe et identifiant. Chaque évaluateur note d’abord la naturalité de 1 à 5 sur la question seule. Pour la fidélité, il confronte ensuite la question au frame et indique matched, mostly_matched, mismatched ou unsure. Qualifier séparément la projection, les paramètres, les types et la jointure. Les deux premières évaluations restent indépendantes et leurs désaccords sont conservés avant arbitrage. Le protocole rapproche ce contrôle de M12. Les profils de rétention s’apparentent à M20 et les collisions textuelles préparent les contrôles M19 quand un split sera défini. Les cellules de jugement sont vides. La couverture des obligations mesure la représentation du contrat et sa réalisation instrumentée. [Tableau d’annotation](annotation-humaine.csv) · [Métriques](../../docs/benchmark-evaluation/METRICS.md)

## Rejeu local

```sh
d=essai-12-competency-questions/12-D-canonical-verbalisation
PYTHONHASHSEED=0 poetry run python "$d/controles/rejouer.py"
poetry run python "$d/controles/verifier.py" -v
poetry run python "$d/controles/synthetiser.py"
```

Les 119 tests historiques, 7 tests bis‑A, 3 tests bis‑C et 7 contrôles 12‑D passent. La parité API, CLI et Composer de bis‑C a été rejouée avant l’implémentation. Les contrôles 12‑D vérifient la parité API/CLI, les ambiguïtés, l’audit indépendant du frame et l’exclusion des réponses et preuves. Les 87 frames, les questions, les traces lexicales et leurs entrées sont archivés avec empreintes. [Documentation technique](../../docs/canonical-verbalisation.md) · [Manifeste](manifest.json)
