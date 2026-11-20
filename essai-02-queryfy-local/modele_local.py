"""Charge une seule fois un modèle hors ligne et le place sur MPS ou CPU."""
import os
from functools import lru_cache

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


@lru_cache(maxsize=1)
def load_model(checkpoint):
    device = os.environ.get("QUERYFY_DEVICE", "mps")
    if device not in {"mps", "cpu"}:
        raise ValueError(f"Backend local inconnu: {device}")
    if device == "mps" and not torch.backends.mps.is_available():
        raise RuntimeError("PyTorch ne peut pas accéder à MPS dans ce processus.")
    dtype = torch.float16 if device == "mps" else torch.float32
    revision = os.environ.get("QUERYFY_REVISION")
    options = {"local_files_only": True, "revision": revision}
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, **options)
    model = AutoModelForCausalLM.from_pretrained(
        checkpoint, torch_dtype=dtype, attn_implementation="eager", **options
    ).eval().to(device)
    print(f"Modèle={checkpoint}, révision={revision}, appareil={model.device}, précision={model.dtype}", flush=True)
    return model, tokenizer


if __name__ == "__main__":
    import sys

    model, tokenizer = load_model(sys.argv[1])
    inputs = tokenizer.apply_chat_template(
        [{"role": "user", "content": "Reply with one word: what is the capital of France?"}],
        tokenize=True, add_generation_prompt=True, return_tensors="pt",
    ).to(model.device)
    output = model.generate(
        inputs, attention_mask=torch.ones_like(inputs), do_sample=False, max_new_tokens=8,
    )
    print("Génération courte:", tokenizer.decode(output[0, inputs.shape[1]:], skip_special_tokens=True))
