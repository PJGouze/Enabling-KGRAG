# Sources et composants de RevOnt

## Provenance

La publication de Ciroku et al. (2024), *Journal of Web Semantics* 82, article 100822, désigne le dépôt institutionnel dans les notes 5 et 35. La figure 2 et la section 3 rangent la formalisation SPARQL parmi les travaux futurs. L’archive Zenodo 11221899 contient le PDF de l’article. Son MD5 correspond à la notice, `fe947d3c6b1a92eeb69d9ffd6bb39171`. La version déposée au King’s Research Portal donne accès au texte de ces sections. [DOI](https://doi.org/10.1016/j.websem.2024.100822) · [Archive](https://zenodo.org/records/11221899) · [Manuscrit](https://kclpure.kcl.ac.uk/portal/files/257691951/RevOnt_Revisions_Jongmo_3_.pdf)

| Dépôt | Révision et date du commit | Périmètre observé | Licence déclarée |
| --- | --- | --- | --- |
| King’s Knowledge Graph Lab | `711cb2237a839cfc053645d23046cdfdef1b19b8`, 2024-03-28 09:21:58 UTC | 638 fichiers suivis. CLI, notebook, dépendances, trois orientations, jeux d’évaluation, BigCQ, clustering et classification de paraphrases | MIT pour le code dans le README. Aucun fichier LICENSE suivi. CC BY 4.0 pour WDV-CQ dans le README et la notice dédiée |
| FiorelaCiroku | `5be90678f3f2442d0a57342edb0e07cc21dd22fe`, 2023-01-04 19:04:46 +01:00 | 44 fichiers suivis. Scripts séparés, sortie Airport modifiée à l’import par le générateur, deux orientations, aucun module BigCQ ou de réduction | Aucun fichier LICENSE suivi ni licence de code explicite publiée dans le README rendu |

[Révision institutionnelle](https://github.com/King-s-Knowledge-Graph-Lab/revont/tree/711cb2237a839cfc053645d23046cdfdef1b19b8) · [Révision de l’autrice](https://github.com/FiorelaCiroku/RevOnt/tree/5be90678f3f2442d0a57342edb0e07cc21dd22fe) · [WDV-CQ](https://zenodo.org/records/10370725) · [BigCQ amont](https://github.com/dwisniewski/BigCQ)

Les deux HEAD ont été comparés par fichiers. Le dépôt de l’autrice correspond à un état fonctionnel différent. Son générateur parcourt WDV au niveau du module, sélectionne Airport et écrit une liste préexistante ouverte en `r+`. Le notebook institutionnel désigne une troisième URL et une branche `codeConsolidation`. Le rejeu fixe le dépôt institutionnel à sa révision auditée.

## Cartographie du dépôt institutionnel

| Étape | Fichier et fonction | Entrées et sorties | Dépendances et réseau | Isolation |
| --- | --- | --- | --- | --- |
| Lecture | `main.py:readingJson` | Tableau JSON WDV filtré par `theme_label` | ijson, disque | Possible sans modèles en déplaçant les imports |
| Abstraction | `Scripts/verbalizationAbstraction.py:VerbalizationAbstaction`, `Scripts/functions.py:runSPARQLQuery` | Verbalisation existante, labels, descriptions, QID, type d’objet. Produit des remplacements lexicaux et `generalizedContext` | MiniLM, NLTK WordNet/OMW téléchargés à l’import, Transformers, torch, correction T5, qwikidata | Demande un fournisseur de classes et de labels et une gestion explicite des collisions. La branche objet réutilise une variable de score de la branche sujet |
| Génération | `Scripts/questionGeneration.py:get_question`, `questionGeneration` | Texte `answer: …  context: … `, sortie décodée T5. L’enveloppe utilise sujet, prédicat et objet puis retire les marqueurs et certaines ponctuations | Transformers, torch, tokenizer SentencePiece. Le checkpoint se charge à l’import. Inférence locale possible | Oui, fonction isolée et réellement rejouée. L’enveloppe lit encore `verbalisation_unk_replaced` même lorsque `generalizedContext` existe |
| Généralisation après génération | `Scripts/pipeline.py:generlizationPipeline` | Questions et descriptions WDV, patrons JSON par thème. Sorties `generalized*CQ` | CamemBERT NER, MiniLM, WordNet, Wikidata et correction | Couplée à WDV. Le code calcule des candidats de substitution via NER et recharge les patrons d’abstraction du disque pour l’écriture des questions |
| Correction | `Scripts/functions.py:sentenceGrammarCheck` | Chaîne non vide vers chaîne générée, cinq faisceaux, longueur minimale 1 | HappyTransformer et `vennify/t5-base-grammar-correction` | Isolable avec son checkpoint. Audit statique seulement. Les sorties brutes restent disponibles pour évaluer l’effet éventuel d’une correction |
| Filtrage et paraphrases | `Scripts/questionReduction.py:preprocess_questions`, `ParaphraseDetection`, `SiameseClassifier` | Déduplication exacte après trim. Le classifieur reçoit des paires et labels QQP, entraîne puis affiche des métriques | sentence-transformers, torch, pandas, pool de processus. MiniLM dans le point d’entrée | Aucun classifieur entraîné livré ni interface de validation BGP. Le pilote isole le modèle d’embedding et mesure le cosinus décrit dans l’article au titre de diagnostic, sans classifier les sorties |
| Clustering | `Scripts/questionReduction.py:CQClustering`, `generate_clusters` | Liste de questions vers affectations HDBSCAN dont le bruit, prétraitement par UMAP. Paramètres 15 voisins, 5 dimensions, taille minimale 28, graine UMAP 42 | MiniLM, UMAP, HDBSCAN, numpy, sklearn. Parcours de visualisation avec matplotlib, seaborn et adjustText | Les 21 sorties du pilote sont en dessous de la taille minimale d’un cluster. Audit statique |
| Association SPARQL | `Scripts/questionMapping.py:embedding_BigCQ`, `finding_cloests_query`, `questionMapping` | Lots JSON `cqs` et `query`, sélection par norme L2 moyenne sur embeddings, sortie JSON de chaînes `*_query` | MiniLM, torch, fichiers BigCQ locaux | La recherche est isolable une fois les embeddings disponibles. Aucun motif RDF ou paramètre de graphe ne lui est passé |

Wikidata intervient dans la provenance du corpus WDV et dans la recherche de classes `wd:Q… wdt:P31/wdt:P279? ?c` sur le service SPARQL avec label anglais et jusqu’à cinq essais. L’identifiant de claim, l’objet structuré `wikibase-item`, `subject_dec`, `object_desc`, les labels et la verbalisation préparée traversent le pipeline. `main.py` accepte le JSON WDV. L’inférence T5 accepte deux chaînes. Aucun chemin audité ne charge un RDF arbitraire et n’en produit des verbalisations.

## SPARQL et portée réelle

BigCQ est publié sous licence MIT en amont. Le dépôt institutionnel embarque 549 associations BigCQ déjà préparées. `finding_cloests_query` choisit et retourne une chaîne existante. Il n’y a aucune liaison des paramètres au graphe cible, vérification de type ou de jointure, compilation d’un BGP, ni exécution de la requête par le module. Les patrons BigCQ peuvent contenir des variables conjointes par construction, sans garantie de correspondance avec le motif à l’origine de la question. Le dépôt de l’autrice n’implémente ni ce rapprochement ni un compilateur.

Le parcours `main.py` calcule `generalizedQuestions` mais transmet `questionData` au module de mapping. Les champs généralisés y sont initialisés vides par la génération. Le test d’existence cherche `Data/Temp/BigCQEmbeddings.pt` tandis que l’écriture et la lecture visent `Data/BigCQ_dataset/BigCQEmbeddings.pt`. Le contrôle borné du pilote exécute la fonction de sélection d’origine sur trois patrons et teste la chaîne obtenue avec RDFLib. Il mesure la portée technique de la sélection, sans estimer son taux de précision sur le catalogue complet. [Mapping institutionnel épinglé](https://github.com/King-s-Knowledge-Graph-Lab/revont/blob/711cb2237a839cfc053645d23046cdfdef1b19b8/Scripts/questionMapping.py)

## Dépendances et poids

Aucune version Python n’est exigée dans les fichiers audités. Le `requirements.txt` épingle uniquement urllib3 1.26.11 et joblib 1.1.0. Il manque notamment des dépendances directes telles qu’adjustText, seaborn, NLTK et protobuf. Le verrou complet est à reconstruire avant une reproduction du pipeline. PyTorch 2.6.0, Transformers 4.49.0, RDFLib 7.6.0, sentencepiece 0.2.0 et protobuf 6.33.6 ont été installés sur CPython 3.12.3 ARM64 pour le pilote. Les étapes qui chargent plusieurs modèles à l’import et le classifieur multiprocessus demandent une validation spécifique sous 8 Gio. Leur pic mémoire n’a pas été mesuré.

| Usage | Checkpoint | Poids d’un format | Licence de la fiche |
| --- | --- | ---: | --- |
| Génération locale | [mrm8488/t5-base-finetuned-question-generation-ap](https://huggingface.co/mrm8488/t5-base-finetuned-question-generation-ap/tree/c81cbaf0ec96cc3623719e3d8b0f238da5456ca8) | 1 187 738 330 octets SafeTensors | Apache-2.0 |
| Abstraction, similarité, mapping | [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | 90 868 376 octets SafeTensors | Apache-2.0 |
| NER | [Jean-Baptiste/camembert-ner](https://huggingface.co/Jean-Baptiste/camembert-ner) | 440 168 896 octets SafeTensors | MIT |
| Correction | [vennify/t5-base-grammar-correction](https://huggingface.co/vennify/t5-base-grammar-correction) | 891 730 879 octets PyTorch bin | CC BY-NC-SA 4.0 |
| Candidats instanciés dans `main.py` | all-mpnet-base-v2, paraphrase-mpnet-base-v2 et paraphrase-MiniLM-L3-v2 | 437 971 872, 437 971 872 et 69 569 488 octets SafeTensors | Apache-2.0 pour les trois |

Les révisions des fiches consultées et les tailles sont archivées dans `configurations/modeles.jsonl`. MiniLM a été rejoué depuis une révision préexistante du cache, enregistrée dans les contrôles. Les poids de NER, de correction et des trois candidats de réduction n’ont pas été téléchargés pour cet essai. HappyTransformer, sentence-transformers, qwikidata et NLTK n’ont pas été nécessaires au rejeu isolé et leur compatibilité combinée reste à vérifier. Le modèle de correction a des conditions propres, indépendantes de la licence MIT déclarée du code.
