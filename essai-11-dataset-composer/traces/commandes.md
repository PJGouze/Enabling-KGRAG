# Commandes de rejeu

Depuis la racine du dépôt, avec Python 3.12.3, Poetry 2.5.2 et les entrées vérifiées dans le manifeste.

```bash
poetry install --with explorer
poetry run python essai-11-dataset-composer/rejouer.py --output /tmp/kgrag-essai-11
bash essai-11-dataset-composer/controles/historique.sh
poetry check --lock
poetry build --output /tmp/kgrag-essai-11-dist
```

Le rejeu historique accepte `AUDIT_YAML_PATH` pour la copie locale de PyYAML. Sans copie locale, le lanceur 08-A installe la roue indiquée dans son fichier verrouillé. Les exports archivés ont été produits à partir des entrées déjà présentes.

Le parcours Chrome utilise Playwright Python fourni séparément et un Chrome local dans `/Applications`. L’essai a utilisé la version Playwright 1.61.0, hors des dépendances du package.

```bash
PYTHONPATH=/chemin/vers/playwright poetry run python essai-11-dataset-composer/controles/browser.py
```

Ce parcours met à jour les captures, le plan téléchargé, son rejeu CLI et ses traces dans le dossier de l’essai. Le serveur écoute sur `127.0.0.1:8531` et est arrêté par le contrôle.

Le tutoriel Nobel et les commandes d’export RDF se trouvent dans le [guide de sampling](../../docs/sampling.md).
