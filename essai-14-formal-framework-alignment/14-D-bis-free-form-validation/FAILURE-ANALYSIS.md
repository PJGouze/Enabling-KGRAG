# Diagnostic des échecs de 14-D

| Fixture | Positifs sans formulation | Négatifs sans formulation | Motif enregistré |
|---|---:|---:|---|
| Nobel-small | 6 | 26 | `ambiguous_entity` |
| Nobel-full | 4 | 11 | `ambiguous_entity` |
| ORG et ORG-negative | 0 | 0 | — |
| Total | 10 | 37 | 47 instances, 94 tentatives |

**Ambiguïté lexicale.** Les termes sont présents et portent des libellés lisibles. Dans les 47 cas, le moteur s'arrête sur la collision entre la ressource de catégorie et le terme de vocabulaire. Le diagnostic détaille les IRI par instance. Aucun blocage distinct par manque de terme ou limite de grammaire n'est observé sur ce lot. Les quatre plus grands graphes de 14-D, de 400, 488, 576 et 792 triplets, se trouvent tous dans la population Nobel-full bloquée au stade lexical. Dans Nobel-small, les deux instances à 60 triplets et celle à 96 triplets sont récupérées. [Audit par instance](outputs/failure-audit.json)

**Génération Gemma.** Sur les archives de l'essai révisé, des artefacts de consigne apparaissent dans 9/11 tentatives au premier essai et 18/22 dans le bras avec reprise. Le détecteur compte notamment les placeholders et les clés de structure recopiées. Il mesure un sous-ensemble des erreurs de génération. Les 11 et 22 reconstructions grammaticales s'abstiennent. Dans chaque bras, un contrôle référentiel détecte une divulgation de réponse et déclenche un rejet. La présence d'un artefact, l'abstention et la fuite peuvent coexister. [Traces agrégées](outputs/failure-audit.json)

**Alias et répondabilité.** Les qualifications `Nobel category resource` et `Nobel vocabulary term` sont déterminées par l'IRI et vérifiées contre l'index lexical du snapshot. L'alias opaque des prix reste dérivé de l'IRI et évite les titres qui incluent parfois un nom de lauréat. Il coûte en naturalité et demande un index public d'alias pour retrouver l'entité. Les nouvelles qualifications gardent un nom de catégorie interprétable et permettent un lien exact quand elles sont conservées. Sur le sous-ensemble rejoué, aucun positif ni négatif n'est bloqué par le filtre lexical. Les formes lexicales restent toutefois corrélées à la composition du lot. Les 26 négatifs Nobel-small utilisent une catégorie qualifiée et 16 positifs utilisent un alias opaque de prix. Ce déséquilibre doit être pris en compte dans toute évaluation de la répondabilité sur cette population. [Distributions](DISTRIBUTION-ATTRITION.md)
