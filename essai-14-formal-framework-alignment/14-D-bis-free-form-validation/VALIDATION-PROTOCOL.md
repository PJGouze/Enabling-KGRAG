# Validation et rejeu

Le générateur reçoit une projection des obligations sur les libellés autorisés. Cette projection transmet les rôles, la direction des relations, les types, les gardes et les variables partagées. Elle omet les IRI internes des termes, les preuves, les tuples et le statut de répondabilité. Les contraintes RDF explicites, par exemple un type de littéral, font partie du sens à préserver.

Le parseur par modèle reçoit uniquement la question. Il propose les colonnes ordonnées, paramètres, triples et gardes au format JSON. Le code résout les libellés via l'index public du snapshot, borne le fragment et reconstruit un contrat de type `Contract`. Il compare ensuite les signatures et, dans le fragment autorisé, cherche une équivalence conjonctive à l'aide de l'algorithme existant. L'égalité des réponses sur un snapshot n'intervient dans aucune de ces décisions. Un échec de génération JSON, une ambiguïté ou un dépassement du fragment produit une abstention.

Deux passages d'entailment comparent question et obligations, avec inversion de prémisse et hypothèse. Une approbation expérimentale exige les deux votes positifs, une équivalence formelle et l'absence de rejet par le mécanisme historique. La décision de référence continue d'exiger l'entailment contrôlé, la reconstruction formelle et les contrôles référentiels. Les sorties libres que l'ancien contrôle ne couvre pas restent en `undetermined` jusqu'à calibration et revue. La variante de projection « What are the values of … under these conditions » est reconnue en conservant toutes les obligations contrôlées.

| Série | Entailment contrôlé | Parseur contrôlé | Décision combinée |
|---|---|---|---|
| 11 cas adversariaux de 14-D | 2 acceptations, 8 rejets, 1 abstention | 2 identités, 5 différences, 4 abstentions | 2 acceptations, 9 rejets |
| 5 cas réservés de 14-D bis | 1 acceptation, 3 rejets, 1 abstention | 1 identité, 1 différence, 3 abstentions | 1 acceptation, 3 rejets, 1 abstention |

Le cas réservé valide en langue libre déclenche une abstention contrôlée. Les quatre tests d'adaptation vérifient les interfaces de modèle avec des réponses fixées par le test. La performance empirique des validateurs par modèle sera mesurée séparément sur les mêmes deux séries lorsque le serveur local répondra. Les traces distinguent les deux directions d'entailment, le résultat de comparaison formelle, le statut expérimental et le statut de référence. [Cas documentés](outputs/validator-cases.json)

## Replay from the repository root

```bash
study=essai-14-formal-framework-alignment/14-D-bis-free-form-validation
PYTHONPATH=src .venv/bin/python "$study/controles/test_free_form.py" -v
PYTHONPATH=src .venv/bin/python "$study/controles/experiment.py" --output /tmp/14d-bis-replay
PYTHONPATH=src .venv/bin/python "$study/controles/experiment.py" \
  --output /tmp/14d-bis-full --nobel-full /path/to/local/nobel.nt \
  --ollama http://127.0.0.1:11434 --validator gemma3:4b
```

The previous-control driver requires a compatible Poetry executable on PATH and `AUDIT_YAML_PATH` pointing to an existing PyYAML package directory. The local run used the existing Q2Forge backend environment for PyYAML and JSON Schema.

```bash
backend="$PWD/essai-05-q2forge/.venv-backend/lib/python3.12/site-packages"
AUDIT_YAML_PATH="$backend" PYTHONPATH="$PWD/src:$backend" \
  .venv/bin/python "$study/controles/replay.py"
```

The replay driver writes to this experiment's `outputs/`. It extracts historical sources into a temporary directory. When Streamlit is absent, a fallback runs the unchanged non-GUI test bodies after isolating their optional GUI import. The result summary accounts for skipped and failed tests separately.

## Annotation en aveugle

Distribuer uniquement le CSV à deux personnes indépendantes. Évaluer d'abord la naturalité et l'ambiguïté. Pour la fidélité sémantique, le coordinateur fournit les obligations anonymisées dans un second passage, en gardant cachés la provenance, le statut référentiel et les verdicts automatiques. Conserver les désaccords avant adjudication et maintenir la clé hors des feuilles remises aux annotateurs. Le CSV mélange formulations contrôlées et sorties libres archivées, y compris les cas indéterminés. Aucune annotation humaine n'a été réalisée. [Feuille](HUMAN-ANNOTATION.csv)
