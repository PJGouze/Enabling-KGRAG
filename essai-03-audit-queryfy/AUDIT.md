# Essai 03 — Audit des six sorties Queryfy

Les identifiants `TL-01` à `TL-03` et `QW-01` à `QW-03` reprennent les index d’origine de chaque lot. Le graphe comporte **71 triplets** et son empreinte correspond à celle d’`org.ttl` dans les essais précédents. L’audit repose sur les faits explicites du graphe. Une question composée doit pouvoir recevoir une réponse pour chacune de ses parties. Une interrogation « qui » ou « quelle organisation » qui présuppose une relation absente ne compte pas comme résolue par une liste vide.

| ID et question originale | Entité, relation, contraintes et réponse attendue | Répondabilité et faits RDF | Comparaison entre sortie brute, texte transmis et référence |
| --- | --- | --- | --- |
| **TL-01** — What is the role of the Chief Research Officer (CRO) in the Research Department at Wonder Org? | Le titulaire de `:chiefResearchOfficer` dans `:researchDep`, unité de `:wonderOrg`. Relation demandée au sens usuel : ses responsabilités. Réponse attendue : description textuelle. | **Information insuffisante.** Une instance `org:Membership` associe `:charles` au service et au rôle. Le graphe encode le titre via `org:role`, sans décrire ses missions. Une lecture « qui occupe le poste ? » donnerait Charles Turner, mais changerait la relation demandée. | **Extraction** : une clôture Markdown seule, donc texte transmis vide. Après extraction et retrait du point-virgule final, la requête s’exécute et renvoie zéro ligne. **Sens** : recherche un titulaire, ne fixe ni le service ni Wonder Org, et fait partir `org:member` du service au lieu de l’affectation. Elle compare `org:role` à une chaîne plutôt qu’à l’IRI du rôle. Les responsabilités proposées par le modèle ne sont pas documentées. Le contrôle [TL-03 partiel](references/TL-03-partielle.rq) permet d’identifier le titulaire. |
| **TL-02** — What is the role of the Marketing Department at Wonder Org, and who is the Marketing Manager? | `:marketingDep` rattaché à `:wonderOrg`. Mission du service et personne qui porte `:marketingManager` dans cette unité. Réponse attendue : description et identité. | **Information insuffisante.** `rdf:type`, `rdfs:label` et `org:unitOf` donnent le type, le nom et le rattachement du service. Une affectation identifie Francine Brown. La mission reste absente. Si « role » désigne le type d’unité, le graphe donne `org:OrganizationalUnit`, sans détail fonctionnel. | **Extraction** : clôture seule, transmission vide. Requête extraite exécutable, zéro ligne. **Sens** : les variables `?marketingDep` et `?wonderOrg` n’imposent aucune identité. La requête relie à tort un service à son responsable via `org:unitOf` et ne projette aucune personne. La réponse du modèle décrit des fonctions sans nommer Francine, obtenue par la [référence partielle](references/TL-02-partielle.rq). |
| **TL-03** — What is the role of the Research Department at Wonder Org, and who is the Chief Research Officer? | `:researchDep` rattaché à `:wonderOrg`. Mission du service et personne qui porte `:chiefResearchOfficer` dans cette unité. Réponse attendue : description et identité. | **Information insuffisante.** `rdf:type`, `rdfs:label` et `org:unitOf` documentent le service. Une affectation identifie Charles Turner. Le graphe ne décrit pas la mission. Une lecture « type du service » donnerait `org:OrganizationalUnit`. | **Extraction** : clôture seule, transmission vide. Requête extraite exécutable, zéro ligne. **Sens** : le service et son organisation restent des variables libres. La requête associe à tort le poste à un service via `org:unitOf` et ne renvoie aucun titulaire. La réponse textuelle ajoute un lien hiérarchique absent du graphe. La [référence partielle](references/TL-03-partielle.rq) identifie Charles. |
| **QW-01** — What is the address of Charles Turner's home? | `:charles`, identifié par prénom et nom. `vcard:hasAddress` avec type `vcard:Home`. Réponse attendue : adresse postale en langage courant, ou nœud d’adresse et propriétés en lecture RDF. | **Ambiguë.** Le domicile a un nœud d’adresse typé et un pays `"UK"`. La lecture RDF est **répondable**. La lecture « adresse postale » est insuffisamment documentée, faute de rue, ville et code postal. Voir [référence conditionnelle](references/QW-01.rq). | Le bloc brut et le texte transmis ont le même corps SPARQL. Exécution réussie, zéro ligne. **Sens** : aucun lien avec `:charles`. Le test textuel `STRSTARTS` ne conserve pas la contrainte `rdf:type vcard:Home`. Le modèle donne la classe `vcard:Home`, que la référence distingue du nœud et du pays. |
| **QW-02** — Which organization has Edward Johnson as its chief research officer? | `:edward` et le rôle exact `:chiefResearchOfficer`. Réponse attendue : unité de l’affectation ou organisation mère via `org:unitOf`. | **Information insuffisante.** La prémisse n’est pas satisfaite dans les données. `org:Membership` donne à Edward le rôle `:researcher` à `:researchDep`, lié à `:wonderOrg`. Le directeur enregistré pour cette unité est Charles. Cela ne permet pas de déclarer qu’Edward ne pourrait avoir ce rôle ailleurs. [Contrôle de la prémisse](references/QW-02-premisse.rq). | Le corps brut est conservé. **Syntaxe** : RDFLib rejette le signe `=` dans `HAVING COUNT(?org) = 1`. **Sens** : les filtres de prénom et nom ciblent Edward. La requête omet la contrainte de rôle, emploie `org:Person` et `org:membership` à la place du type et du chemin d’affectation du graphe, et ne distingue pas unité et organisation mère. La réponse textuelle reprend la prémisse erronée pour ce service. |
| **QW-03** — Who is the marketing manager for Deborah Jackson? | `:deborah`. Lien de supervision directe par une personne au rôle `:marketingManager`, ou responsable marketing de son unité. Réponse attendue : identité de la personne. | **Information insuffisante.** `org:Membership` place Deborah comme chercheuse au service recherche. Le graphe ne définit pas de relation de supervision ni d’affectation de responsable marketing dans son unité. Francine occupe le poste au service marketing, lecture qui exigerait de remplacer la relation « for Deborah » par « at Wonder Org’s Marketing Department ». | Le corps brut est conservé. **Syntaxe** : RDFLib rejette `?member` dans `?person org:membership org:member ?member`. **Sens** : aucun lien avec `:deborah`, `?manager` n’est jamais lié et aucun rôle RDF n’est testé. Edward, proposé par le modèle, est enregistré comme chercheur. La [référence TL-02 partielle](references/TL-02-partielle.rq) établit le fait distinct concernant Francine. |

## Adresse de Charles et résultats typés

La [requête indépendante QW-01](references/QW-01.rq) fixe `:charles`, suit `vcard:hasAddress`, impose `rdf:type vcard:Home` et liste les propriétés de l’adresse en plus de son type. Elle renvoie une ligne.

| Valeur | Type RDF | Ce qu’elle établit |
| --- | --- | --- |
| Nœud d’adresse `_:cb747a…` | Nœud anonyme (`BNode`) | Le graphe représente un objet adresse relié à Charles. L’identifiant local ne constitue pas une adresse postale. |
| `vcard:Home` | IRI (`URIRef`) | L’objet adresse est classé comme domicile. |
| `vcard:country-name` | IRI (`URIRef`) | La seule propriété renseignée sur le nœud, hors `rdf:type`, indique le pays. |
| `"UK"` | Littéral `xsd:string` en RDF, sans datatype explicite dans RDFLib et sans langue | Le pays du domicile enregistré est « UK ». Le graphe ne renseigne pas de localisation postale plus précise. |

Les résultats complets, y compris l’identifiant canonique du nœud anonyme, figurent dans [resultats.json](resultats.json), avec le texte intégral des six sorties brutes, le texte transmis, les exceptions exactes et les requêtes de référence. Les références partielles servent à vérifier les faits et ne valident pas les questions originales.

## Effectifs et arbitrage

| Mesure | Effectif |
| --- | --- |
| Questions répondables telles qu’écrites, lecture stricte | **0/6** |
| Questions ambiguës | **1/6** |
| Questions à information insuffisante | **5/6** |
| Requêtes exécutables telles que transmises à RDFLib à l’essai 02 | **1/6**, résultat vide |
| Requêtes exécutables après extraction des trois sorties TinyLlama | **4/6**, quatre résultats vides |
| Requêtes fidèles parmi les questions répondables, lecture stricte | **0/0**, proportion non définie |
| Si la lecture RDF de QW-01 est acceptée | **1/6** question répondable et **0/1** requête fidèle |

L’arbitrage principal est de savoir si une question sur une « adresse » peut être considérée comme répondable par le nœud d’adresse et son seul pays. Il faut aussi décider si, pour les questions composées TL-02 et TL-03, le type administratif peut tenir lieu de « rôle du service » ou si une réponse partielle suffit. Le tableau principal exige les deux volets et interprète « rôle du service » comme sa mission. Pour QW-03, aucune des deux lectures usuelles de « for Deborah » n’est étayée.

## Reformulations proposées

- **TL-01** et **TL-03** — Qui occupe le poste de directeur de la recherche dans le service recherche de Wonder Org ?
- **TL-02** — Qui occupe le poste de responsable marketing dans le service marketing de Wonder Org ?
- **QW-01** — Quel pays le graphe indique-t-il pour le domicile de Charles Turner ?
- **QW-02** — Quel rôle Edward Johnson occupe-t-il, dans quel service et dans quelle organisation ?
- **QW-03** — Qui occupe le poste de responsable marketing à Wonder Org ?

## Rejouer sur le Mac

Depuis `essai-03-audit-queryfy/` :

```sh
LC_ALL=C LANG=C LC_CTYPE=C shasum -a 256 -c sources.sha256
../essai-02-queryfy-local/.venv/bin/python auditer.py > resultats.json
```

Le script utilise Python et RDFLib. Les quatre fichiers [SPARQL de référence](references/) déclarent leurs préfixes et peuvent être exécutés séparément sur `sources/org.ttl`. Le script utilise une copie canonique du graphe pour stabiliser les identifiants de nœuds anonymes dans le JSON.
