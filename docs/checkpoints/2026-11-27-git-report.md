# Rapport de sauvegarde Git · 27 novembre 2026

Le checkpoint local est créé. Le dépôt GitHub est public et le ticket limite le push à un dépôt privé. La synchronisation a été suspendue après vérification de la visibilité. Le dépôt distant conserve sa visibilité et ses références.

| Élément | État |
| --- | --- |
| Branche locale et branche cible | main |
| Dépôt distant | https://github.com/PJGouze/Enabling-KGRAG |
| Visibilité | Public, confirmé par l’API GitHub authentifiée |
| Authentification | Disponible via le gestionnaire Git macOS. L’API indique le droit push |
| Commit précédent | 98b9295733007b686ecc95b062e7c84081a7c737 |
| Nouveau commit local | 2dac8a6af9d9a2f7fa37adc2cfbd63af998ad39f |
| Ancien tag local | checkpoint-2026-11-26, pointant vers 98b9295733007b686ecc95b062e7c84081a7c737 |
| Nouveau tag local | checkpoint-2026-11-27, annoté et pointant vers 2dac8a6af9d9a2f7fa37adc2cfbd63af998ad39f |
| Fichiers du nouveau commit | 273, dont 267 ajouts et 6 modifications |
| Branche distante après fetch et lecture directe | 5563e16359e20a2da90bb6da8871eacf70cad1ba |
| Écart | 0 commit distant seul et 2 commits locaux d’avance |
| Push de main et des deux tags | Suspendu. Aucun des deux tags ne figure dans la lecture directe des références distantes |
| Working tree final | Le présent rapport local est le seul fichier non suivi. Index et fichiers suivis propres |

## Message du commit

~~~text
feat: implement formal KGQA question templates and evidence-grounded instantiation

- Audit RevOnt and retain it as an experimental linguistic baseline
- Implement the formal question template model
- Add role-aware canonicalization and SPARQL compilation
- Implement automatic question role assignment
- Add configurable template enumeration and ranking policies
- Introduce versioned question template catalogues
- Discover satisfiable RDF parameter assignments
- Estimate formal and portable template capacities
- Generate distinct answer sets and grouped evidence subgraphs
- Preserve RDF term identities and parameter symmetries
- Extend reproducibility controls and scientific documentation
- Validate 119 cumulative tests
~~~

## Audit et contrôles

- L’indexation ciblée inclut le rapport non suivi du 26 novembre, le package, les tests, le README, le changelog, le checkpoint scientifique et les artefacts 09-D et 12-A/B/C. La liste et le diff indexés ont été vérifiés. Les dépendances verrouillées restent inchangées.
- Le contrôle de signatures de secrets a examiné les fichiers du commit en préparation et le delta du checkpoint précédent, y compris le texte décompressé des archives gzip. Aucune signature de clé privée, token usuel ou identifiant incorporé à une URL n’a été détectée. Aucun fichier ajouté ou modifié par ce commit ne dépasse 1 Mo. Les neuf fichiers de plus de 1 Mo examinés dans le checkpoint précédent sont des catalogues, inventaires et traces historiques.
- Les clones RevOnt, modèles, environnements, caches, dépendances téléchargées, profils de navigateur et données tierces locales historiquement exclues restent hors commit. Les versions, empreintes et procédures de reconstruction sont dans les manifestes et commandes des essais. Les notices existantes sont préservées. La licence définitive d’Enabling-KGRAG reste à décider.
- Python 3.12.3, Poetry 2.5.2 et RDFLib 7.6.0 correspondent à la référence. Le verrou est valide. Le build wheel et sdist réussit et les deux archives contiennent les modules et schémas JSON de templates et d’instances.
- Les 119 tests cumulés passent. Les 304 entrées SHA-256 contrôlées dans les manifestes couvrent les artefacts des quatre essais récents, leurs sources et les entrées historiques référencées, dont les seize plans du Composer.
- Les compteurs scientifiques ont été comparés aux JSON. Les 169 occurrences portables et complètes de 12-C et les 4 834 tuples portables Nobel cumulés par orientation sont confirmés. Le contrôle ORG à affectation commune donne zéro réponse contre une pour le BGP séparé. Le contrôle négatif année–catégorie Nobel figure dans les suites historiques rejouées.

GitHub CLI est absent. La visibilité et le droit d’écriture ont été vérifiés via l’API GitHub, avec le secret fourni au processus HTTP par le gestionnaire d’identifiants Git. Les références distantes ont été relues par Git. La vérification post-push est sans objet puisque le push est suspendu. Aucune release ou publication scientifique n’a été créée.
