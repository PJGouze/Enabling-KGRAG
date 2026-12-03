# Préparation de la diffusion

Le périmètre proposé est le logiciel local et une démonstration synthétique complète. Les artefacts de recherche privés et les exports Nobel ont un cycle de publication distinct. L’état courant permet un tutoriel exécutable. La disponibilité publique demandée par le Resources Track reste à établir.

| Domaine | Vérifié | Décision avant diffusion |
|---|---|---|
| Installation | Wheel construit, import isolé, CLI et pip check réussis avec dépendances reconditionnées depuis les versions locales. | Tester une installation propre avec les distributions amont du lock. Documenter CPython 3.12.3, la plateforme, la source des wheels et les options. |
| Documentation | Les guides couvrent découverte, templates, Composer et évaluation. Le démarrage rapide historique s’arrête avant l’export 14-E et F13. | Relier la documentation du paquet au tutoriel synthétique et préciser les conditions d’abstention. |
| Interface | Le wheel contient les ressources Cytoscape, leur notice et le panneau d’export. Les tests de schéma/ressources hors GUI passent dans 14-F. | Rejouer les cinq contrôles avec le groupe explorer installé. Traiter l’interface comme optionnelle en attendant. |
| Logiciel | Aucun fichier de licence du projet ni champ de licence dans pyproject.toml. Une notice MIT couvre Cytoscape. | Faire choisir et approuver la licence par les titulaires. Inventorier les portions tierces et conserver les notices. |
| Données | Provenance, empreintes et mentions différenciées pour Nobel et documentation. Le corpus 14-E reste local. | Autoriser la liste exacte des fichiers, sources dérivées et extraits. Produire un paquet par liste positive. |
| Formats | JSON, JSONL, RDF N-Triples, schéma JSON v1.0.0 et métriques F13 versionnées. | Publier schémas, exemples et diagramme. Stabiliser un identifiant public du vocabulaire. |
| Archivage | Manifests locaux et empreintes des corpus, scripts et résultats. | Créer un dépôt versionné, tester l’accès public, enregistrer un identifiant pérenne et documenter la maintenance. |

La notice Nobel attribue une trace CC0 à une distribution d’instances. L’ontologie capturée n’a pas de licence déclarée dans son fichier, et la documentation a une attribution séparée. Le contrôle doit couvrir le texte, les labels, les faits ajoutés au contexte, les archives d’incidence réversibles, les sorties d’évaluation et la provenance ORG/Queryfy. Git contient déjà des dérivés de certaines ressources, donc la diffusion doit sélectionner les artefacts vérifiés. [Inventaire Nobel](../essai-08-macos-nobel/nobel/manifest.json) · [Notice Cytoscape](../src/enabling_kgrag/explorer/assets/CYTOSCAPE-LICENSE.txt)

L’appel ESWC 2027 prévoit un résumé le **10 décembre 2026** puis l’article le **17 décembre 2026**, à 23 h 59 AoE. L’article est en anglais et limité à 15 pages hors références. Après le résumé, l’appel demande des liens d’accès à la ressource avec type, licence, DOI et URL. L’archive doit être accessible pendant l’examen. [Appel Resources Track](https://2027.eswc-conferences.org/calls/papers-resource-track/)

## Tutoriel local vérifié

Depuis la racine, avec CPython 3.12.3, la venv historique et Poetry disponible.

```bash
.venv/bin/python essai-15-resource-consolidation/controles/offline_install.py
```

Le script écrit un Turtle synthétique dans un répertoire temporaire, construit un catalogue, découvre un template, instancie deux références, verbalise avec le backend contrôlé et lance la CLI dataset-build. Il valide l’export RDF d’évaluation et exécute la baseline à partir de la projection publique. Le tutoriel efface ses fichiers temporaires.
