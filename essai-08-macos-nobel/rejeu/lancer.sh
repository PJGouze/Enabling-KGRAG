#!/usr/bin/env bash
set -euo pipefail
export PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 LC_ALL=C

racine=$(git rev-parse --show-toplevel)
rapport="$racine/essai-08-macos-nobel"
sortie=${1:?"Indiquer un nouveau répertoire de sortie"}
commit=${2:-5563e16359e20a2da90bb6da8871eacf70cad1ba}
python=$(cd "$racine" && poetry env info --executable)
mkdir "$sortie"
sortie=$(cd "$sortie" && pwd)
travail=$(mktemp -d)
trap 'rm -rf -- "$travail"' EXIT
mkdir "$travail/archive"

git -C "$racine" archive "$commit" -- essai-02-queryfy-local/upstream/org.ttl \
  essai-04-template-kgqa essai-05-q2forge essai-06-q2forge-ontology essai-07-q2forge-diagnostic |
  tar -xf - -C "$travail/archive"
if [[ -n ${AUDIT_YAML_PATH:-} ]]; then
  export PYTHONPATH="$AUDIT_YAML_PATH"
else
  "$python" -m pip install --require-hashes --no-deps --only-binary=:all: \
    --target "$travail/yaml" -r "$rapport/rejeu/pyyaml-verrou.txt"
  export PYTHONPATH="$travail/yaml"
fi
cd "$travail/archive"
controle() {
  "$python" "$rapport/rejeu/controles.py" "$1" > "$sortie/$1.json"
}
controle kg
cp essai-04-template-kgqa/charles.{json,rq} .
"$python" essai-04-template-kgqa/rejouer.py charles.json
controle pilote
cp charles.{rq,dataset.json,resultat.json} "$sortie/"
controle reconstruction
cp essai-05-q2forge/org-jointure-negative.ttl "$sortie/"
"$python" -m unittest discover -s essai-05-q2forge -v > "$sortie/unittest-05.log" 2>&1
controle ontologies
controle qwen
"$python" -m unittest discover -s essai-06-q2forge-ontology -v > "$sortie/unittest-06.log" 2>&1
"$python" -m unittest discover -s essai-07-q2forge-diagnostic -v > "$sortie/unittest-07.log" 2>&1
cmp essai-06-q2forge-ontology/configurations/org-label.ttl \
  <(git -C "$racine" show "$commit:essai-06-q2forge-ontology/configurations/org-label.ttl")
