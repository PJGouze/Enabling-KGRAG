# 12‑C bis‑C · Composer à capacité observée

## Diagnostic de bis‑B

Nobel contient 4 260 entrées de motifs, dont 28 directes et 39 triangles. Le générateur d’orientations 12‑B ordonne les motifs par identifiants structurel puis sémantique. Les premières entrées de ces familles sont aux rangs 98 et 268. Le ranked-main a épuisé ses 4 096 affectations au 77e motif. Le plafond de 192 motifs n’a pas été atteint. Le plafond de 320 templates a ensuite réduit les 616 finalistes, qui ne contenaient déjà aucune des deux familles. Anchored et exhaustive_bounded en configuration main ont ausculté les mêmes 77 motifs, avec le même budget global. Les trois politiques tight n’en ont atteint que 19.

Bis‑B a stratifié 192 parcours parmi les 320 templates archivés. Aucun template direct ou triangle ne se trouvait dans cette entrée. Les budgets d’instanciation et l’admission de bis‑B n’ont donc pas été testés pour ces deux familles. Leurs zéros décrivent la population figée disponible. [Diagnostic](controles/diagnostic.json)

## Exploration et expérience

Le Composer traite un catalogue d’orientations immuable. Le mode uniforme mélange ses templates avec la graine. Le mode guidé privilégie le déficit relatif à la demande, divisé par 1 plus le nombre de parcours de la famille. Les égalités favorisent les familles moins parcourues, puis suivent le même ordre mélangé. Les observations proviennent uniquement des instances distinctes, non vides, portables et vérifiées, avec réponses, recherche, export et rejeu exacts. Les règles RDF et les contraintes des templates restent celles des sources.

Le test Nobel fige un catalogue de 192 orientations avant les tirages. Il emploie un échantillon de huit motifs par famille et des budgets d’orientation indépendants par famille. Ce périmètre représente une procédure bornée. Les deux bras partagent douze parcours par cellule, avec mêmes plafonds de tuples, états, liaisons et octets. Les plafonds de recherche internes ne bornent pas la durée de chaque rejeu RDFLib. La référence bis‑B conserve ses 1 088 instances admissibles et ses sorties B2 de 1 000 instances, obtenues sous un autre budget.

M14 utilise les mêmes clés pour tous les bras, formées par l’union des templates du catalogue figé et des templates présents dans la population historique, fixée avant les nouveaux parcours. Les résultats distinguent la couverture de la population sur cet univers, la couverture de la sélection sur cet univers et la couverture de la sélection sur son propre univers admissible. M16 compare la sélection au même catalogue de motifs par famille. M17 conserve les parcours et statuts individuels. M18 décrit les témoins exportés. M20 suit la rétention, l’admission et la sélection avec leurs unités propres. [Univers](configurations/univers.json) · [Rapports](evaluations/)

## Résultats

Le nouveau périmètre a permis de produire des instances des six familles dans l’ensemble des parcours. Les deux politiques retrouvent des candidats directs et triangles. Sur les trois cibles, le guidage diminue la TV moyenne, avec une production et une diversité effective moyennes inférieures. Pour A, la TV passe de 0,627 à 0,545, la production de 49,6 à 38,6 instances et D₁ de 6,28 à 4,96. Pour B et C, le guidage donne les mêmes sélections dans cet essai. Leurs métriques d’adéquation diffèrent selon les cibles.

Les quotas de 1 000 dépassent le plafond de sortie de 96 pour les bras expérimentaux. La réalisation absolue est donc faible. Les déficits affichés dans la population connue quantifient ce qu’elle peut fournir à ce stade. Un déficit d’une strate devient confirmé pour le périmètre figé seulement si toutes ses orientations et toutes leurs admissions sont décidables. Autrement, la capacité restante est indéterminée, même avec zéro observé. Les coûts et pics RSS sont mesurés localement. Le pic RSS est cumulatif pour le processus et inclut le chargement et les caches. [Tableau](TABLEAU.md) · [Résultats](resultats.json)

## Rejeu

```sh
d=essai-12-C-bis-benchmark-evaluation/C-capacity-aware-composer
PYTHONHASHSEED=0 poetry run python "$d/controles/rejouer.py"
poetry run python "$d/controles/population_historique.py"
poetry run python "$d/controles/verifier.py" -v
PYTHONHASHSEED=0 poetry run python "$d/controles/verifier.py" --rdf
poetry run python "$d/controles/capturer.py"
poetry run python "$d/controles/synthese.py"
```

Les 119 tests historiques et les sept tests bis‑A sont conservés. Les contrôles bis‑C vérifient la parité sur ORG, la sérialisation de configuration, les statuts de capacité et les budgets nuls. Les réponses et graphes témoins de 275 instances nouvelles distinctes ont été recomputés indépendamment avec l’évaluateur BGP de RDFLib. Les captures proviennent des composants Streamlit montés sur un périmètre ORG local. [Traces](traces/) · [Captures](captures/) · [Manifeste](manifest.json)
