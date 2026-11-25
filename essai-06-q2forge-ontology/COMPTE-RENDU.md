# Essai 06 — Influence du contexte ontologique et lexical sur Q²Forge

## Protocole

Cet essai croise deux facteurs sur les mêmes instances et le même backend. A utilise les 71 triplets originaux. B ajoute l’accès aux ontologies sur un endpoint distinct. C ajoute seulement `rdfs:label "chief research officer"` au rôle dans une copie de 72 triplets. D combine cet enrichissement lexical et l’endpoint d’ontologies. Chaque variante est testée avec la question française et sa formulation anglaise. Les versions et les empreintes sont consignées dans le [manifeste](manifest.json).

## Sources ontologiques

| Vocabulaire | Publication | Triplets | Classes nommées | Propriétés nommées | Classes avec libellé / description | Propriétés avec libellé / description |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| ORG | Version RDF 0.8 | 748 | 9 | 35 | 9 / 9 | 35 / 35 |
| FOAF | Spécification 0.99 du 14 janvier 2014. Aucun identifiant de version formel dans le fichier RDF. | 631 | 15 | 68 | 14 / 13 | 62 / 62 |
| vCard | Version RDF « Final » | 882 | 62 | 84 | 62 / 32 | 84 / 84 |

L’inventaire associe chaque déclaration à son URI exacte et recense les métadonnées de version, les labels et les descriptions. Les six classes instanciées et toutes les propriétés employées dans les espaces de noms ORG, FOAF et vCard ont une déclaration dans les fichiers récupérés le 25 novembre 2026. Aucun `owl:imports` n’est déclaré dans ces trois fichiers. Les références vers d’autres vocabulaires restent des liens RDF. Le chargement n’exécute ni imports transitifs ni raisonnement. [Inventaire](ontologies/inventaire.json) · [Source ORG](https://www.w3.org/ns/org.ttl) · [Source FOAF](https://xmlns.com/foaf/spec/index.rdf) · [Source vCard](https://www.w3.org/2006/vcard/ns.rdf)

## Mesures et archives

Le protocole utilise Gen²KGBot au commit de l’essai 05, le NER `en_core_sci_lg`, `llama3.2:1b` et `nomic-embed-text` via Ollama sur la boucle locale. La température est fixée à 0 et `top_p` à 0,95. Le chemin Ollama amont n’expose pas de graine de génération dans cette configuration. `PYTHONHASHSEED=0` stabilise les ensembles Python dans les sous-processus. Les caches et index sont distincts entre variantes. Les répétitions d’une même variante partagent son cache, ce qui peut affecter la durée des exécutions.

Le lanceur enregistre les mises à jour LangGraph, les réponses brutes, les erreurs et les scores FAISS renvoyés par la méthode amont. Les scores sont des distances du moteur, avec des valeurs plus basses pour les voisins les plus proches. L’instrumentation enregistre chaque résultat tel que renvoyé. Le NER, le routeur, les requêtes de prétraitement et les modèles restent ceux de l’amont.

L’amont interroge l’endpoint d’ontologies pour les descriptions de classes et de propriétés et l’endpoint d’instances pour leurs types présents et les contextes de classe. Le contrôle HTTP avec la requête de référence est émis par le lanceur pour l’évaluation et conservé côté contrôle. Le modèle reçoit la question et le contexte produit par le scénario. Les SPARQL de référence, les cibles attendues et `Answers` restent dans le vérificateur. [Journal HTTP](traces/endpoints.jsonl) · [Configurations](configurations/)

Les requêtes extraites des sorties et la requête finale de chaque répétition sont archivées telles quelles. La reconstruction réutilise le code de l’essai 05 sur le graphe de la variante. Les triplets de preuve sont marqués comme instances d’origine ou annotation ajoutée. Les ontologies sont servies à part et ne participent pas à l’exécution de la requête de réponse. Un opérateur hors fragment rend la preuve non évaluable et conserve le résultat SPARQL éventuel.

## Premiers stades de divergence

**Ontologies.** L’écart apparaît dès les descriptions de classes. A et C trouvent six types instanciés, zéro description et zéro document FAISS. B et D obtiennent 86 descriptions de classes et 434 tuples de description de propriété sur l’endpoint de schéma. L’intersection avec les types présents sur l’endpoint d’instances laisse six descriptions indexées. Cette séparation fonctionne avec le backend amont et un endpoint de schéma de 2 261 triplets.

**Annotation.** A et C suivent le même parcours jusqu’à la sélection vide. B et D produisent les mêmes descriptions indexées, vérifiées octet pour octet. L’écart apparaît dans le contexte d’utilisation de `org:Role`. B expose seulement le type. D expose aussi `rdfs:label [ a xsd:string ]`. Le contexte représente le type de la valeur et ne transmet pas le libellé de l’instance comme fait RDF. [Contexte B](traces/B/contexte-role.ttl) · [Contexte D](traces/D/contexte-role.ttl)

**Langue.** Le premier écart observé après la validation est au NER. Pour le français, les deux mentions incluent « Qui occupe le rôle » et « département ». Pour l’anglais, les mentions sont « chief research officer » et « Research Department ». Ces différences affectent les textes soumis à la recherche de similarité. Les distances et les listes effectivement sélectionnées sont dans les traces. Un lancement par cellule caractérise les points d’arrêt observés. Il laisse ouverte la comparaison de la qualité des réponses par langue.

Le premier lanceur cherchait les index dans son répertoire de travail alors que le backend résolvait les chemins relatifs depuis son propre dépôt. Le compteur du lanceur a donc arrêté les répétitions après une exécution par cellule. Les index réellement employés par le backend ont été relus pour corriger le comptage. Le script de rejeu utilise désormais des chemins absolus propres à son exécution. Le rejeu documenté reproduit le budget mesuré d’une exécution par cellule. Le paramètre `--repetitions 3` permet d’augmenter ce budget.

## Verdict sur les requêtes

Les quatre exécutions avec ontologies atteignent la génération. Elles donnent huit propositions SPARQL archivées. Le parseur RDFLib rejette ces huit propositions au point qui termine une déclaration `PREFIX`. Gen²KGBot a épuisé ses trois tentatives pour D en français. Les deux exécutions B et D en anglais ont atteint le délai de l’essai, tout comme B en français. Les traces distinguent la requête proposée, l’erreur retournée au modèle et la fin du processus. [Tableau](TABLEAU.md) · [Résultats structurés et traces](resultats.json) · [Usage des endpoints](traces/usage-endpoints.json)

Les propositions générées n’ont fourni ni requête finale ni liaisons. L’exactitude de la cible, les contraintes de rôle et de département, la jointure, le type et l’équivalence des preuves restent non évaluables pour ces propositions. Les quatre rejeux de la requête de contrôle ont chacun renvoyé une liaison Charles et une preuve équivalente à la référence. Les quatre tests de non-régression passent, y compris le cas d’une requête exécutable et exacte qui utilise un opérateur hors du fragment de reconstruction. [Évaluations](preuves/) · [Tests](traces/tests.log)

Sur ce graphe, ces deux questions et ces modèles, l’endpoint d’ontologies suffit à atteindre la génération avec le backend amont. Le label seul laisse la sélection vide. Dans D, le label ajouté au graphe d’instances change le contexte de `org:Role`. L’erreur de syntaxe persiste dans les deux langues.

## Rejeu

Depuis la racine du dépôt, après avoir préparé le backend et Ollama selon le [rejeu de l’essai 05](../essai-05-q2forge/COMPTE-RENDU.md). Le lanceur démarre trois endpoints locaux pendant l’expérience et crée un espace de travail propre pour ses caches et index.

```sh
backend=/tmp/enabling-kgrag-gen2kgbot
python_essai=essai-05-q2forge/.venv-backend/bin/python
"$python_essai" essai-06-q2forge-ontology/inventorier.py
"$python_essai" essai-06-q2forge-ontology/experimenter.py "$backend" --repetitions 1
PYTHONPATH="$backend" "$python_essai" essai-06-q2forge-ontology/consolider.py
"$python_essai" essai-06-q2forge-ontology/tableau.py
"$python_essai" -m unittest discover -s essai-06-q2forge-ontology -v
```
