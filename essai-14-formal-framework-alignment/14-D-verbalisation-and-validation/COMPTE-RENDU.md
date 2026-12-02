# Essai 14-D · Verbalisation et validation sémantique

La chaîne produit un cadre sémantique multivariable vérifié indépendamment, génère des formulations et applique un contrôle textuel, une reconstruction de contrat indépendante et un contrôle de référence. Elle archive les tentatives et peut reformuler à partir de diagnostics assainis. Les références exhaustives restent immuables. [Cadre sémantique](SEMANTIC-FRAME-SPECIFICATION.md) · [Protocole](VALIDATION-PROTOCOL.md)

## Résultats

- **109 instances formelles** après déduplication des 72 références de 14-C et de 37 négatifs Nobel. Sur la population complète, la baseline canonique génère 25 questions. L’anglais contrôlé produit **124 formulations automatiquement acceptées pour 62 instances**. En mode systématique, ces 124 formulations sont en attente de deux annotations indépendantes. [Attrition](DISTRIBUTION-ATTRITION.md)
- **Comparaison appariée sur 11 instances.** La baseline canonique génère une question. Gemma produit du texte sur les 11, avec 11 formulations distinctes sans reprise et 21 avec reprise. **Aucune sortie Gemma n’est automatiquement acceptée** et la reprise ne récupère aucun cas. Le parseur de grammaire s’abstient hors de son fragment. [Comparaison des modèles](MODEL-COMPARISON.md)
- **Contrôles adversariaux.** La décision combinée accepte les deux contrôles fidèles et rejette les neuf formulations incorrectes construites. Le contrôle textuel détecte huit défauts et s’abstient une fois. Le parseur établit cinq différences et s’abstient quatre fois. L’ajout d’un type déjà vrai pour les mêmes réponses sur le snapshot reste une différence de contrat. [Diagnostics](outputs/adversarial.json)

Le premier essai local a révélé six appels où un titre de prix Nobel contenait un alias d’une réponse. Le protocole révisé remplace ces titres par des alias de prix opaques, identiques pour les questions positives et négatives, et écarte les libellés encore risqués avant génération. L’audit n’a retrouvé aucun de ces alias de réponse dans les 33 appels révisés. Les traces initiales restent des diagnostics locaux. [Audit lexical et résultats](resultats.json)

## Portée et rejeu

**161 contrôles de non-régression et 9 nouveaux tests passent** sous macOS. Parmi les 161, 13 sont des contrôles sur archive historique et 148 utilisent le package courant. Les profils de l’étude déterministe ont été reproduits à l’octet près sous deux graines de hachage. L’API, la CLI et le panneau de revue Streamlit partagent la chaîne et ont été testés. Aucun résultat humain réel n’est enregistré. [Tableau](TABLEAU.md) · [Feuille d’annotation](HUMAN-ANNOTATION.csv) · [Manifest](manifest.json)

Depuis la racine du dépôt, exécuter `.venv/bin/python <dossier-14-D>/controles/run_new.py` pour les contrôles nouveaux. Le pilote historique `controles/replay.py` prend un dossier temporaire issu d’une archive Git et un chemin vers PyYAML verrouillé déjà extrait. Les sorties brutes des modèles locaux et les dispositions sont archivées sous `outputs/`. Les mesures humaines et la validation sémantique de questions libres restent ouvertes.
