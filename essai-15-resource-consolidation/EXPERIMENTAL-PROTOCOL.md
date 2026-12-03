# Protocole des expériences finales

Toutes les expériences de cette page sont préparées. Les résultats disponibles restent ceux des expériences 14 et des contrôles légers de l’essai 15.

## Comparer les générateurs

| Comparateur | Contraste et condition de comparabilité |
|---|---|
| Queryfy | Génération de questions, réponses et SPARQL depuis Turtle. Reprendre la révision archivée et son précontrôle GPU. Mesurer le coût d’ingestion et la couverture. [Archive de l’essai 01](../essai-01-queryfy/COMPTE-RENDU.md) |
| Q²Forge | Questions de compétence et requêtes SPARQL à partir d’un KG et de son schéma. Figer les choix d’ontologie, de modèle et d’exécution. [Dépôt des auteurs](https://github.com/Wimmics/q2forge) |
| KGQAGen et SynthKGQA | Comparaison sur la couverture des preuves et des structures. Utiliser uniquement une version et un mode compatibles avec le snapshot commun. Les mesures sur les corpus publiés restent une comparaison de ressources distincte. [KGQAGen](https://github.com/liangliang6v6/KGQAGen) · [SynthKGQA](https://github.com/graphcore-research/synth-kgqa) |

Pour un test apparié, fixer avant le lancement le snapshot, les ancres ou instances de départ accessibles, le nombre de candidats, les budgets de requêtes et de génération, et les ressources lexicales disponibles. Exporter toutes les tentatives et rejets. Après adaptation au format commun, rejouer les contrats depuis le snapshot et mesurer couverture des structures, nombres d’instances et de textes distincts, acceptation et abstention, réponses, coût et preuve lorsqu’une preuve est fournie. Déclarer explicitement l’interface de preuve absente pour certains outils. Distinguer validité de requête, fidélité de la question et exhaustivité du résultat. Les outils incapables de consommer le même extrait et la même politique de requêtes alimentent une étude qualitative séparée.

## KG de diversification

- **Wikidata**, extrait daté de deux thèmes publics avec chaînes relationnelles, classifications et objets typés. Comparer le drapeau de projection directe et le modèle RDF avec déclarations et qualificateurs dans deux jeux distincts. Limiter l’extrait par identifiants, prédicats et budget. L’indication CC0 concerne les données structurées. [Données RDF Wikidata](https://www.wikidata.org/wiki/Wikidata:RDF)
- **OpenCitations Index**, échantillon de citations daté assorti de la licence de la distribution. Ce domaine apporte un graphe bibliographique à prédicats plus réguliers et à chemins orientés, complémentaire des prix et des affiliations. Sélectionner des composantes et des degrés reproductibles. [Distributions OpenCitations](https://download.opencitations.net/)
- Pour chaque candidat, figer le dépôt, la date, la requête d’extraction, le périmètre, la politique de littéraux, le statut des blank nodes, l’empreinte et la licence. Vérifier la disponibilité de positifs, négatifs et relations réellement distinctes avant de fixer les quotas. Aucun extrait supplémentaire n’a été acquis.

## Comparer les systèmes KGQA

Figer les partitions avant les paraphrases, conserver les composantes de filiation et de texte, puis approuver séparément tout split appris. Comparer le parseur contrôlé et au moins un système indépendant de cette grammaire, par exemple un générateur SPARQL local et un système de récupération suivi d’un moteur de jointure sur schéma. Le premier peut traiter une formulation libre, le second peut réutiliser les rôles et prédicats du vocabulaire public. Les entrées sont toujours les artefacts d’évaluation autorisés. Les références et le validateur restent du côté scoreur.

Pour chaque instance, garder un texte contrôlé et une paraphrase humaine ou validée en aveugle, avec les mêmes obligations, rôles, graphe et politique d’alias. Prévoir des strates avec alias qualifié, alias opaque et libellé ordinaire. N’estimer un contraste par classe que lorsque les deux classes existent dans la strate. Rapporter Oracle EL et bout en bout avec mêmes budgets, score de liaison sémantique indépendant des noms, scores conditionnels et scores sur tous les cas, abstentions, latence, sous-populations et bootstrap par composantes. Les modèles pré-entraînés peuvent connaître des faits du KG. Inclure une condition sans accès au graphe et les sondes d’alias comme contrôles, puis examiner les preuves produites.

## Préparer le rejeu Ollama

Lire uniquement l’inventaire loopback et consigner type de modèle, révision, quantification et version du service. Reprendre le pilote 14-F avec les mêmes références, graphes et graines. Le budget, les prédicats visibles, le format SPARQL local, les erreurs, les tentatives et le chronométrage doivent être consignés par modèle. Exécuter d’abord le petit contrôle d’adaptateur puis un pilote borné avant la campagne. Figer le prompt sans accès au SPARQL de référence. La validation de langage libre de 14-D bis conserve son propre protocole et ses propres dénominateurs. [Pilote 14-F](../essai-14-formal-framework-alignment/14-F-kgqa-system-evaluation/EVALUATION-FRAMEWORK.md)

## Préparer l’annotation humaine

Reprendre la feuille aveugle 14-D bis et son index détenu par le coordinateur. Dédupliquer ou regrouper les formulations de la même instance au moment du tirage. Prévoir un pilote équilibré de 24 items répartis entre contrôlé, libre archivé et indéterminé lorsque ces catégories sont disponibles, et documenter les cellules rares. Deux annotateurs jugent indépendamment d’abord la naturalité et l’ambiguïté, puis la fidélité aux obligations anonymisées. Fournir l’ordre des réponses, les relations, les ancrages et les contraintes dans le second passage. Cacher le moteur, le verdict automatique et la répondabilité.

Coder séparément omission, ajout, changement de rôle, relation inversée, coréférence, présupposition et alias ambigu. Conserver les jugements initiaux, le temps par item, l’accord avec son dénominateur, le motif d’abstention et une adjudication indépendante. Élargir le lot après le pilote selon la variance et la couverture des strates. Aucune annotation humaine n’est imputée à un contrôle automatique. [Feuille de travail 14-D bis](../essai-14-formal-framework-alignment/14-D-bis-free-form-validation/HUMAN-ANNOTATION.csv)
