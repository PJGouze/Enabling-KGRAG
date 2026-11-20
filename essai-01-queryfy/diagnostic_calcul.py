"""Vérifie les appareils PyTorch sans télécharger de poids."""
import platform
import sys

import torch

print(f"Python {sys.version.split()[0]} ({platform.machine()})")
print(f"PyTorch {torch.__version__}")
print(f"CUDA compilé : {torch.backends.cuda.is_built()}")
print(f"CUDA disponible : {torch.cuda.is_available()}")
print(f"MPS compilé : {torch.backends.mps.is_built()}")
print(f"MPS disponible : {torch.backends.mps.is_available()}")
for device in ("cpu", "mps", "cuda"):
    try:
        result = (torch.tensor([1.0]).to(device) + 1).cpu().item()
    except (AssertionError, RuntimeError) as exc:
        print(f"{device} : {type(exc).__name__}: {exc}")
    else:
        print(f"{device} : calcul réussi, résultat={result}")
