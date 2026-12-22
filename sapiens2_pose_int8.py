# -*- coding: utf-8 -*-
"""
Sapiens2-Pose int8 + convrot quantized weight loading

Load the <xxx>.int8_convrot.safetensors produced by convert_int8_convrot.py back into the official model:
  - 240 nn.Linear layers (ViT attn wq/wk/wv/proj + FFN w12/w3) are replaced by Int8ConvRotLinear,
    the weights stay in int8 and the forward pass uses comfy_kitchen.int8_linear (IMMA + online Hadamard rotation);
  - all other tensors (norm / pos embed / patch_embed / decode_head / bias) load as fp16 as usual.

VRAM: linear layer weights 2.90GB (fp16) -> 1.45GB (int8), the model size is roughly halved.
Speed: large FFN matrices (12288x1536) measure 2.7~3.1x, small matrices are about the same.

Note: the accuracy loss comes from weight rounding only, measured per-layer relative error ~1.1%.
"""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

FORMAT_TAG = "sapiens2_int8_convrot"
SCALE_SUFFIX = "_scale"
DEFAULT_GROUPSIZE = 256

_kitchen = None


def _ck():
    """Lazy import of comfy_kitchen (this module stays importable in CPU-only environments)"""
    global _kitchen
    if _kitchen is None:
        import comfy_kitchen as kitchen
        _kitchen = kitchen
    return _kitchen


def _layout():
    from comfy_kitchen.tensor import TensorWiseINT8Layout
    return TensorWiseINT8Layout


# ---------------------------------------------------------------------------
# Quantized linear layer
# ---------------------------------------------------------------------------
class Int8ConvRotLinear(nn.Module):
    """int8 weight layer that keeps the nn.Linear interface.

    Weights are stored as a torch.int8 buffer (per-output-channel scale); the forward pass
    calls the fused comfy_kitchen kernel on CUDA and dequantizes back to float on CPU,
    so the "model lives on CPU, moves to GPU for inference" usage is unaffected.
    """

    def __init__(self, weight_q: torch.Tensor, weight_scale: torch.Tensor,
                 bias: torch.Tensor | None = None, groupsize: int = DEFAULT_GROUPSIZE,
                 orig_dtype: torch.dtype = torch.float16):
        super().__init__()
        if weight_q.dtype != torch.int8:
            raise TypeError(f"weight_q must be int8, got {weight_q.dtype}")
        self.out_features, self.in_features = int(weight_q.shape[0]), int(weight_q.shape[1])
        self.groupsize = int(groupsize)
        self.orig_dtype = orig_dtype
        self.register_buffer("weight_q", weight_q.contiguous(), persistent=False)
        self.register_buffer("weight_scale", weight_scale.float().contiguous(), persistent=False)
        if bias is not None:
            self.register_buffer("bias", bias.contiguous(), persistent=False)
        else:
            self.bias = None
        self._deq_cache = None

    @property
    def weight(self) -> torch.Tensor:
        """Dequantized float weight view, used only for debugging and the CPU fallback path"""
        return self.dequantized()

    def dequantized(self) -> torch.Tensor:
        if self._deq_cache is None or self._deq_cache.device != self.weight_q.device:
            Layout = _layout()
            params = Layout.Params(
                scale=self.weight_scale.float(),
                orig_dtype=self.orig_dtype,
                convrot=True,
                convrot_groupsize=self.groupsize,
                is_weight=True,
                orig_shape=(self.out_features, self.in_features),
                transposed=False,
                tiled=False,
            )
            self._deq_cache = Layout.dequantize(self.weight_q, params).to(self.orig_dtype)
        return self._deq_cache

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if x.is_cuda:
            return _ck().int8_linear(
                x.contiguous(), self.weight_q, self.weight_scale, self.bias,
                x.dtype, convrot=True, convrot_groupsize=self.groupsize)
        return F.linear(x, self.dequantized().to(x.dtype), self.bias)

    def _apply(self, fn, recurse: bool = True):
        super()._apply(fn, recurse)
        # The fused kernel requires float32 scale; force it back after model .half()/.to()
        if self.weight_scale.dtype != torch.float32:
            self.weight_scale = self.weight_scale.float()
        self._deq_cache = None
        return self

    def extra_repr(self) -> str:
        return (f"in_features={self.in_features}, out_features={self.out_features}, "
                f"bias={self.bias is not None}, int8+convrot(g={self.groupsize})")


# ---------------------------------------------------------------------------
# File probing
# ---------------------------------------------------------------------------
def read_meta(path) -> dict:
    from safetensors import safe_open
    with safe_open(str(path), framework="pt", device="cpu") as f:
        return dict(f.metadata() or {})


def is_int8_convrot_file(path) -> bool:
    """Tell from the safetensors metadata whether this is a quantized checkpoint produced by this plugin"""
    try:
        return read_meta(path).get("format") == FORMAT_TAG
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def _set_submodule(model: nn.Module, dotted: str, mod: nn.Module) -> None:
    parent_name, _, child = dotted.rpartition(".")
    parent = model.get_submodule(parent_name) if parent_name else model
    setattr(parent, child, mod)


@torch.no_grad()
def load_int8_convrot(model: nn.Module, path, groupsize: int | None = DEFAULT_GROUPSIZE,
                      dtype: torch.dtype = torch.float16, verbose: bool = True):
    """Load quantized weights into an already built model (replaces Linear layers in place), returns the model itself.

    model must be an empty model created by init_model(config, checkpoint=None).
    """
    from safetensors import safe_open

    replaced, used = [], set()
    with safe_open(str(path), framework="pt", device="cpu") as f:
        meta = f.metadata() or {}
        if meta.get("format") != FORMAT_TAG:
            raise ValueError(f"{path} is not an int8_convrot quantized checkpoint"
                             f"（metadata.format={meta.get('format')}）")
        gs_file = int(meta.get("convrot_groupsize", DEFAULT_GROUPSIZE) or DEFAULT_GROUPSIZE)
        groupsize = groupsize or gs_file
        if groupsize != gs_file:
            raise ValueError(f"group size mismatch: file {gs_file} vs requested {groupsize}")

        all_keys = set(f.keys())
        quant_names = []
        for name, mod in list(model.named_modules()):
            if not isinstance(mod, nn.Linear):
                continue
            wk = name + ".weight"
            if wk in all_keys and (wk + SCALE_SUFFIX) in all_keys:
                quant_names.append(name)
                used.update({wk, wk + SCALE_SUFFIX})
                if name + ".bias" in all_keys:
                    used.add(name + ".bias")

        if not quant_names:
            raise ValueError(f"{path} contains no quantized weight matching any model Linear layer")

        for name in quant_names:
            wk = name + ".weight"
            q = f.get_tensor(wk)
            if q.dtype != torch.int8:
                raise TypeError(f"{wk} expects int8, got {q.dtype}")
            scale = f.get_tensor(wk + SCALE_SUFFIX).float()
            bias = f.get_tensor(name + ".bias").to(dtype) if name + ".bias" in all_keys else None
            layer = Int8ConvRotLinear(q, scale, bias, groupsize=groupsize, orig_dtype=dtype)
            _set_submodule(model, name, layer)
            replaced.append(name)

        # Remaining tensors: norm / positional embedding / convolution / non-quantized Linear
        rest = {}
        for k in all_keys - used:
            t = f.get_tensor(k)
            rest[k] = t.to(dtype) if t.is_floating_point() else t
        incompat = model.load_state_dict(rest, strict=False)

    if verbose:
        print(f"[Sapiens2Pose][int8] quantized {len(replaced)} linear layers, {len(rest)} other tensors loaded as {dtype}")
        if incompat.missing_keys:
            real = [k for k in incompat.missing_keys
                    if not k.endswith((".weight", SCALE_SUFFIX))]
            note = f", {len(real)} of them non-quantized keys: {real[:6]}" if real else " (all are weights of quantized layers)"
            print(f"[Sapiens2Pose][int8] missing {len(incompat.missing_keys)}{note}")
        if incompat.unexpected_keys:
            print(f"[Sapiens2Pose][int8] unexpected {len(incompat.unexpected_keys)}: "
                  f"{list(incompat.unexpected_keys)[:6]}")
    return model


def quantized_summary(model: nn.Module) -> str:
    """Quantization summary of the model, for logging"""
    q = [m for m in model.modules() if isinstance(m, Int8ConvRotLinear)]
    if not q:
        return "not quantized"
    nbytes = sum(m.weight_q.numel() + m.weight_scale.numel() * 4 for m in q)
    fbytes = sum(m.out_features * m.in_features * 2 for m in q)
    return (f"{len(q)} layers int8+convrot, weights {nbytes / 1024 ** 3:.2f}GB"
            f" ({nbytes / max(fbytes, 1) * 100:.0f}% of fp16)")
