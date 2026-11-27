# Essai 12-B · Attribution automatique des rôles

**27 novembre 2026.** Le moteur énumère les orientations d’un motif RDF, les déduplique par l’identité canonique de 12-A et produit un catalogue versionné. Le point de départ Git est `98b9295733007b686ecc95b062e7c84081a7c737`, tag `checkpoint-2026-11-26`. Les graphes, catalogues et plans historiques ainsi que les livrables et sources de 12-A conservent leurs empreintes.

## Contrat et provenance

Les composants de 12-A continuent de construire, valider, identifier et compiler le contrat. Le moteur 12-B choisit une variable réponse, énumère les sous-ensembles de paramètres et attribue le rôle existentiel aux variables restantes. Il conserve tous les triplets et jointures. Les contrôles synthétiques vérifient la formule brute pour un à huit variables, les symétries, les constantes et gardes, la coexistence de plusieurs natures RDF, les rôles multiples et les budgets.

Le catalogue fournit des profils par variable et des chemins vers leurs sources. Le degré local et les types imposés viennent du motif. Les autres observations viennent d’un témoin et du profil associé à son terme. Même lorsque le catalogue dispose d’un effectif de support exact, cette observation reste échantillonnée. Une valeur inconnue reste distincte d’une absence observée. Les identifiants de nœuds anonymes restent locaux au graphe.

## Couverture ciblée

Les politiques `exhaustive_bounded` et `ranked` retrouvent les huit orientations distinctes attendues à l’échelle relationnelle. Les deux graphes ORG retrouvent les trois orientations et les deux graphes Nobel retrouvent les cinq. Parmi les références Nobel, N01, N02 et N03 ont aussi le même identifiant exact. Les contrats relationnels ORG, N04 et année–catégorie–lauréat diffèrent des références typées de 12-A. Une exécution distincte, avec les types ajoutés explicitement et leur provenance, retrouve ces identifiants exacts. Ces ajouts n’interviennent pas dans les exécutions sur catalogue.

Sur les deux graphes ORG, `anchored` retrouve personne et rôle. L’orientation département est exclue par absence de paramètre lexicalisable observé. Cela décrit le témoin disponible pour les paramètres personne et rôle. Les cinq orientations Nobel ciblées passent cette politique.

## Comparaison à budgets communs

Sur les catalogues entiers, le budget principal examine **4 096 attributions par graphe et politique**. Il traite 43 motifs ORG, 42 ORG négatif, 80 Nobel-small et 77 Nobel, en comptant le dernier motif partiellement visité. Ces préfixes représentent une fraction des 185, 234, 4 201 et 4 260 motifs disponibles. Aucun des motifs de référence ne tombe dans les préfixes principaux. Leur couverture est donc mesurée dans le protocole ciblé. Les effectifs théoriques et admissibles du tableau portent sur l’ensemble du portefeuille. Les effectifs canoniques, compatibles et retenus portent sur les attributions effectivement examinées. Les distributions sont calculées sur les templates retenus. La portabilité des paramètres compte une observation par variable de paramétrage.

L’ordre par identifiant et le classement utilisent le même préfixe d’exploration. Sous la configuration principale, `ranked` privilégie les réponses terminales et les paramètres peu nombreux. Sur Nobel, **216 sur 320** templates classés sont globaux, contre **32 sur 320** dans la politique par identifiant. Les composantes relatives aux paramètres sont sans valeur pour une orientation globale et ne pénalisent pas sa moyenne. Cette distribution reflète les poids non ajustés et la composition du préfixe. Elle ne mesure pas la qualité d’une question. `anchored` écarte les orientations sans ancre observée et exclut ainsi les questions globales.

Le budget resserré examine 768 attributions par graphe et politique et réduit les effectifs retenus à 37–76 selon le graphe et la politique. Les sorties archivées donnent les familles, positions et natures RDF observées, les détails de classement, ainsi que les causes d’absences des références dans les parcours bornés.

## Contrôle empirique local

Les profils principaux ont donné **36 contrôles de faisabilité réussis sur 36**. Trois templates paramétrés par graphe et politique ont été compilés avec les paramètres d’un témoin existant. Les réponses distinctes et la multiplicité des liaisons concordent entre RDFLib et le moteur historique. Les résultats conservent une preuve par contrôle et distinguent son nombre de liaisons du nombre de réponses distinctes. Les vérifications concernent uniquement les paramétrages testés. Les cas sans témoin portable rencontré pendant cette sélection sont comptés à part.

Les 36 documents d’expérience ont été validés sur le schéma JSON et les quatre catalogues classés principaux sont identiques octet pour octet sous deux graines de hachage. Les **101 tests de référence et les 9 nouveaux tests** réussissent. Les métriques de temps incluent la génération et l’export dans un processus isolé. Le pic RSS inclut le chargement du catalogue et l’import Python. Le Composer conserve ses seize plans et son schéma. La faisabilité linguistique et les capacités exhaustives d’instanciation restent hors de ce résultat.

[Documentation anglaise](../../docs/question-role-assignment.md) · [Tableau](TABLEAU.md) · [Résultats](resultats.json) · [Exemples automatiques](controles/exemples-automatiques.json) · [Note ESWC](NOTE-ESWC.md) · [Commandes](traces/commandes.md)
