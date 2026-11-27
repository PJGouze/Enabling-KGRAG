# Résultats par entrée

| Cas | Question brute, sans marqueurs du tokenizer | Réponses BGP | Fidèle | Diagnostic Codex |
| --- | --- | ---: | :---: | --- |
| WDV-subject | What airport is used by general aviation? | — | oui | L’aéroport demandé correspond au sujet. Le contexte d’aviation générale est conservé. |
| WDV-property | What is the main purpose of Livramento Do Brumado Airport? | — | non | La question vise un but principal absent du claim et invite à répondre general aviation, pas use. |
| WDV-object | What type of aviation uses the airport? | — | oui | Demande le type d’aviation. La référence the airport dépend du contexte WDV. |
| A-ORG-1 | What organization is the Research Department a part of? | 1 | oui | L’organisation parente du département est le bon objet. |
| A-ORG-2 | What is Charles' surname? | 1 | oui | Le patronyme demeure la réponse. Dans ORG, Charles identifie la personne ici. |
| A-ORG-3 | Who is the member named in this membership record? | 6 | non | Le démonstratif this ne fixe aucune affectation en question autonome. Le témoin Deborah est un membre parmi six. |
| A-N-1 | Who is the individual 2014 Chemistry award record naming as its laureate? | 1 | non | Lauréat correctement demandé, mais plusieurs attributions individuelles 2014/chimie existent. L’IRI du dossier est connu du pilote seulement. |
| A-N-2 | When was the Nobel Prize in Chemistry awarded? | 1 | non | L’année est le bon rôle. Le prix de chimie n’est pas désambiguïsé parmi les millésimes. 2014 est vérifié pour l’IRI fixé. |
| A-N-3 | What is included in the 2014 nobel prize in chemistry? | 3 | non | Le prix est identifiable. Included ne fixe pas la classe d’objet attendue, même si les trois valeurs de hasPart sont récupérables. |
| B-ORG | Who is the member of the Research Department? | 1 | non | La question peut recevoir Charles, Deborah ou Edward. Le rôle, le type et l’unicité de l’affectation conjointe ne sont pas exprimés. |
| B-ORG-role | What is the role of the Research Department? | 1 | non | Role est présent lexicalement mais le possesseur grammatical devient le département. Charles et son affectation disparaissent. |
| B-N02 | Who is the 2014 nobel prize in chemistry laureate? | 3 | non | La question vise le lauréat du prix; elle autorise le lien direct et omet la chaîne hasPart puis laureate. Le nombre de réponses peut être identique. |
| B-N03 | What year does Eric Betzig receive his award? | 1 | non | Interroge une année d’attribution d’une personne au lieu de l’année du prix ayant ce dossier comme partie. Le nom est contextualisé différemment. |
| B-N04 | Who is the laureate of the 2014 Nobel Prize? | 3 | non | Seul le lien prix–lauréat direct et l’année survivent. La catégorie, les trois contraintes de la branche indirecte et leurs identités sont perdues. |
| B-N-YC | Who is the 2014 Laureate Award laureate? | 3 | non | La catégorie Chimie est omise. L’expression Laureate Award laureate ne rend pas la portée commune année–catégorie–lauréat. |
| C-ORG-branche | Who is the member of the Research Department? | 3 | non | Sortie strictement égale à celle du motif complet. Le type et l’affectation ne sont pas explicités. |
| C-ORG-jointure | Who is the Chief Research Officer? | 1 | non | Le titre est conservé mais l’organisation et la séparation des deux affectations disparaissent. |
| C-N-categorie | Who is the 2014 winner of the Laureate Award? | 3 | non | Le millésime reste. Winner conserve approximativement la projection laureate, mais l’articulation au même dossier est implicite. |
| C-N-annee | Who is the laureate of the Laureate Award? | 15 | non | La catégorie, seule contrainte paramétrique de ce contrôle, est omise. |
| C-N-alias-1037 | What is John's surname? | 1 | non | John ne désigne pas un lauréat unique. La question peut pointer vers Hopfield ou Cornforth. |
| C-N-alias-247 | What is John's surname? | 1 | non | Sortie textuelle identique au cas Hopfield et référence RDF différente. |

Le nombre de réponses porte sur le BGP de référence. Les diagnostics portent sur la question visible et sont préliminaires.
