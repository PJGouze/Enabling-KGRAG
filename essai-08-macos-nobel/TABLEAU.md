# Essai 08-A — Contrôles macOS

| Contrôle | Résultat attendu | Résultat observé | Statut | Commentaire |
|---|---|---|---|---|
| Synchronisation Git | Dépôt propre et aligné sur GitHub | `main`, `origin/main` et `FETCH_HEAD` à `5563e16359e20a2da90bb6da8871eacf70cad1ba`. Écart 0/0 | réussi | Le commit du 25 novembre est sur GitHub. Les essais 04 à 07 sont présents. |
| Python et Poetry | CPython 3.12 natif, Poetry 2.5.2 et venv dédié | CPython 3.12.3 ARM64 dans `.venv`, Poetry 2.5.2 dans un environnement distinct | réussi | Le Python Homebrew 3.12.6 reste disponible. |
| Verrou et dépendances | Verrou valide, RDFLib 7.6.0 et pyparsing 3.3.3 | `poetry check --lock`, `poetry install` et `pip check` réussis | réussi | PyYAML 6.0.3 a été chargé depuis un répertoire temporaire, avec les empreintes du verrou. |
| Ollama | API locale joignable, inventaire des modèles | Client et serveur 0.24.0, trois modèles listés | réussi | L’API a répondu sur le port 11434. |
| G.1 — KG original | 71 triplets, SHA-256 attendu | 71 triplets, `011030d318ee20e5b98be3c6c4a95f8ddd8219f91d6e6008f37d03cb2f936297` | réussi | Relecture RDF et hachage de l’archive. |
| G.2 — Essai 04 | Charles Turner, deux chemins sur une même affectation typée, équivalence modulo nœuds anonymes | Charles Turner, deux chemins et quatre triplets distincts, équivalence validée | réussi | Exécution de la requête archivée et comparaison au dataset pilote. |
| G.3 — Essai 05 | Quatre triplets issus du KG, variables partagées et combinaisons invalides rejetées | Quatre triplets du KG, affectation partagée, branche scindée et fait inventé rejetés. 5 tests réussis | réussi | Tests exécutés dans la copie temporaire. |
| G.3 — Graphe négatif | 75 triplets et aucun résultat pour la requête conjointe | 75 triplets, SHA archivé conforme, zéro liaison SPARQL, graphe régénéré isomorphe | réussi | Graphe de rejeu archivé séparément. |
| G.4 — Essai 06 | Artefacts intègres et contrôles ontologiques déterministes | Empreintes et nombres de triplets conformes pour D, ORG, FOAF et vCard. 4 tests réussis | réussi | Les tests couvrent les variantes, l’annotation et les résultats archivés. |
| G.5 — Essai 07 | Requête native valide et exécutable sur D. Charles Turner via une affectation typée | Une liaison pour Charles Turner et jointure typée confirmée. 4 tests réussis | réussi | La requête archivée a été exécutée telle quelle. |
| G.5 — Preuve Qwen | 12 triplets dont les 4 de référence, 8 supplémentaires et rejet par égalité stricte | 12 triplets, couverture des 4, 8 supplémentaires et rejet confirmé | réussi | Le rejet est le verdict attendu du vérificateur. |
| Groupe optionnel d’inférence | Compatibilité d’exécution sur ce Mac | Roue ARM64 de Torch visible dans le verrou. Installation et exécution du groupe non testées | non évalué | Hors périmètre du rejeu déterministe. |
