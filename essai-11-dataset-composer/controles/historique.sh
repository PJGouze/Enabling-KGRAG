#!/bin/bash
set -euo pipefail
export PATH="$PWD/.venv/bin:$HOME/.local/share/enabling-kgrag/poetry/bin:$PATH"
tmp=$(mktemp -d)
if [[ -z ${AUDIT_YAML_PATH:-} && -f /tmp/enabling-kgrag-audit-yaml-path ]]; then
    export AUDIT_YAML_PATH="$(cat /tmp/enabling-kgrag-audit-yaml-path)"
fi
bash essai-08-macos-nobel/rejeu/lancer.sh "$tmp/rejeu"
for name in kg pilote reconstruction ontologies qwen; do
    cmp "$tmp/rejeu/$name.json" "essai-08-macos-nobel/rejeu/sorties/$name.json"
done
for suite in 05 06 07; do
    awk '/^Ran |^OK$/' "$tmp/rejeu/unittest-$suite.log"
done
for suite in essai-08-macos-nobel/{nobel,reconstruction-nobel} essai-09-pattern-extraction/{shexer,characteristic-sets,multicentres} tests; do
    python -m unittest discover -s "$suite" -v
done
