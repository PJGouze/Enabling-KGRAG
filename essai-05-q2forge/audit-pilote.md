# Audit du pilote KGQA

| Fichier | Responsabilité |
| --- | --- |
| `answers.py` | `paths`, `make_answers` et `answer_graph` exigent le motif ORG avec deux branches, un type, une personne URI et une affectation anonyme. `read_triple` décode URI et nœuds anonymes. Le recours à l’isomorphisme RDF est générique. L’encodage du pilote suppose que les termes sont des URI ou des nœuds anonymes. |
| `rejouer.py` | Lit le graphe, fixe son empreinte et son cardinal, résout les libellés, instancie `VALUES`, compare la requête archivée et contrôle les liaisons sur la même instance RDFLib. Le test de jointure utilise les deux affectations `researcher` du département de recherche. |
| `verifier_extraction.py` | Lit deux objets JSON et délègue le contrôle à `check_extraction`. Le format de verdict est réutilisable. |
| `template.json`, `charles.rq` | Le template distingue texte, paramètres, projection et motif. La requête impose le type, le rôle et le département sur la même variable `?affectation`. |
| `charles.dataset.json` | Une cible distincte et un ensemble de preuve comprenant quatre triplets distincts. Le triplet `org:member` figure dans les deux branches. |

`make_answers` ajoute un ensemble par ligne et `answer_graph` impose une affectation différente par ensemble. Deux affectations peuvent donc prouver la même personne. Le pilote calcule les cibles distinctes indépendamment de la liste de preuves. Pour le cas Charles, l’URI cible attendue est vérifiée après exécution. Le prototype teste séparément deux preuves pour une personne et une preuve pour une seconde personne.

Le vérificateur contrôle chaque ensemble avant la comparaison par isomorphisme du graphe formé par leur union. Il accepte un renommage cohérent des nœuds anonymes et l’ordre arbitraire des ensembles. Chaque chemin doit garder l’ordre de ses deux triplets. La disparition d’un ensemble, l’ajout d’une affectation distincte et la répétition d’une affectation échouent. Le rejet de l’extension par un ensemble distinct a été testé, ainsi que le rejet d’une liste vide. L’isomorphisme de l’union convient ici parce que les contraintes sur la forme et l’unicité préservent les limites des ensembles. Un format de preuves générique devra comparer la collection d’ensembles elle-même ou encoder leurs limites.

La validation de la structure et celle des faits sont deux opérations distinctes. `check_extraction` utilise la référence exportée. La vérification des triplets dans l’instance RDF source appartient à `make_answers`. Le graphe négatif de cet essai teste les deux opérations indépendamment.
