# Rejeu et vérifications

- L’installation a utilisé `python -m pip install shexer==2.7.3.1` dans le venv isolé, puis `pip freeze` et `pip check`. Les tags et les empreintes des distributions ont été consultés séparément.
- Les commandes d’extraction, de validation et de rendu sont dans le compte rendu. Les premiers essais ont identifié le défaut de l’API de profil et la nécessité d’un délai par candidat. Le rejeu borné a également corrigé la lecture des paramètres ORG en les prenant dans `charles.json`.
- Le rejeu historique a exécuté le script de 08-A dans un répertoire temporaire avec `AUDIT_YAML_PATH` sur PyYAML déjà installé, comparé les cinq résultats historiques, puis exécuté les suites unitaires Nobel 08-B et 08-C. Les cinq comptes sont consignés dans `historique.log`.
- Le contrôle ciblé des motivations a parcouru les objets de `nobel:motivation` sur les sujets explicitement typés `nobel:LaureateAward`. Les effectifs par langue figurent dans `diagnostic-litteraux.log`.
