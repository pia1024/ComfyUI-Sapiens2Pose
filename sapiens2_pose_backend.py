# -*- coding: utf-8 -*-
"""
Sapiens2-Pose ComfyUI backend

Responsibilities:
  1. inject the Sapiens2-Pose inference project root into sys.path and load the official weights
  2. reuse the official DETR person detector + UDP heatmap decoding to obtain Sociopticon-308 keypoints (source-image pixel coordinates)
  3. map the 308 keypoints to the OpenPose layout: 18 body + 6 foot + 70 face + 21 left hand + 21 right hand
     (the mapping table comes from convert308_to_openpose.py, validated on a batch of 8 images)

Note: this module only runs inside the ComfyUI process and never writes to disk.
"""
import os
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import numpy as np

DEFAULT_PROJECT_ROOT = Path()  # optional legacy root; normally supplied through project_root()

_LOCK = threading.RLock()
_CACHE = {}          # key -> Runtime
_DETECTOR_KEY = {}   # id -> applied detector args, used to decide whether the official detector cache must be cleared
_INT8_MODULE = None  # int8 quantization module in the same folder (lazy import)


def int8_support():
    """Load the int8 quantization support module from this folder; returns None when missing (fp16/fp32 still work)"""
    global _INT8_MODULE
    if _INT8_MODULE is None:
        import importlib.util

        path = Path(__file__).with_name("sapiens2_pose_int8.py")
        if not path.is_file():
            return None
        spec = importlib.util.spec_from_file_location("sapiens2_pose_int8", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _INT8_MODULE = mod
    return _INT8_MODULE


def is_quantized_checkpoint(path) -> bool:
    mod = int8_support()
    return bool(mod and mod.is_int8_convrot_file(path))

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

VENDOR_ROOT = Path(__file__).with_name("vendor")  # official sapiens code shipped with this node


def project_root() -> Path:
    """Inference root, resolved in this order:
    1. SAPIENS2_POSE_ROOT environment variable
    2. DEFAULT_PROJECT_ROOT constant (legacy override)
    3. sapiens2_pose_root.txt next to this file (optional, local override for a full checkout)
    4. vendor/ shipped with this node (default; no external project needed)
    """
    env = os.environ.get("SAPIENS2_POSE_ROOT", "").strip()
    if env:
        return Path(env)
    if DEFAULT_PROJECT_ROOT.parts:
        return DEFAULT_PROJECT_ROOT
    cfg = Path(__file__).with_name("sapiens2_pose_root.txt")
    if cfg.is_file():
        try:
            for line in cfg.read_text(encoding="utf-8-sig").splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    return Path(line)
        except OSError:
            pass
    if (VENDOR_ROOT / "sapiens").is_dir():
        return VENDOR_ROOT
    return Path()


def ensure_import_paths(root: Path) -> None:
    """Inject the project root and the official vis folder into sys.path (same as sapiens2_pose.common.official_modules)"""
    for p in (str(root), str(root / "sapiens" / "pose" / "tools" / "vis")):
        if p not in sys.path:
            sys.path.insert(0, p)


def weights_root() -> Path:
    return project_root() / "weights"


CHECKPOINT_EXTS = (".safetensors", ".ckpt", ".pt", ".pth", ".bin")


def checkpoints_hint() -> str:
    """Error-message helper: list the checkpoints search folders ComfyUI currently uses"""
    try:
        import folder_paths

        paths = folder_paths.get_folder_paths("checkpoints")
        if paths:
            return " or ".join(str(p) for p in paths)
    except Exception:
        pass
    return "ComfyUI\\models\\checkpoints"


def list_checkpoints():
    """Same as the native ComfyUI loader: list model files under models/checkpoints (sub folders included).
    The scan is delegated to folder_paths, so extra folders in extra_model_paths.yaml also apply.
    """
    try:
        import folder_paths

        names = list(folder_paths.get_filename_list("checkpoints"))
    except Exception:
        names = []
    return [n for n in names if n.lower().endswith(CHECKPOINT_EXTS)]


DETECTOR_EXTS = (".safetensors", ".bin", ".pt", ".pth")


def _has_detr_config(d) -> bool:
    """Whether the folder contains a DETR config.json (the config part of an HF snapshot)"""
    return d.is_dir() and (d / "config.json").is_file()


def list_detectors():
    """DETR detector list: detr weight files under ComfyUI/models/checkpoints + HF folders under the project weights root"""
    out, seen = [], set()
    for name in list_checkpoints():
        if "detr" not in Path(name).stem.lower():
            continue
        if Path(name).suffix.lower() not in DETECTOR_EXTS:
            continue
        if name not in seen:
            out.append(name)
            seen.add(name)
    root = weights_root()
    if root.is_dir():
        for d in sorted(root.iterdir()):
            if _has_detr_config(d) and d.name not in seen:
                out.append(d.name)
                seen.add(d.name)
    return out


def resolve_checkpoint(name) -> Path:
    """Resolve a checkpoint: ComfyUI models/checkpoints rules first, then the legacy weights root"""
    p = Path(name)
    if p.is_absolute() and p.is_file():
        return p
    try:
        import folder_paths

        full = folder_paths.get_full_path("checkpoints", name)
        if full and Path(full).is_file():
            return Path(full)
    except Exception:
        pass
    legacy = weights_root() / name            # keeps old workflows using a relative weights\ path working
    if legacy.is_file():
        return legacy
    raise FileNotFoundError(
        f"Sapiens2-Pose checkpoint not found: {name} (expected under {checkpoints_hint()})")


def looks_like_sapiens2(path) -> bool:
    """Read the safetensors header only to tell whether this is a Sapiens2-Pose checkpoint; undecidable -> pass and let the loader raise"""
    try:
        from safetensors import safe_open

        with safe_open(str(path), framework="pt", device="cpu") as f:
            keys = list(f.keys())
    except Exception:
        return True
    has_backbone = any(k.startswith(("backbone.", "model.backbone.")) for k in keys)
    has_head = any("decode_head" in k for k in keys)
    return has_backbone and has_head


def resolve_detector(rel) -> Path:
    """Resolve the DETR detector: ComfyUI models/checkpoints first (weight file or folder), then the legacy weights folder"""
    p = Path(rel)
    if p.is_absolute():
        if p.is_dir() or p.is_file():
            return p
        raise FileNotFoundError(f"DETR detector not found: {p}")
    try:
        import folder_paths

        full = folder_paths.get_full_path("checkpoints", rel)
        if full and (Path(full).is_file() or Path(full).is_dir()):
            return Path(full)
    except Exception:
        pass
    legacy = weights_root() / rel
    if legacy.is_dir() or legacy.is_file():
        return legacy
    raise FileNotFoundError(
        f"DETR detector not found: {rel} (expected under {checkpoints_hint()}, "
        f"or inside a folder under {weights_root()})")


BUILTIN_CONFIGS = Path(__file__).parent / "configs"


def builtin_detr_config(stem: str = ""):
    """DETR config folder shipped with this node (configs/<name>/), so a single weight file is enough"""
    root = BUILTIN_CONFIGS
    if not root.is_dir():
        return None
    dirs = [d for d in sorted(root.iterdir()) if _has_detr_config(d)]
    if not dirs:
        return None
    s = (stem or "").lower()
    if s:
        for d in dirs:
            if d.name.lower() == s:
                return d
        for d in dirs:
            if d.name.lower() in s or s in d.name.lower():
                return d
    return dirs[0] if len(dirs) == 1 else None


def resolve_detector_config(rel):
    """Find the matching config.json folder for a single DETR weight file: same folder first, then the built-in configs"""
    p = Path(rel)
    if _has_detr_config(p):
        return p
    stem = p.stem
    for cand in (p.parent / stem, p.parent / f"{stem}-config", weights_root() / stem):
        if _has_detr_config(cand):
            return cand
    builtin = builtin_detr_config(stem)
    if builtin is not None:
        return builtin
    root = weights_root()
    if root.is_dir():
        for d in sorted(root.iterdir()):
            if _has_detr_config(d):
                return d
    return None


def _read_state_dict(path, torch):
    """Read a single weight file into a state_dict (safetensors / bin / pt are all supported)"""
    p = Path(path)
    if p.suffix.lower() == ".safetensors":
        from safetensors.torch import load_file

        return load_file(str(p), device="cpu")
    obj = torch.load(str(p), map_location="cpu")
    if isinstance(obj, dict):
        for key in ("state_dict", "model_state_dict"):
            sub = obj.get(key)
            if isinstance(sub, dict) and sub:
                return sub
    return obj


def _remap_detr_state(state, target_keys):
    """Align DETR state_dict keys exported by older transformers versions to the current one (only add keys missing in the target)"""
    import re

    out = {}
    for k, v in state.items():
        k2 = k
        if k2 not in target_keys:
            if k2.startswith("model.backbone.conv_encoder.model."):
                k2 = k2.replace("model.backbone.conv_encoder.model.", "model.backbone.model.", 1)
            if k2 not in target_keys and ".out_proj." in k2:
                k2 = k2.replace(".out_proj.", ".o_proj.")
            if k2 not in target_keys:
                k2 = re.sub(r"^(model\.(?:encoder|decoder)\.layers\.\d+)\.(fc1|fc2)\.",
                            r"\1.mlp.\2.", k2)
        if k2 not in out:
            out[k2] = v
    return out


def load_detr_from_file(weight_path, config_dir, torch, device=None):
    """Build DETR from a config folder and load the state_dict from a single weight file (avoids the fixed HF snapshot layout)"""
    from transformers import DetrConfig, DetrForObjectDetection, DetrImageProcessor

    weight_path, config_dir = Path(weight_path), Path(config_dir)
    state = _read_state_dict(weight_path, torch)
    if state and all(k.startswith("module.") for k in state):
        state = {k[len("module."):]: v for k, v in state.items()}
    model = DetrForObjectDetection(DetrConfig.from_pretrained(str(config_dir)))
    target_keys = set(model.state_dict().keys())
    state = _remap_detr_state(state, target_keys)
    missing, unexpected = model.load_state_dict(state, strict=False)
    if missing:
        raise RuntimeError(
            f"DETR weight {weight_path.name} does not match {config_dir.name}/config.json: "
            f"{len(missing)} entries missing (e.g. {list(missing)[:3]})")
    if unexpected:
        print(f"[Sapiens2Pose] DETR weight {weight_path.name} has {len(unexpected)} unexpected entries, ignored"
              f" (e.g. {list(unexpected)[:2]})")
    proc = DetrImageProcessor.from_pretrained(str(config_dir))
    model = model.eval()
    if device is not None:
        model = model.to(device)
    else:
        model = model.cpu()
    return proc, model


# ---------------------------------------------------------------------------
# 308 -> OpenPose mapping table (identical to the copy in convert308_to_openpose.py, do not edit separately)
# ---------------------------------------------------------------------------

COCO2GOL = {
    0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8,
    9: 62, 10: 41, 11: 9, 12: 10, 13: 11, 14: 12, 15: 13, 16: 14,
    17: 15, 18: 16, 19: 17, 20: 18, 21: 19, 22: 20,
}

# OpenPose BODY_18 point -> COCO index (None means the 308 neck point is used)
BODY18_FROM_COCO = [
    0, None, 6, 8, 10, 5, 7, 9, 12, 14, 16, 11, 13, 15, 2, 1, 4, 3,
]
NECK_GOL = 69

RIGHT_HAND_GOL = [
    41, 24, 23, 22, 21, 28, 27, 26, 25, 32, 31, 30, 29,
    36, 35, 34, 33, 40, 39, 38, 37,
]
LEFT_HAND_GOL = [
    62, 45, 44, 43, 42, 49, 48, 47, 46, 53, 52, 51, 50,
    57, 56, 55, 54, 61, 60, 59, 58,
]

# OpenPose 6 foot points: left big toe / left small toe / left heel, right big toe / right small toe / right heel
FOOT_GOL = [15, 16, 17, 18, 19, 20]

FACE_FIXED = {
    27: 71, 28: 73, 29: 74, 30: 75, 31: 178,          # nose bridge / nose tip
    32: 182, 33: 183, 34: 186, 35: 185,               # nostrils
    36: 121, 37: 122, 38: 120, 39: 161, 40: 163, 41: 162,   # right eye
    42: 97, 43: 98, 44: 96, 45: 144, 46: 146, 47: 145,      # left eye
    48: 188, 54: 189, 60: 204, 64: 205,               # mouth corners
}

BROW_R = [78, 81, 83, 84, 80]
BROW_L = [87, 90, 92, 93, 89]
LIP_OUTER_UPPER = [190, 192, 193, 194, 195, 196, 197, 198, 199]
LIP_OUTER_LOWER = [191, 200, 201, 202, 203]
LIP_INNER_UPPER = [206, 208, 209, 212, 213, 214, 215]
LIP_INNER_LOWER = [207, 210, 211, 216, 217, 218, 219]


def _xy(kps, scores, idx, min_score):
    if idx is None or idx < 0 or idx >= len(kps):
        return None
    x, y = float(kps[idx][0]), float(kps[idx][1])
    if not (x == x and y == y):
        return None
    if abs(x) < 1e-6 and abs(y) < 1e-6:
        return None
    s = float(scores[idx]) if scores is not None and idx < len(scores) else 1.0
    if s < min_score:
        return None
    return (x, y, s)


def _pick(pts, n):
    pts = [p for p in pts if p is not None]
    if not pts:
        return [None] * n
    if len(pts) >= n:
        return [pts[int(round(i * (len(pts) - 1) / (n - 1)))] if n > 1 else pts[0] for i in range(n)]
    return pts + [None] * (n - len(pts))


def _chain_by_x(kps, scores, idxs, ref_a, ref_b, min_score):
    pts = [p for p in (_xy(kps, scores, i, min_score) for i in idxs) if p is not None]
    if ref_a is None or ref_b is None or not pts:
        return sorted(pts, key=lambda p: p[0]), []
    x1, y1 = ref_a[0], ref_a[1]
    x2, y2 = ref_b[0], ref_b[1]
    if abs(x2 - x1) < 1e-6:
        return sorted(pts, key=lambda p: p[0]), []
    k = (y2 - y1) / (x2 - x1)
    upper, lower = [], []
    for p in pts:
        (upper if p[1] < y1 + k * (p[0] - x1) else lower).append(p)
    return sorted(upper, key=lambda p: p[0]), sorted(lower, key=lambda p: p[0])


def build_openpose(kps, scores, min_score=0.30, drop_bad_hands=True):
    """
    308 keypoints -> (body18, hand_left21, hand_right21, face70, foot6); unmatched points are None
    face 68/69 are filled with REye/LEye by official convention (body index 14/15), matching SDPose output.
    """
    body = []
    for ci in BODY18_FROM_COCO:
        body.append(_xy(kps, scores, NECK_GOL, min_score) if ci is None
                    else _xy(kps, scores, COCO2GOL[ci], min_score))

    hand_r = [_xy(kps, scores, i, min_score) for i in RIGHT_HAND_GOL]
    hand_l = [_xy(kps, scores, i, min_score) for i in LEFT_HAND_GOL]

    if drop_bad_hands:
        def _drop(hand, wrist, elbow):
            if not wrist or not elbow:
                return hand
            valid = [p for p in hand if p]
            if not valid:
                return hand
            cx = sum(p[0] for p in valid) / len(valid)
            cy = sum(p[1] for p in valid) / len(valid)
            fore = ((wrist[0] - elbow[0]) ** 2 + (wrist[1] - elbow[1]) ** 2) ** 0.5
            d = ((cx - wrist[0]) ** 2 + (cy - wrist[1]) ** 2) ** 0.5
            if fore > 1 and d > max(100.0, 2.0 * fore):
                return [None] * len(hand)   # drop the whole hand when the model duplicates one hand onto the other side
            return hand

        hand_r = _drop(hand_r, body[4], body[3])
        hand_l = _drop(hand_l, body[7], body[6])

    face = [None] * 70
    for opi, gi in FACE_FIXED.items():
        face[opi] = _xy(kps, scores, gi, min_score)

    brow_r = sorted([p for p in (_xy(kps, scores, i, min_score) for i in BROW_R) if p], key=lambda p: p[0])
    brow_l = sorted([p for p in (_xy(kps, scores, i, min_score) for i in BROW_L) if p], key=lambda p: p[0])
    for i, p in enumerate(_pick(brow_r, 5)):
        face[17 + i] = p
    for i, p in enumerate(_pick(brow_l, 5)):
        face[22 + i] = p

    cr, cl = face[48], face[54]
    up, lo = _chain_by_x(kps, scores, LIP_OUTER_UPPER, cr, cl, min_score)
    for i, p in enumerate(_pick(up, 5)):
        face[49 + i] = p
    for i, p in enumerate(_pick(lo[::-1], 5)):
        face[55 + i] = p

    cr, cl = face[60], face[64]
    up, lo = _chain_by_x(kps, scores, LIP_INNER_UPPER, cr, cl, min_score)
    for i, p in enumerate(_pick(up, 3)):
        face[61 + i] = p
    up2, lo2 = _chain_by_x(kps, scores, LIP_INNER_LOWER, cr, cl, min_score)
    for i, p in enumerate(_pick(lo2[::-1] if lo2 else lo, 3)):
        face[65 + i] = p

    # index 68/69 of the official face_keypoints_2d are body REye / LEye
    face[68] = body[14]
    face[69] = body[15]

    foot = [_xy(kps, scores, i, min_score) for i in FOOT_GOL]

    return body, hand_l, hand_r, face, foot


def _flat(pts, expect):
    out = []
    for i in range(expect):
        p = pts[i] if i < len(pts) else None
        out.extend([round(p[0], 3), round(p[1], 3), round(p[2], 4)] if p else [0.0, 0.0, 0.0])
    return out


def to_frames(instances, width, height, min_score=0.30, drop_bad_hands=True, max_people=0):
    """instances: [(kps, scores)] -> list of OpenPose frames (official POSE_KEYPOINT structure)"""
    people = []
    for kps, scores in instances[:max_people] if max_people else instances:
        body, hl, hr, face, foot = build_openpose(kps, scores, min_score, drop_bad_hands)
        if not any(p for p in body):
            continue
        people.append({
            "person_id": [-1],
            "pose_keypoints_2d": _flat(body, 18),
            "foot_keypoints_2d": _flat(foot, 6),
            "face_keypoints_2d": _flat(face, 70),
            "hand_right_keypoints_2d": _flat(hr, 21),
            "hand_left_keypoints_2d": _flat(hl, 21),
        })
    return [{"canvas_width": int(width), "canvas_height": int(height), "people": people}]


# ---------------------------------------------------------------------------
# Inference runtime
# ---------------------------------------------------------------------------

class Runtime:
    """Load once, infer many times; the model stays on CPU and is moved to the GPU per run to spare ComfyUI VRAM."""

    def __init__(self, checkpoint, detector, model_size="1b", precision="fp16",
                 device="cuda", detector_device="cpu", flip_test=True, keep_on_gpu=False,
                 unload_comfy_models=True, bbox_thr=0.3, nms_thr=0.3):
        import torch

        root = project_root()
        if not root.parts:
            raise RuntimeError(
                f"vendored Sapiens2-Pose code is missing: expected the official 'sapiens' package under "
                f"{VENDOR_ROOT}\\sapiens. Reinstall / re-clone this node, or point SAPIENS2_POSE_ROOT at a full "
                f"sapiens2-pose-inference checkout."
            )
        ensure_import_paths(root)

        from sapiens.pose.models import init_model
        from sapiens2_pose.common import PoseAdapter, config_path
        import vis_pose

        self.torch = torch
        self.vis_pose = vis_pose
        self.device = torch.device(device if (device == "cpu" or torch.cuda.is_available()) else "cpu")
        self.detector_device = detector_device
        self.keep_on_gpu = keep_on_gpu
        self.bbox_thr = float(bbox_thr)
        self.nms_thr = float(nms_thr)
        self.checkpoint = str(checkpoint)
        self.detector = str(detector)
        self.model_size = model_size
        self._on_gpu = False

        if unload_comfy_models:
            try:
                import comfy.model_management as mm
                mm.unload_all_models()
                mm.soft_empty_cache()
            except Exception:
                pass

        args = SimpleNamespace(model_size=model_size, no_flip=not flip_test)
        quantized = is_quantized_checkpoint(checkpoint)
        if precision == "int8_convrot" and not quantized:
            print(f"[Sapiens2Pose] {Path(checkpoint).name} is not an int8_convrot quantized checkpoint,"
                  f" falling back to fp16 (convert it with tools/convert_int8_convrot.py first)")
            precision = "fp16"
        if quantized and precision != "int8_convrot":
            print(f"[Sapiens2Pose] quantized checkpoint detected, int8_convrot enabled automatically (precision={precision} ignored)")
            precision = "int8_convrot"

        if precision == "int8_convrot":
            q8 = int8_support()
            if q8 is None:
                raise RuntimeError("sapiens2_pose_int8.py is missing, cannot load the quantized checkpoint")
            model = init_model(config_path(args), None, device="cpu")
            model = q8.load_int8_convrot(model, Path(checkpoint), groupsize=256,
                                         dtype=torch.float16)
            self.quant_summary = q8.quantized_summary(model)
        else:
            model = init_model(config_path(args), Path(checkpoint), device="cpu")
            self.quant_summary = ""
        model = model.eval().requires_grad_(False)
        model = model.float() if precision == "fp32" else model.half()
        self.precision = precision
        self.model = model
        self.adapter = PoseAdapter(args, self._forward)

        # The official detector is a module-level cache; clear it when the args change so no stale detector is reused
        sig = (self.detector, self.detector_device, self.bbox_thr, self.nms_thr)
        if _DETECTOR_KEY.get("vis") != sig:
            vis_pose._detector_cache.clear()
            _DETECTOR_KEY["vis"] = sig

        # When detector points to a single weight file (ComfyUI/models/checkpoints/*.safetensors),
        # build the model from the paired or built-in config folder and pre-fill the official cache,
        # then the official _get_detector no longer looks for the fixed HF snapshot layout
        det_path = Path(self.detector)
        self.detector_config = None
        if det_path.is_file():
            cfg_dir = resolve_detector_config(det_path)
            if cfg_dir is None:
                raise FileNotFoundError(
                    f"DETR detector {det_path.name} has no config.json: "
                    f"put it under {det_path.parent / det_path.stem}\\ "
                    f"or keep the config shipped with this node under configs\\")
            proc, det_model = load_detr_from_file(
                det_path, cfg_dir, torch, torch.device(self.detector_device))
            vis_pose._detector_cache["proc"] = proc
            vis_pose._detector_cache["model"] = det_model
            self.detector_config = str(cfg_dir)
            origin = "built-in" if BUILTIN_CONFIGS in cfg_dir.parents or cfg_dir.parent == BUILTIN_CONFIGS else "external"
            print(f"[Sapiens2Pose] DETR {det_path.name}: weight {det_path}, "
                  f"config {cfg_dir}（{origin}）")

        extra = f"，{self.quant_summary}" if self.quant_summary else ""
        print(f"[Sapiens2Pose] loaded {Path(checkpoint).name} ({model_size}, {precision}) "
              f"device={self.device.type}{extra}")

    # -- device scheduling --------------------------------------------------
    def _move_to_gpu(self):
        if self.device.type == "cuda" and not self._on_gpu:
            self.model.to(self.device)
            self._on_gpu = True

    def _release(self):
        if self.device.type == "cuda" and self._on_gpu and not self.keep_on_gpu:
            self.model.to("cpu")
            self._on_gpu = False
            self.torch.cuda.empty_cache()
            try:
                import comfy.model_management as mm
                mm.soft_empty_cache()
            except Exception:
                pass

    def _forward(self, inputs):
        self._move_to_gpu()
        dtype = self.torch.float16 if next(self.model.parameters()).dtype == self.torch.float16 else self.torch.float32
        with self.torch.inference_mode():
            return self.model(inputs.to(device=self.device, dtype=dtype).contiguous())

    # -- inference ----------------------------------------------------------
    def predict(self, image_bgr):
        """BGR uint8 -> [(keypoints308 (308,2), scores308 (308,))]"""
        det_args = SimpleNamespace(device=self.detector_device,
                                   det_checkpoint=self.detector,
                                   bbox_thr=self.bbox_thr,
                                   nms_thr=self.nms_thr)
        self._move_to_gpu()
        try:
            with self.torch.inference_mode():
                points, scores, boxes = self.vis_pose.process_one_image(det_args, image_bgr, self.adapter)
        finally:
            self._release()
        return [(np.asarray(p), np.asarray(s)) for p, s in zip(points, scores)], np.asarray(boxes)


def get_runtime(checkpoint, detector, model_size="1b", precision="fp16", device="cuda",
                detector_device="cpu", flip_test=True, keep_on_gpu=False,
                unload_comfy_models=True, bbox_thr=0.3, nms_thr=0.3):
    key = (str(checkpoint), str(detector), model_size, precision, str(device),
           detector_device, bool(flip_test), bool(keep_on_gpu), float(bbox_thr), float(nms_thr))
    with _LOCK:
        rt = _CACHE.get(key)
        if rt is None:
            for old in _CACHE.values():
                try:
                    old.model.to("cpu")
                except Exception:
                    pass
            _CACHE.clear()
            rt = Runtime(checkpoint, detector, model_size, precision, device, detector_device,
                         flip_test, keep_on_gpu, unload_comfy_models, bbox_thr, nms_thr)
            _CACHE[key] = rt
        return rt
