# -*- coding: utf-8 -*-
"""
Sapiens2-Pose weight conversion: fp32/fp16 -> int8 + convrot

Quantize the 2D linear layer weights in sapiens2_*.safetensors (ViT attn wq/wk/wv/proj, FFN w12/w3)
with comfy_kitchen TensorWiseINT8Layout(convrot=True) per channel; all other tensors
(norm / pos embed / patch_embed / decode_head conv / bias) stay half precision.

The output file can be loaded directly when precision = int8_convrot is selected in Sapiens2 Pose Loader.

Usage (run with the bundled ComfyUI python, CUDA required):
    python convert_int8_convrot.py ^
        --src  <inference_root>/weights/1b/sapiens2_1b_pose.safetensors ^
        --dst  <inference_root>/weights/1b/sapiens2_1b_pose.int8_convrot.safetensors

Common arguments:
    --groupsize 256       convrot group size (must stay 256; the node loads with 256)
    --keep-dtype fp16     output dtype of the tensors that are not quantized (fp16 / fp32)
    --device cuda         device used for quantization
    --dry-run             only report which layers would be quantized, write nothing
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

FORMAT_TAG = "sapiens2_int8_convrot"
FORMAT_VERSION = "1"
SCALE_SUFFIX = "_scale"


def _need(torch, comfy_kitchen):
    if not torch.cuda.is_available():
        raise SystemExit("CUDA device required for convrot quantization (TensorWiseINT8Layout has no CPU implementation)")


def pick_graph_inputs(name: str) -> bool:
    """Quantize 2D weights only; bias / norm / conv / positional encoding are left untouched"""
    return True


def convert(src: Path, dst: Path, groupsize: int, keep_dtype: str,
            device: str, dry_run: bool, verbose: bool) -> int:
    import torch
    from safetensors import safe_open
    from safetensors.torch import save_file
    from comfy_kitchen.tensor import TensorWiseINT8Layout as Layout

    target_dtype = torch.float16 if keep_dtype == "fp16" else torch.float32

    with safe_open(str(src), framework="pt", device="cpu") as f:
        keys = list(f.keys())
        src_meta = f.metadata() or {}
        tensors = {k: f.get_tensor(k) for k in keys}

    out = {}
    quantized, skipped, skipped_reason = [], [], {}
    t0 = time.time()
    total_src_bytes = 0
    total_out_bytes = 0

    for k, v in tensors.items():
        total_src_bytes += v.numel() * v.element_size()

        # Quantize 2D weights only, and K must be divisible by groupsize (grouped Hadamard in convrot)
        can_quant = (
            v.dim() == 2
            and v.is_floating_point()
            and v.shape[1] % groupsize == 0
            and v.shape[0] > 0
        )

        if can_quant:
            w = v.to(device=device, dtype=torch.float16).contiguous()
            q, params = Layout.quantize(
                w, per_channel=True, convrot=True, convrot_groupsize=groupsize)
            q = q.cpu().contiguous()
            scale = params.scale.float().cpu().contiguous()
            # Dequantization self-check: make sure the result round-trips, abort when the error is too large
            ref = w.float()
            deq = Layout.dequantize(q.to(device), params).float()
            rel = float((deq - ref).norm() / ref.norm())
            del w, params, deq, ref
            if rel > 0.2:
                raise SystemExit(f"{k} quantization error too large rel={rel:.4f}, aborted")
            out[k] = q
            out[k + SCALE_SUFFIX] = scale
            quantized.append((k, tuple(v.shape), rel))
            total_out_bytes += q.numel() + scale.numel() * 4
            if verbose:
                print(f"  [int8] {k} {tuple(v.shape)} rel={rel:.4f}", flush=True)
            continue

        # Non-quantized tensors
        if v.is_floating_point():
            out[k] = v.to(target_dtype).contiguous()
            total_out_bytes += out[k].numel() * out[k].element_size()
            if v.dim() == 2:
                skipped_reason[k] = f"K={v.shape[1]} not divisible by {groupsize}"
        else:
            out[k] = v.contiguous()
            total_out_bytes += out[k].numel() * out[k].element_size()
        skipped.append(k)

    dt = time.time() - t0
    print(f"source {src.name}: {len(tensors)} tensors / {total_src_bytes/1024**3:.2f} GB")
    print(f"quantized {len(quantized)} linear layers, kept {len(skipped)} tensors")
    if skipped_reason:
        print("skipped (shape does not satisfy the grouping requirement):")
        for k, why in skipped_reason.items():
            print(f"  - {k}: {why}")
    print(f"estimated output {total_out_bytes/1024**3:.2f} GB (source {total_src_bytes/1024**3:.2f} GB,"
          f" {total_out_bytes/max(total_src_bytes,1)*100:.0f}%), elapsed {dt:.1f}s")

    if dry_run:
        print("--dry-run: nothing written")
        return 0

    meta = dict(src_meta)
    meta.update({
        "format": FORMAT_TAG,
        "format_version": FORMAT_VERSION,
        "convrot": "true",
        "convrot_groupsize": str(groupsize),
        "quantized_layers": str(len(quantized)),
        "kept_dtype": keep_dtype,
        "source_file": src.name,
    })
    dst.parent.mkdir(parents=True, exist_ok=True)
    save_file(out, str(dst), metadata=meta)
    print(f"wrote {dst} ({dst.stat().st_size/1024**3:.2f} GB)")

    report = dst.with_suffix(".quant_report.json")
    report.write_text(json.dumps({
        "source": str(src),
        "target": str(dst),
        "groupsize": groupsize,
        "quantized": [{"name": n, "shape": list(s), "rel_err": r} for n, s, r in quantized],
        "kept": skipped,
        "skipped_reason": skipped_reason,
        "seconds": round(dt, 1),
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"quantization report: {report}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Sapiens2-Pose weights -> int8 + convrot")
    ap.add_argument("--src", required=True, help="source .safetensors")
    ap.add_argument("--dst", required=True, help="output .safetensors")
    ap.add_argument("--groupsize", type=int, default=256)
    ap.add_argument("--keep-dtype", choices=["fp16", "fp32"], default="fp16")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args(argv)

    src, dst = Path(a.src), Path(a.dst)
    if not src.is_file():
        raise SystemExit(f"source file not found: {src}")
    if src.resolve() == dst.resolve():
        raise SystemExit("--dst must differ from --src")

    import torch
    import comfy_kitchen  # noqa: F401  only used to confirm the environment is ready
    _need(torch, comfy_kitchen)
    if a.groupsize != 256:
        print(f"warning: the node loads with convrot_groupsize=256, you specified {a.groupsize}")
    return convert(src, dst, a.groupsize, a.keep_dtype, a.device, a.dry_run, a.verbose)


if __name__ == "__main__":
    sys.exit(main())
