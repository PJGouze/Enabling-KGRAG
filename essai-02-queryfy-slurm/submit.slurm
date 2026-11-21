#!/usr/bin/env bash
set -Eeuo pipefail

root="${SLURM_SUBMIT_DIR:?Lancer avec sbatch depuis le dossier de l’essai}"
job="${SLURM_JOB_ID:?Allocation Slurm requise}"
run="$root/runs/$job"
mkdir -p "$root/runs"
mkdir "$run"
cd "$run"
stage=initialisation
SECONDS=0
finish() {
    status=$?
    printf 'job=%s\nétape=%s\ncode=%s\ndurée_secondes=%s\n' \
        "$job" "$stage" "$status" "$SECONDS" > statut.txt
}
trap finish EXIT
printf '%s\n' "$job" > job-id.txt
hostname > noeud.txt
nvidia-smi > gpu.log
(cd "$root" && sha256sum -c org.sha256) > empreinte.log 2>&1
cp "$root/upstream/org.ttl" "$root/config-essai.yaml" .
sha256sum org.ttl >> empreinte.log
mkdir 04-enriched_with_gpt
python="${QUERYFY_PYTHON:-$root/.venv/bin/python}"
"$python" --version > python.txt
"$python" -m pip freeze > dependances.txt
if [[ -n "${QUERYFY_HF_CACHE:-}" ]]; then
    export HF_HUB_CACHE="$QUERYFY_HF_CACHE"
fi
printf 'HF_HOME=%s\nHF_HUB_CACHE=%s\n' \
    "${HF_HOME:-par défaut}" "${HF_HUB_CACHE:-par défaut}" > cache.txt
export PYTHONUNBUFFERED=1
stage=controle_fp4
"$python" "$root/diagnostic_fp4.py" > diagnostic-fp4.log 2>&1
stage=preparation_pipeline
"$python" "$root/preparer-pipeline.py" "$root/upstream/pipeline.py" pipeline.py
stage=pipeline
command=("$python" -u pipeline.py config-essai.yaml)
printf '%q ' "${command[@]}" > commande.txt
printf '\n' >> commande.txt
"${command[@]}" > pipeline.log 2>&1
stage=termine
