#!/bin/bash
set -euo pipefail
artifact=$(cd "$(dirname "$0")/.." && pwd)
export OLLAMA_HOST=127.0.0.1:11439
export OLLAMA_NO_CLOUD=1
export OLLAMA_DEBUG=0
export OLLAMA_MAX_LOADED_MODELS=1
export OLLAMA_NUM_PARALLEL=1
export PYTHONDONTWRITEBYTECODE=1
export PYTHONHASHSEED=0
ollama serve > "$artifact/outputs/ollama-local-server.log" 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
for ((i=0;i<60;i++)); do
    if curl --silent --fail "http://$OLLAMA_HOST/api/tags" > "$artifact/outputs/ollama-tags.json"; then
        break
    fi
    if ! kill -0 "$server" 2>/dev/null; then
        exit 1
    fi
    sleep 1
done
"$@" 
