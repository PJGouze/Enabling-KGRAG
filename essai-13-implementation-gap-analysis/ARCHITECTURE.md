# Architecture du checkpoint du 30 novembre

Le tag pointe sur `9dc970b`. La comparaison avec le HEAD audité ne montre que deux ajouts documentaires. Le package est sous `src/enabling_kgrag`, version 0.1.0. Les chemins de modules ci-dessous sont relatifs à ce dossier.

| Couche | Modèles et points d’entrée | Sorties et consommateurs |
|---|---|---|
| Ingestion | `ingestion.load_kg`, `KnowledgeGraph`, `canonical_graph`, `configuration.ExtractionConfig` | `Graph` canonisé et métadonnées SHA-256. Ontologie séparée. Turtle et N-Triples pour les fichiers. La lexicalisation a aussi son propre chargement RDF/XML. |
| Extraction | `patterns.characteristic_sets.Index`, `patterns.composition.discover`, `patterns.extraction.extract_patterns`, `patterns.model.Pattern` | `Catalogue`, `catalogue/schema.json`, vues DOT/Cytoscape, motifs relationnels, classes observées, témoins et bornes. |
| Validation formelle | `validation.Matcher`, `guard_accepts`, `recompute_support`; `evidence.reconstruction.reconstruire` | Liaisons et témoins BGP. Le Matcher applique budgets et gardes internes. Le chemin SPARQL est un contrôle distinct. |
| Contrats | `templates.model.Template`, `role_assignment.RoleConfig`, `canonicalization.template_identity`, `catalogue.TemplateCatalogue`, `compilation.compile_template` | `templates/schema.json`, `templates/catalogue.schema.json`, deux SELECT et orientations bornées. |
| Instanciation | `templates.instantiation.discover_parameters/instantiate_parameter/instantiate_template/instantiate_catalogue`, `instance_model.instance_id` | `templates/instance.schema.json`, NDJSON, réponses scalaires, témoins groupés, capacités et complétude. |
| Plans et composition | `sampling.build_plan/allocate_quotas/sample_instantiations`, `sampling.capacity_composer.prepare_templates/compose/admission` | `sampling/schema.json` pour les plans structurels. Le Composer de capacité retourne configuration, population, identifiants sélectionnés et rapport. |
| Interface | `explorer.app`, `catalogue_view`, `graph_view`, `evidence_view`, `composer`, `capacity`, `selection`, `worker` | Streamlit, Cytoscape embarqué, import et export de catalogue/sélection, fiches, témoins, quotas et résultats. Le worker borne certaines opérations locales. |
| Langue | `verbalisation.contract.Grounding/frame`, `lexicon.Lexicon`, `realisation.resolve/realize`, `verbalisation.cli.run` | `verbalisation/schema.json`, un résultat par grounding traité avec traces lexicales et dispositions. |
| Mesures | `evaluation.evaluator.evaluate`, `registry`, `complexity`, `validity`, `evidence`, `coverage`, `diversity`, `distributions`, `process` | `evaluation/schema.json`, mesures intrinsèques et statuts des métriques non calculables. |
| Interface en ligne de commande | `enabling-kgrag extract/inspect/validate/sample/templates/compose/evaluate/verbalise/explore`; `python -m enabling_kgrag.templates.instantiate_cli` | Le package fournit les APIs Python et CLI locales. `TemplateCatalogue` et les schémas sont les frontières d’échange. |

## Surfaces touchées par les réponses multiples

- `Template` sérialise déjà `answer_variables`, mais impose une longueur de un. L’énumérateur, les couleurs de rôles, le classement et les schémas doivent adopter les ensembles de rôles et un ordre de colonnes canonique. Le rendu de requête accepte déjà une liste de projections et `reconstruct_template` renvoie des tuples.
- `discover_parameters`, `instantiate_parameter`, `_portability`, `instance.schema.json`, les commandes de génération et l’admission Composer doivent traiter des clés de projection composées. L’ensemble de liaisons complet doit rester disponible pour produire la relation et le graphe unique.
- L’interface doit rendre les positions de réponse, les jointures et les termes RDF, afficher l’état de chaque orientation et donner accès aux nouveaux profils. Le cadre linguistique doit passer de `answer_variable` à des positions ordonnées. Les mesures de complexité et le diagnostic des témoins doivent cesser de déstructurer une projection à une colonne.
- Une migration versionnée peut lire les archives scalaires comme des tuples unitaires et associer les identifiants historiques aux nouveaux. La compatibilité de lecture, la stabilité des identifiants, les JSON Schema et la parité API/CLI/GUI sont quatre contrôles distincts.

## Couverture des tests et scripts

`tests/` contient six suites unittest de package. Les contrôles historiques sont distribués dans les essais 05 à 09 et agrégés par `essai-11-dataset-composer/controles/historique.sh`. L’essai 11 vérifie les plans, les graphes et le Composer. Les essais 12-A/B/C rejouent les orientations et l’instanciation via leurs scripts `controles/rejouer.py`. bis-A vérifie les métriques et références, bis-B les populations et comparaisons, bis-C l’admission, la parité et les preuves RDFLib. 12-D vérifie le cadre, la lexicalisation, les dispositions, la parité CLI et la reproductibilité. Les résultats d’exécution individuels sont dans `resultats.json` et `outputs/`.
