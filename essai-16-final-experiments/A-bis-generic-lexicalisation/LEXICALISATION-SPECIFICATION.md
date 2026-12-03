# Spécification de la lexicalisation

Le graphe du snapshot continue d’être l’unique graphe de calcul des contrats, Ea et Ga. Une instance de LayeredLexicon reçoit ce graphe en lecture, des ressources RDF lexicales distinctes et un dictionnaire optionnel. Une ressource fournit un identifiant de provenance, ses prédicats de labels et de descriptions, des chemins d’identifiants et d’éventuelles routes de préfixe. L’index de résolution par rôle couvre les termes du graphe et les entrées de dictionnaire déclarées explicitement. Les annotations ne sont pas ajoutées à ce graphe.

La priorité est donnée à un terme exact du dictionnaire déclaré, puis aux labels explicites du snapshot, puis aux annotations RDF autorisées. Les labels de l’annotation sont préférés aux descriptions. L’index peut aussi proposer un identifiant explicitement décrit pour une entité numérotée, puis un nom local alphabétique interprétable. Une relation inconnue sans libellé ni description admissible déclenche une abstention. Les littéraux et leurs formes RDF bénéficient du traitement existant. Les traces distinguent la forme explicite, sa dérivation par route ou description, la qualification désambiguïsée et le terme non résolu.

Pour deux titres ou libellés identiques dans un même rôle, le moteur cherche une qualification par identifiant explicite unique. À défaut, un suffixe opaque stable est dérivé de l’IRI, sans déduire une identité commune entre ressources. La forme non qualifiée reste ambiguë dans le parseur. Le record de provenance inclut la forme source, l’annotation utilisée, l’IRI annotée et l’éventuel identifiant de désambiguïsation. Deux titres identiques associés au même identifiant sont testés par un contrôle synthétique. Le parseur résout la question avec l’index public et la compare ensuite au contrat de référence.

L’adaptateur Wikidata est déclaré dans le pilote, avec deux préfixes, le rôle prédicat et un filtre de suffixes P numériques. Le chemin OpenCitations suit les relations d’identification de la notice bibliographique et les valeurs littérales associées. Aucune règle Wikidata ou OpenCitations n’est codée dans le moteur de routage. Le moteur historique apporte déjà un alias opaque spécifique aux prix Nobel. Ce comportement existant est conservé dans les trois bras et mesuré.

La demande L2 ne dépend que des paramètres et des constantes des templates gelés. L’index choisit les expressions à partir des annotations et des rôles RDF, sans lire Ea, Ga ou la répondabilité. Le contrôle référentiel après construction du cadre peut bloquer une lexicalisation retenue lorsqu’il détecte un risque de divulgation. Il ne choisit pas de formule de remplacement. L’exécution de ce filtre et de la validation formelle reste identique entre L0, L1 et L2.

## Rejeu local

Depuis la racine du dépôt, après disponibilité des captures autorisées.

```bash
exp=essai-16-final-experiments/A-bis-generic-lexicalisation
PYTHONPATH=src .venv/bin/python "$exp/controles/test_lexical_resources.py" -v
PYTHONHASHSEED=0 PYTHONPATH=src .venv/bin/python "$exp/controles/experiment.py"
PYTHONPATH=src .venv/bin/python "$exp/controles/manifest.py"
```

Le bras L0 utilise Lexicon. L1 utilise LayeredLexicon avec l’ontologie Nobel ou les captures déjà présentes de 16-A. L2 ajoute les réponses RDF approuvées et conservées dans captures. Il ne retire aucune source L1. Les rapports comportant des chaînes archivées restent locaux dans exports. Aucun modèle génératif libre ne participe à ce protocole.

En cas de libellés anglais identiques marqués par des variantes telles que en et en-us, l’enrichissement choisit en par priorité et départage les autres cas avec un ordre stable. Les neuf rapports lexicaux concordent à l’octet près sous deux graines de hachage Python. [Reproductibilité](outputs/reproducibility.log)
