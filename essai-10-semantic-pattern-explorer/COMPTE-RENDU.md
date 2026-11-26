# Essai 10 — Semantic Pattern Explorer

**26 novembre 2026. L’explorateur fonctionne localement sur les quatre graphes figés, dont le catalogue Nobel complet de 4 260 motifs.** Le parcours Chrome a vérifié le chargement, les filtres, l’inspection interactive, le recalcul, la reconstruction bornée et l’export d’une sélection. Le moteur continue de fonctionner hors de l’environnement graphique.

## Audit du contrat et choix d’interface

Le catalogue 09-E/F reste en version 0.1.0. L’interface utilise l’API `load_kg`, `extract_patterns`, `Catalogue`, `recompute_support`, `validate_witness`, `reconstruct_proofs`, `proof_view` et `pattern_query`. Les identifiants topologique, structurel, sémantique et enraciné restent distincts. Les nœuds et arêtes sont rendus à partir des identifiants de nœuds archivés. Les contraintes effectives, les racines, les profils observés, les preuves, leurs statuts, les provenances et les troncatures restent des champs distincts. Aucune référence historique n’alimente la découverte ni les vues. Les références servent uniquement aux contrôles de l’expérience.

| Technologie | Licence auditée | Résultat local |
|---|---|---|
| Streamlit 1.67.0 | Apache-2.0 | Installé via le groupe optionnel sur ARM64, formulaires, tests AppTest et rendu local dans Chrome. |
| Cytoscape.js 3.33.1 | MIT | Asset embarqué dans un composant `st.iframe`. Flèches, prédicats, boucles, parallèles, clic de nœud et arête, zoom et déplacement vérifiés. Aucun CDN. |
| PyVis 0.3.2 | BSD-3-Clause | Les données du contrôle contiennent deux arcs parallèles orientés, une boucle et un littéral. Le template fourni en mode `in_line` référence encore deux assets Bootstrap distants. Une adaptation du template serait nécessaire pour respecter le périmètre hors ligne. |
| Graphviz 14.0.4 | EPL-1.0 dans le fichier COPYING local | DOT conserve les directions, arêtes parallèles et boucles. Utilisable pour les rendus statiques, sans interaction dans une image exportée. |

Le site officiel Graphviz indique EPL-2.0 pour les versions courantes. L’audit utilise la licence livrée avec le binaire 14.0.4 installé. Les licences du groupe optionnel Streamlit et jsonschema, de Pillow et du bundle Cytoscape sont distinctes de la licence projet, qui reste à décider. Le groupe `explorer` ajoute Streamlit 1.67.0 et jsonschema 4.26.0. Toutes les versions des groupes Poetry antérieurs ont été conservées. Le script d’outillage n’a pas utilisé le Node système, qui ne démarrait pas à cause d’une bibliothèque ICU manquante. Le bundle a été récupéré depuis le paquet npm figé et Playwright Python apporte son propre pilote. [Streamlit](https://docs.streamlit.io/develop/api-reference/text/st.iframe) · [Cytoscape.js](https://js.cytoscape.org/) · [PyVis](https://pyvis.readthedocs.io/_/downloads/en/latest/pdf/) · [Graphviz](https://graphviz.org/license/)

## Parcours utilisateur

Les cinq vues sont en anglais. L’aperçu charge l’instance et une éventuelle ontologie séparée, affiche les namespaces utilisés et les préfixes enregistrés, et distingue graphe et catalogue. Le catalogue peut être ouvert seul. Lorsqu’un RDF est chargé, l’empreinte doit correspondre avant de recalculer un support. Les documents et références de nœuds sont validés à l’ouverture.

Les paramètres d’extraction sont soumis par formulaire. L’ajout d’un commutateur générique au package permet la composition seule. Les algorithmes et leurs réglages par défaut restent ceux de 09-E/F. Le cache de session de la dernière extraction est indexé par empreintes du graphe et de l’ontologie, version du moteur et configuration. Le changement de graphe réinitialise le catalogue incompatible, les mesures et la sélection. Le smoke test a vérifié le succès du cache sur une deuxième extraction ORG, puis le changement vers ORG négatif.

La grille rend neuf miniatures PNG par page au lieu d’instancier un composant par motif. Les filtres gardent une distinction entre nombres connus et inconnus. L’Inspector dispose de trois couches, abstraite, relationnelle/sémantique et témoin RDF. Le graphe utilise des flèches et styles non chromatiques pour distinguer les termes et contraintes. Un même identifiant de variable mène à un seul nœud graphique. Les types observés ne deviennent pas des types exigés. Le calcul d’un cycle dirigé est présenté séparément de la famille primaire issue de la projection non orientée. Le triangle N04 est un exemple de triangle sans cycle dirigé.

Dans Evidence Explorer, la vérification confronte les liaisons et triplets du témoin au graphe chargé. Le BGP, les contraintes, les triplets et l’empreinte sont accessibles. La reconstruction suit le budget de preuves. L’Inspector peut recalculer le nombre de liaisons et de preuves distinctes, les images par variable, le nombre de centres et le MNI. Un budget dépassé laisse les totaux non calculés inconnus. Découverte, reconstruction et recomptage s’exécutent en processus fils avec annulation et coupe murale par minuterie. Le délai s’applique même si le navigateur cesse d’interroger le statut. Le précontrôle RDFLib et la coupe murale sont des mécanismes distincts. La lecture RDF, la validation JSON et l’indexation initiale restent synchrones. Les uploads sont bornés à 64 Mio et le JSON de catalogue décompressé à 128 Mio.

Dataset Composer conserve une présélection indépendante de la pagination et des filtres. Il permet le retrait et l’export JSON avec version de schéma, empreinte, version moteur et identifiants de motifs. Les quatre exports de contrôle sont dans [controles](controles/). Le resampling, les pondérations et la génération linguistique sont hors de cet essai.

## Validation et performances

Les quatre fichiers RDF et les quatre catalogues 09-E/F ont été vérifiés par SHA-256. Les contrôles reflètent les 185, 234, 4 201 et 4 260 motifs archivés. ORG Membership, N01–N03, le triangle et l’extension à cinq arcs de N04 et le cas année–catégorie sont présents et cohérents avec leurs témoins, leur BGP et leurs graphes orientés. Les contrôles vérifient aussi les littéraux entiers et en langue anglaise observés dans Nobel. Les catalogues synthétiques préexistants vérifient les boucles, arêtes parallèles et identités partagées. Le navigateur Chrome local a exécuté les quatre scénarios avec blocage des requêtes externes et zéro tentative externe observée. Les captures réelles sont conservées sous [captures](captures/).

Le tableau présente des mesures ponctuelles, incluant la navigation Streamlit et l’intervalle d’interrogation du statut de worker. Le temps de chargement du catalogue seul est mesuré séparément du chargement initial du RDF et du navigateur. La mémoire RSS en fin de parcours couvre le lanceur Python et son processus Streamlit, hors Chrome et hors pics du worker. Ces mesures décrivent le Mac de l’essai, avec 8 Gio. Elles ne démontrent pas une borne de performance pour des graphes plus grands.

Les **72 tests historiques** et les **10 nouveaux tests** ont réussi. AppTest est complété par de vrais parcours Playwright, car la validation du canevas interactif, des téléchargements et des uploads nécessite le navigateur. Les premiers passages ont révélé une durée par défaut AppTest trop courte et la fermeture du formulaire de configuration au retour du worker. Le délai de test et la persistance du formulaire ont été corrigés. Le contrôle pur du moteur a été exécuté avec RDFLib et pyparsing seuls sur son chemin d’import.

## Rejeu et préparation de publication

```sh
poetry install --with explorer
poetry run enabling-kgrag explore
poetry run python -m unittest discover -s tests -p test_explorer.py -v
```

Le [guide en anglais](../docs/explorer.md) documente l’installation et le tutoriel. Les [traces](traces/) et les scripts de contrôle précisent le rejeu Chrome et la comparaison des technologies. Les catalogues archivés peuvent contenir des chemins absolus, des littéraux et des avertissements non déterministes. Le bouton de métadonnées portables retire le chemin de provenance et le texte des diagnostics, conserve les comptes et n’exporte pas les témoins. Les IRIs RDF locales et les contenus potentiellement identifiants restent à vérifier avant toute diffusion des artefacts sources. Aucun commit, push ou publication n’a été effectué.
