# Rapport de sauvegarde Git du 26 novembre 2026

| Élément | Valeur |
| --- | --- |
| Branche | `main` |
| Commit précédent | `5563e16359e20a2da90bb6da8871eacf70cad1ba` |
| Nouveau commit | `98b9295733007b686ecc95b062e7c84081a7c737` |
| Tag annoté | `checkpoint-2026-11-26` |
| Fichiers ajoutés | 2 189 |
| Fichiers modifiés | 4 |
| Fichiers supprimés | 0 |
| Push | Aucun. Le remote est inchangé. |

## Message du commit

```text
feat: integrate RDF pattern discovery, visual exploration and controlled sampling

- Generalize RDF evidence reconstruction across ORG and Nobel
- Evaluate sheXer, characteristic sets and GraMi
- Implement bounded multi-center pattern composition
- Integrate the modular Enabling-KGRAG Python package
- Add canonical pattern identifiers and versioned JSON catalogues
- Implement progressive validation and support recomputation
- Add the Streamlit and Cytoscape.js Semantic Pattern Explorer
- Implement the Dataset Composer and deterministic quota allocation
- Add reproducible generation plans and bounded RDF sampling
- Preserve experimental artifacts and extend documentation
- Validate 91 cumulative tests across the research pipeline
```

## Périmètre et exclusions

Le commit contient le moteur RDF et sa CLI, les schémas JSON, l’interface et son bundle Cytoscape.js avec notice MIT, le Dataset Composer, les tests, la documentation et les artefacts scientifiques des essais 08 à 11. Les grands catalogues et résultats textuels, les matrices complètes sheXer, les sorties GraMi et les captures jugées utiles sont conservés.

Quatre fichiers Nobel restent disponibles localement. `sources/instances-select.json` et `sources/nobel.nt` conservent leur exclusion historique. `sources/graphe-7.json` et `ontologies/nobel.rdf` sont exclus car la licence de redistribution de ces ressources précises reste à établir. Le [manifeste 08-B](../../essai-08-macos-nobel/nobel/manifest.json) et le [protocole d’acquisition](../../essai-08-macos-nobel/nobel/COMPTE-RENDU.md) documentent provenance, empreintes et reconstruction. Les caches, environnements et binaires tiers locaux restent exclus.

L’analyse des fichiers indexés, y compris des contenus gzip, a recherché les signatures courantes de clés et d’identifiants d’authentification. Elle n’a signalé aucun candidat. Elle a relevé 61 fichiers avec des chemins de type répertoire utilisateur, conservés en tant qu’archives internes. La licence du projet, les droits institutionnels, les métadonnées des traces et la provenance des données doivent être revus avant diffusion.

## Vérifications

- Les 91 tests passent, y compris les suites historiques hors package. Les cinq sorties 08-A sont identiques aux références.
- Les 2 127 entrées SHA-256 contrôlées dans les manifestes d’artefacts concordent. Les quatre fichiers KG et leurs quatre catalogues principaux correspondent aux références. Les 16 catalogues et les 16 plans ont été validés. Les effectifs, les 109 topologies de Nobel et les quotas Nobel A/B/C correspondent aux références. Le compteur de questions générées vaut zéro.
- Des empreintes de code de 09-E/F et de 10 ont évolué dans le code consolidé. En 09-E/F, elles concernent `pyproject.toml`, `cli.py`, `configuration.py`, `patterns/extraction.py` et `validation.py`. En 10, elles concernent `docs/explorer.md`, `cli.py` et `explorer/app.py`. Les manifestes historiques restent intacts. Les empreintes d’implémentation consignées en essai 11 concordent.
- Poetry 2.5.2 a validé le verrou et construit l’archive source et la roue v0.1.0. La roue inclut les composants Python, les deux schémas JSON et les assets Cytoscape.js 3.33.1. Avec Python 3.12.3 et uniquement RDFLib 7.6.0 et pyparsing sur le chemin d’import, la roue a reproduit exactement le plan ORG B. L’environnement Explorer utilise Streamlit 1.67.0.
- La vérification d’espaces Git a repéré des espaces historiques dans des requêtes, traces et sorties. Les règles ciblées de `.gitattributes` préservent leur contenu. Le contrôle final de l’index passe.

Après le commit et le tag, Git indiquait un arbre propre, un commit local d’avance sur la référence `origin/main` et aucun diff des fichiers suivis. Ce rapport est le seul fichier non suivi créé après cette vérification. Le tag annoté se résout vers le SHA ci-dessus.
