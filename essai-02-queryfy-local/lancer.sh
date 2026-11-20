#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
root="$PWD"
mode="$1"
export QUERYFY_DEVICE="$2" QUERYFY_REVISION="$3"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export OMP_NUM_THREADS=4
case "$mode" in
    test) exec .venv/bin/python -u modele_local.py "$4" ;;
    pipeline)
        mkdir "outputs/$5"
        cp upstream/org.ttl "outputs/$5/org.ttl"
        cp "$4" "outputs/$5/config.yaml"
        cd "outputs/$5"
        printf 'QUERYFY_DEVICE=%s\nQUERYFY_REVISION=%s\n' "$QUERYFY_DEVICE" "$QUERYFY_REVISION" > execution.txt
        /usr/bin/time -p "$root/.venv/bin/python" -u "$root/${QUERYFY_PIPELINE:-pipeline.py}" config.yaml 2>&1 | tee pipeline.log
        ;;
esac
