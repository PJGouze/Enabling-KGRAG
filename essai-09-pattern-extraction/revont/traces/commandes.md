# Installation et rejeu local

Lancer depuis la racine Enabling-KGRAG. Les chemins sous /tmp peuvent être remplacés. Les clones, l’environnement Python et les poids sont extérieurs au dossier expérimental.

## Acquisition

```sh
d=essai-09-pattern-extraction/revont
git clone https://github.com/King-s-Knowledge-Graph-Lab/revont /tmp/09d-king
git -C /tmp/09d-king checkout --detach 711cb2237a839cfc053645d23046cdfdef1b19b8
git clone https://github.com/FiorelaCiroku/RevOnt /tmp/09d-author
git -C /tmp/09d-author checkout --detach 5be90678f3f2442d0a57342edb0e07cc21dd22fe
.venv/bin/python -m venv /tmp/09d-venv
/tmp/09d-venv/bin/pip install -r "$d/configurations/requirements-pilote.txt"

mkdir -p /tmp/09d-weights
revision=c81cbaf0ec96cc3623719e3d8b0f238da5456ca8
for f in config.json model.safetensors special_tokens_map.json spiece.model tokenizer_config.json; do
  curl -fLsS --retry 2 "https://huggingface.co/mrm8488/t5-base-finetuned-question-generation-ap/resolve/$revision/$f" -o "/tmp/09d-weights/$f" || break
done
(cd /tmp/09d-weights && LC_ALL=C shasum -a 256 -c "$OLDPWD/$d/configurations/t5.sha256")
```

Pour les contrôles MiniLM, utiliser la révision du cache `c9745ed1d9f207416be6d2e6f8de32d1f16199bf`. En l’absence de ce cache, acquérir la même révision en fichiers locaux.

```sh
/tmp/09d-venv/bin/huggingface-cli download sentence-transformers/all-MiniLM-L6-v2 \
  --revision c9745ed1d9f207416be6d2e6f8de32d1f16199bf \
  --include config.json model.safetensors tokenizer.json tokenizer_config.json special_tokens_map.json vocab.txt
```

## Rejeu hors ligne

```sh
d=essai-09-pattern-extraction/revont
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
py=/tmp/09d-venv/bin/python
minilm="$HOME/.cache/huggingface/hub/models--sentence-transformers--all-MiniLM-L6-v2/snapshots/c9745ed1d9f207416be6d2e6f8de32d1f16199bf"
"$py" "$d/adaptateur/preparer.py" /tmp/09d-king 2>"$d/traces/preparation.log"
"$py" "$d/adaptateur/generer.py" /tmp/09d-king /tmp/09d-weights >"$d/traces/generation.log" 2>&1
"$py" "$d/adaptateur/generer.py" /tmp/09d-king /tmp/09d-weights --sortie "$d/sorties/repetition.json" >"$d/traces/repetition.log" 2>&1
"$py" "$d/controles/verifier.py" /tmp/09d-king "$minilm" >"$d/traces/controles.log" 2>&1
"$py" "$d/controles/synthetiser.py"
```

Ces commandes régénèrent les artefacts de sortie et les timings. Les annotations restent celles des sorties archivées. Une divergence des sorties demande de les relire avant de réutiliser les verdicts.

## Rejeu des tests historiques

```sh
.venv/bin/python -m pip install --target /tmp/09d-audit-yaml --require-hashes \
  --no-deps --only-binary=:all: -r essai-08-macos-nobel/rejeu/pyyaml-verrou.txt
AUDIT_YAML_PATH=/tmp/09d-audit-yaml bash essai-11-dataset-composer/controles/historique.sh
```
