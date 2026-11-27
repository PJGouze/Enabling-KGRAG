# Essai 09-D · Audit et pilote RevOnt

**27 novembre 2026. Décision C — conserver RevOnt comme baseline expérimentale et source méthodologique.** Son T5 fournit des formulations à partir d’une verbalisation et d’une réponse. Sur ce pilote, il a produit 21 sorties en local, identiques lors d’un second passage. Selon le diagnostic préliminaire, 4 sur 21 satisfont le critère de fidélité retenu, dont 2 sur 6 pour les triplets ORG/Nobel et 0 sur 6 pour les orientations conjonctives. Les omissions affectent précisément les jointures et paramètres dont dépend le contrat KGQA.

Le checkpoint annoté `checkpoint-2026-11-26` pointe sur `98b9295733007b686ecc95b062e7c84081a7c737`, le commit validé jusqu’à l’essai 11. Le rapport du checkpoint existait déjà comme fichier non suivi. Le rejeu historique a réussi sur les 91 tests et les comparaisons de sorties de l’essai 08-A. Les fichiers suivis ont un diff vide. [Trace Git](traces/git.txt) · [Tests](traces/tests-historiques.log)

## Trois niveaux de preuve

- **Rejeu partiel sur WDV.** Le générateur institutionnel `get_question` est exécuté tel quel, extrait du fichier source par AST. Le tokenizer et le T5 de la révision épinglée sont chargés localement, puis la fonction est appelée pour les trois orientations du premier claim Airport dans WDV. L’énoncé WDV est l’entrée d’origine. La question sur le prédicat « use » introduit une notion de finalité principale et déplace la réponse. Le pilote ne reproduit ni l’abstraction Wikidata, ni la correction, ni le pipeline de filtrage entraîné.
- **Protocole A, adaptation à six triplets.** Trois triplets ORG et trois Nobel-small vérifiés couvrent les relations entre ressources, les littéraux, et la lexicalisation de `member` et `hasPart`. L’orientation cible la valeur de la relation. Les sorties précises sur le département parent et le patronyme de Charles passent le diagnostic. Dans les autres cas, le référent du dossier ou du prix demeure ambigu, ou le domaine des réponses est élargi.
- **Protocole B, adaptation conjonctive.** Cinq motifs archivés et six orientations, avec ORG Membership typé (trois arcs et un type), N02 (deux arcs), N03 (trois arcs), N04 (cinq arcs et trois types), et année–catégorie–lauréat (trois arcs et un type). La seconde orientation ORG conserve la verbalisation et le témoin en changeant la variable cible et les paramètres. Elle déplace le rôle de Charles vers le département. N02 réduit la chaîne à une relation prix–lauréat, N03 déplace l’année du prix vers l’attribution individuelle, N04 perd la catégorie et la double liaison au même lauréat. Le motif année–catégorie perd la catégorie. L’adaptateur transmet du texte au T5 et conserve les identités RDF à côté de ce texte.

Les verbalisations ORG et Nobel ont été rédigées en anglais à partir des triplets vérifiés en reprenant les noms propres, les valeurs de réponse et les relations. Un libellé linguistique peut contextualiser une URI sans devenir un triplet du motif. Les cas indiquent les motifs abstraits, témoins RDF, contraintes, requêtes de référence, requêtes de sélection du témoin et empreintes de graphes. Les étiquettes des nœuds anonymes sont canonisées pour le rejeu. Le Nobel du pilote est l’extrait Nobel-small déjà archivé. Aucune question historique n’a été fournie au générateur. Le journal RDFLib signale les dates lexicalement invalides déjà présentes dans Nobel-small. Les assertions d’appartenance et la sélection des témoins passent.

## Contrôles négatifs et répondabilité

- **Branche ORG.** Le motif complet et le motif sans rôle produisent exactement la même question, « Who is the member of the Research Department? ». Le BGP complet donne Charles seul. La projection sans rôle donne trois liaisons.
- **Jointure ORG.** Sur le graphe négatif historique, le BGP à affectation commune produit zéro liaison et la variante à deux affectations distinctes en produit une. La sortie de cette dernière ne conserve que le titre. Elle ne précise ni le département ni l’identité distincte des affectations.
- **Nobel.** En retirant la catégorie, les mots changent mais la question complète avait déjà perdu la catégorie. En retirant l’année, le millésime disparaît et la catégorie reste omise. Avec la catégorie seule dans le BGP, la projection comporte 15 lauréats dans l’extrait contre 3 pour année et catégorie.
- **Réponse désignée.** ORG passe de Charles à Chief Research Officer sur les mêmes faits. La sortie change d’orientation, mais demande le rôle du département.
- **Collisions lexicales.** Hopfield et Cornforth ont deux URI vérifiées et le même prénom RDF « John », utilisé comme libellé contrôlé. Les deux sorties « What is John's surname? » sont identiques alors que les réponses RDF diffèrent. Le prénom est commun à plusieurs lauréats de l’extrait.
- **Similarité.** Les embeddings MiniLM sont ceux du composant amont. La paire manuelle ORG « même affectation / affectations séparées » atteint 0,973 de cosinus. Les paires manuelles Nobel avec année ou catégorie retirée atteignent 0,881 et 0,896. Les sorties T5 brutes avec catégorie ou année retirée atteignent respectivement 0,951 et 0,934 face à la sortie complète. Cette proximité ne valide aucune identité de prédicat, de paramètre ou de jointure. Le classifieur entraîné sur QQP et le clustering n’ont pas été rejoués.
- **BigCQ.** Le module institutionnel implémente une recherche dans 549 patrons SPARQL-OWL préparés. Lors du contrôle borné à trois patrons, la fonction originale choisit pour N04 une requête de comptage sur `rdfs:subClassOf`. RDFLib exécute la chaîne et renvoie une ligne contenant le compte 0, incompatible avec la projection sur les lauréats et les cinq arcs de N04. L’audit statique confirme l’absence de compilation d’un BGP depuis le graphe et de validation des contraintes conjointes. Ce micro-contrôle ne mesure pas l’exactitude des résultats sur les 549 patrons.

Chaque entrée a une réponse témoin. La **répondabilité de la question** est annotée à part selon la variable effectivement visée et la possibilité de relier ses paramètres au RDF. Une question peut recevoir une réponse utile ou partager le même ensemble de réponses tout en élargissant le motif, comme N02. Les diagnostics Codex sont préliminaires. Le seuil est strict sur les contraintes, les types explicitement sélectionnés, la projection et la désambiguïsation. WDV est jugé avec son contexte de claim. Dix-sept entrées présentent un écart ou une ambiguïté qui motive une revue humaine. Aucune notation ne constitue une validation humaine indépendante.

## Mesures locales

| Mesure | Premier passage réussi | Second passage |
| --- | ---: | ---: |
| Chargement tokenizer et modèle, recopie des tenseurs incluse | 2,74 s | 2,21 s |
| Inférence médiane par entrée | 0,29 s | 0,33 s |
| Étendue des temps par entrée | 0,23–0,57 s | 0,25–0,57 s |
| Pic RSS du processus | 1,06 Gio | 1,20 Gio |
| Sorties et erreurs de génération | 21 / 0 | 21 / 0 |

CPU ARM64, deux threads, décodage glouton, longueur maximale 64 tokens, inférence hors ligne. Les temps excluent l’import initial et la vérification RDF. Le premier essai d’installation a révélé la dépendance protobuf du tokenizer. Un premier processus d’inférence s’est arrêté dans BLAS avec SIGBUS. Les deux passages ci-dessus utilisent les mêmes poids SafeTensors avec une recopie dans un stockage alloué par PyTorch. Ces échecs de démarrage sont distincts du compteur par entrée. Les mesures décrivent deux passages sur les mêmes entrées et ne sont pas extrapolées à un corpus.

## Conséquences pour 12-A

L’intérêt méthodologique de RevOnt est le passage d’un énoncé déclaratif à différentes orientations interrogatives et l’usage d’une baseline linguistique légère. La fonction T5 est isolable et le checkpoint Apache-2.0 est disponible. Le pipeline complet exige WDV, des appels Wikidata et des dépendances partiellement spécifiées. Ajouter une enveloppe multi-triplets préserve les métadonnées en sortie du pilote, mais ne fournit au T5 aucun mécanisme pour stabiliser les jointures ou les identifiants. Maintenir le pipeline amont ou ses substitutions lexicales n’apporte donc pas la garantie manquante, et la correction comporte une licence distincte non commerciale.

Pour 12-A, prendre le motif RDF, la variable projetée, les paramètres et les contraintes typées comme contrat du template. Conserver les identités de variables jusqu’à l’exécution SPARQL et utiliser les paires négatives de 09-D comme tests de discrimination. Une formulation RevOnt peut servir de proposition linguistique, avec le contrôle de fidélité au motif avant admission dans un dataset. La décision reste limitée à cette échelle pilote.

[Audit des sources et licences](AUDIT.md) · [Tableau des sorties](TABLEAU.md) · [Résultats complets](resultats.json) · [Sorties brutes](sorties/brutes.json) · [Contrôles](controles/resultats.json) · [Installation et rejeu](traces/commandes.md)
