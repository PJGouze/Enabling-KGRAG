"""Verify installed models against a local Ollama origin without pulling weights."""
import json
from pathlib import Path
import sys
import time

from enabling_kgrag.verbalisation.backends import OllamaBackend

endpoint, output = sys.argv[1:]
result = {}
for name in ("gemma3:1b", "gemma3:4b", "llama3.2:latest"):
    started = time.monotonic()
    backend = OllamaBackend(name, endpoint=endpoint, max_tokens=8, temperature=0, timeout=90)
    try:
        info = backend.verify_local()
        raw = backend._request("/api/generate", {"model": name, "prompt": "Reply with one word: ready.",
                                                  "stream": False, "options": {"num_predict": 8, "seed": 14},
                                                  "keep_alive": 0})
    except (OSError, ValueError) as error:
        result[name] = {"status": "blocked", "reason": str(error)}
    else:
        result[name] = {"status": "executed", "model": info, "output": raw.get("response"),
                        "tokens": raw.get("eval_count")}
    result[name]["seconds"] = time.monotonic() - started
    print(name, result[name]["status"], flush=True)
Path(output).write_text(json.dumps(result, indent=2) + "\n")
