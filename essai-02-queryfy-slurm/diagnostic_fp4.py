"""Exercice réel du backend CUDA FP4 employé par Queryfy."""
import bitsandbytes as bnb
import torch

print(f"PyTorch={torch.__version__}, CUDA={torch.version.cuda}, bitsandbytes={bnb.__version__}")
assert torch.cuda.is_available(), "PyTorch ne voit aucun GPU CUDA dans l’allocation"
print(torch.cuda.get_device_properties(0))
layer = bnb.nn.Linear4bit(
    64, 32, bias=False, compute_dtype=torch.float16,
    compress_statistics=True, quant_type="fp4",
)
with torch.no_grad():
    layer.weight.fill_(0.125)
    layer = layer.to("cuda")
    assert layer.weight.dtype == torch.uint8 and layer.weight.quant_state is not None
    assert layer.weight.quant_state.state2 is not None
    output = layer(torch.ones(2, 64, device="cuda", dtype=torch.float16))
    torch.cuda.synchronize()
    torch.testing.assert_close(output, torch.full_like(output, 8.0))
print(f"Calcul FP4 CUDA réussi, résultat={output[0, 0].item()}")
