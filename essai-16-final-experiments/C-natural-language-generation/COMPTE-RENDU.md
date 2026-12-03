# Essai 16-C — Génération linguistique et validation

Le corpus de 16-C.0 a été repris sans reconstruction. Les 389 pointeurs et les empreintes référencées ont été vérifiés. **M0 compte 56 instances acceptées sur 67 et 112 formulations contrôlées distinctes**, dont 12 formulations pour les six instances multivariables. Les 11 blocages lexicaux restent dans les dénominateurs. [Résultats](resultats.json) · [Inventaire](preparation/CORPUS-INVENTORY.json)

Seize contrôles nouveaux complètent les 16 cas historiques. Les altérations couvrent notamment les échanges de rôles, les gardes RDF, le rattachement en langue libre et les négatifs multivariables. Le validateur historique rejette huit des neuf cas invalides nouveaux et s’abstient sur le dernier. Il s’abstient aussi sur une paraphrase valide et sur le cas à lecture ambiguë. [Entailment](ENTAILMENT-EVALUATION.md) · [Parsing](SEMANTIC-PARSING-EVALUATION.md)

Les entrées des trois méthodes libres sont prêtes et 56 contrats natifs ont été vérifiés côté évaluateur. **Ollama refuse la connexion locale.** M1–M3, les verdicts de modèle et l’effet de la reformulation restent non mesurés. Les contrôles d’interface passent sans appel de modèle. [Comparaison](MODEL-COMPARISON.md) · [Contrôles](outputs/boundary-tests.log)

Le pilote humain comprend 24 textes contrôlés, libres archivés et contrôles rédigés pour l’essai. La feuille masque les sources et les verdicts. Les deux annotations, l’accord et les temps réels restent à recueillir. [Feuille aveugle](HUMAN-ANNOTATION.csv) · [Protocole](GENERATION-SPECIFICATION.md)
