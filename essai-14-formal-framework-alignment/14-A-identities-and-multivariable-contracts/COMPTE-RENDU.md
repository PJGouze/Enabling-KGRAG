# Essai 14-A · Identités topologiques et contrats multivariables

La chaîne formelle traite maintenant les réponses à plusieurs colonnes comme des **tuples RDF corrélés**. Le catalogue d’orientations et l’Explorer exposent les identités topologiques orientée et non orientée. Les variantes typées peuvent être proposées à partir d’un témoin vérifié du snapshot. Les références et les formats scalaires historiques restent utilisables. [Migration](MIGRATION.md)

## Point de départ

Le compte rendu de l’essai 13 mentionne `dfc10f5`. Son manifest et le HEAD de départ de 14-A indiquent `d1c4ccd`. Le premier est le parent du second. Le diff contient uniquement l’ajout de `docs/FORMAL-FRAMEWORK.md`. Le code est donc identique entre ces deux commits. Les empreintes de la spécification, des références de l’essai 13 et des documentations à leur état de départ figurent dans le [manifest](manifest.json).

## Résultats

- **Énumération.** Les décomptes bruts pour 2 à 6 variables sont **5, 19, 65, 211 et 665**. Les statuts distinguent filtrage paramétrique, budget d’examen, déduplication et limite d’export. L’Explorer présente aussi les orientations canoniques examinées qui restent hors du catalogue exporté.
- **Fixtures.** Les **18 comparaisons** ORG, ORG à jointure négative, Nobel-small et Nobel-full ont terminé avec égalité exacte des ensembles de tuples moteur/RDFLib. La liaison négative de référence donne zéro réponse. La projection lauréat–année liée à la catégorie Chemistry donne 15 tuples sur l’extrait et 198 sur Nobel-full. Les budgets de preuve sont 512 affectations, 12 000 états et 64 liaisons retenues par cas. La rétention est distincte du calcul des tuples et des compteurs. [Tableau](TABLEAU.md)
- **Reproductibilité.** Les exports des 18 cas sont identiques avec les graines de hachage 0 et 191. Les contrôles synthétiques vérifient également la stabilité du catalogue à deux graines, la canonicalisation sous renommage, les symétries, les boucles, les arcs parallèles, le lien entre tuples et témoins et la distinction entre classes du motif et topologie. [Contrôles](outputs/synthetic.log)
- **Non-régression.** **136 tests historiques et 8 nouveaux tests passent** sous macOS. Aucun test final échoué, ignoré ou bloqué. Le verrou et le build réussissent. Le rejeu ciblé scalaire de 12-D reproduit 11 artefacts à l’octet près. La parité du catalogue API/CLI, l’instanciation CLI et le panneau d’orientations Streamlit sont vérifiés. [Résultats et commandes](resultats.json)

Les journaux des premiers essais sont conservés. Le premier rejeu bis-A a révélé une incompatibilité de l’appel scalaire du vérificateur de témoins. Le premier contrôle synthétique a révélé que le schéma rejetait le nouveau préfixe de template. Les deux problèmes sont corrigés et les suites ont été rejouées. Le contrôle supplémentaire du schéma de catalogue résout sa référence relative à partir du registre local de schémas. Le premier essai ORG utilisait un parseur de contrat qui refusait le `ORDER BY` de la requête historique. Les contrôles finals lient directement les IRI de la fixture.

## Conventions retenues

La version 1 des identités topologiques abstrait les noms et catégories de sommets et les prédicats. Elle conserve les égalités entre sommets, les boucles et la multiplicité. La topologie non orientée cumule les arcs antiparallèles par paire non ordonnée. Les classes explicites participent à l’identité sémantique et au contrat. Pour les variantes typées, la règle proposée retient une variante par témoin initial vérifié, sous les budgets du catalogue.

Le mode multivariable s’active explicitement pour l’énumération CLI/API. Les templates et instances à plusieurs colonnes portent le format 0.2.0. Les colonnes suivent le renommage canonique du contrat. Des noms peuvent s’échanger lorsque les colonnes appartiennent à une orbite d’automorphisme. La représentation exportée déclare l’ordre pour chaque tuple. Les témoins restent attachés à leur tuple. La verbalisation canonique signale un statut `unsupported` pour ces contrats. [Note ESWC](NOTE-ESWC.md) · [Matrice F1–F13 actualisée](IMPLEMENTATION-MATRIX-v2.csv)

Les unions exhaustives de référence, la génération négative, les nouveaux quotas et l’évaluation de système relèvent des essais suivants.


## Rejeu local

Depuis la racine du dépôt, exécuter `.venv/bin/python <dossier-14-A>/controles/run_new.py`.
Le pilote `controles/run.py` reprend les suites historiques. Il prend en arguments une extraction
temporaire de `git archive HEAD` avec les entrées RDF locales requises et un
répertoire PyYAML 6.0.3 déjà disponible. Les scripts historiques qui écrivent des
résultats s’exécutent dans cette extraction. Les journaux donnent les commandes
effectives et les codes de retour.
