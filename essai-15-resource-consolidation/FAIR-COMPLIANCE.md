# Audit FAIR

Cet audit décrit l’état actuel de la ressource. Les critères sont alignés sur les principes FAIR et les questions techniques du Resources Track. [Principes FAIR](https://doi.org/10.1038/sdata.2016.18) · [Critères ESWC 2027](https://2027.eswc-conferences.org/calls/papers-resource-track/)

| Dimension | État observé | Critère de fermeture |
|---|---|---|
| Findable, F1–F4 | Identifiants stables de snapshot, template, instance et formulation. Métadonnées expérimentales structurées. Aucun DOI public ni enregistrement indexé. | DOI de version et page d’accueil. Décrire logiciel, dataset et résultats avec titre, créateurs, version, provenance, accès et liens vers les distributions. |
| Accessible, A1–A2 | Rejeu local et chemins documentés. Les artefacts privés restent locaux. | Tester la récupération HTTP anonyme des ressources autorisées, publier la politique d’accès et maintenir les métadonnées si un fichier est retiré. |
| Interoperable, I1–I3 | RDF N-Triples, JSON, JSONL, JSON Schema et empreintes. RDF encodé avec un vocabulaire local et des descripteurs pour conserver la forme lexicale. | Donner un URI résolvable au vocabulaire, un schéma et des liens explicites entre logiciel, protocole, corpus et résultats. |
| Reusable, R1 | Contrats, budgets, graines, dispositions et provenance disponibles localement. Licence projet et droits par distribution incomplets. | Fixer les droits et versions, documenter les prérequis, publier une démonstration et nommer un responsable de maintenance. |

Pour chaque dataset autorisé, préparer DCAT avec titre, description, créateurs, licence, source, schéma, distributions, types de fichier, tailles et empreintes. Relier la supervision aux entrées d’évaluation sans inclure les réponses dans les fichiers publics d’évaluation. Décrire le logiciel avec des métadonnées de citation, la révision source et la version du paquet. Associer DOI de version, révision et empreintes de l’inventaire. Tester l’accès depuis un environnement propre et une session extérieure. Nommer un mainteneur et documenter signalement des erreurs, corrections et maintien des métadonnées.

Aucun DOI n’a été réservé, aucune licence de projet n’a été choisie et aucun droit de redistribution n’a été accordé par cet audit. [Préparation de la diffusion](RELEASE-READINESS.md)
