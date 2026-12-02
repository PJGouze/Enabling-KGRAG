# Essai 14-B · Graphes réponses exhaustifs et négatifs vérifiés

Le moteur produit une référence 0.3.0 avec des tuples RDF corrélés et un graphe réponse Ga unique. Le Matcher parcourt les affectations complètes, puis RDFLib vérifie indépendamment les réponses sur le snapshot et sur Ga, la couverture de tous les témoins, l’inclusion dans le snapshot et le nombre de triplets distincts. La rétention de la provenance est bornée séparément. [Spécification de Ga](ANSWER-GRAPH-SPECIFICATION.md)

**Les 18 cas ORG et Nobel de 14-A ont une référence vérifiée.** Pour N03, un seul tuple correspond à trois affectations et trois témoins, dont l’union contient cinq triplets. N04 préserve la jointure sur le lauréat. Sur Nobel-full, le contrat year-category produit **198 tuples, 198 témoins et 792 triplets distincts**. Ga est identique avec 64 liaisons retenues puis avec zéro. Le contrôle synthétique de suffisance retrouve toutes les réponses après omission d’un témoin alternatif et rejette néanmoins le graphe réduit par la comparaison des unions. [Tableau](TABLEAU.md)

**Sur ORG, trois substitutions sur quatre sont des négatifs vérifiés** et la capacité est exacte pour l’univers déclaré. Les huit substitutions tentées sur chacun des deux snapshots Nobel restent positives. Le plafond de tentatives laisse leurs capacités négatives inconnues. Aucune des vingt tentatives exécutées n’a été interrompue. Le cas vide de la fixture historique ORG-negative est une vérification distincte. [Politique de génération](NEGATIVE-GENERATION-POLICY.md)

## Coûts observés

Pour le contrôle year-category sur Nobel-full, le passage avec 64 liaisons retenues a pris environ 14 ms de recherche et collecte hors construction de Ga, 10 ms de construction, 8 ms de sérialisation des triplets et 30 ms de vérification. Le passage sans rétention donne les mêmes 792 triplets, avec des temps voisins. La référence compacte passe d’environ 325 kB à 225 kB. Le pic RSS du processus mesuré est d’environ 181 Mio et comprend le chargement du KG. Ces mesures proviennent d’un seul rejeu pour ces budgets et instantanés. [Mesures](outputs/references-measured.json)

## Compatibilité et tests

Le HEAD de départ est `d1c4ccd`. Le manifest recense les modifications 14-A déjà présentes et leurs empreintes. L’implémentation réutilise le Matcher, les identifiants, les contrats et la sérialisation des termes. Les formats historiques restent lisibles. Seuls le point d’entrée CLI et la documentation d’instanciation reçoivent des ajouts dans les fichiers déjà modifiés par 14-A. Les artefacts des essais 13 et 14-A passent la vérification d’intégrité.

**144 tests de non-régression et 9 nouveaux tests passent** sous macOS. Sur les 144, 131 exécutent le package courant et 13 sont rejoués dans l’archive historique `5563e16`. Aucun test final échoué, ignoré ou bloqué. Le verrou et la construction du package passent. Les références et les rapports de perturbation sont identiques à l’octet près avec les graines de hachage 0 et 191, hors mesures. Le premier rejeu byte à byte de 12-D manquait le fichier Nobel-full dans l’archive temporaire. Après ajout d’un lien vers le snapshot figé, les 11 artefacts sont reproduits. [Résultats et commandes](resultats.json) · [Manifest](manifest.json)

Les histogrammes par template et les nouveaux quotas du Composer restent au périmètre de 14-C. Le statut de répondabilité reste dans la référence et la provenance. [Note ESWC](NOTE-ESWC.md) · [Matrice v3](IMPLEMENTATION-MATRIX-v3.csv)

## Rejeu

Depuis la racine, lancer `.venv/bin/python <dossier-14-B>/controles/run_new.py`.
Le pilote `controles/replay.py` prend une extraction de `git archive HEAD` dans
un dossier temporaire, complétée par les fixtures locales ignorées par Git, et
le chemin vers une roue PyYAML 6.0.3 verrouillée déjà extraite. Pour recalculer
les tableaux et le manifest, lancer `controles/archive.py` avec le dossier
temporaire du rejeu en argument. Les commandes effectives sont archivées.
