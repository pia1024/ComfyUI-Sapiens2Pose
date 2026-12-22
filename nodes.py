# -*- coding: utf-8 -*-
"""Sapiens2-Pose -> OpenPose style ComfyUI nodes (2 nodes)"""
import numpy as np
import torch

import folder_paths

try:
    from . import sapiens2_pose_backend as backend
except ImportError:      # fallback when this folder is loaded as a top-level module
    import os as _os
    import sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    import sapiens2_pose_backend as backend


def _tensor_to_bgr(t):
    arr = (t.detach().cpu().numpy() * 255.0).round().clip(0, 255).astype(np.uint8)
    return arr[..., ::-1].copy()


def _rgb_to_tensor(arr):
    return torch.from_numpy(np.ascontiguousarray(arr.astype(np.float32) / 255.0)).unsqueeze(0)


def _options(items, fallback):
    return items if items else [fallback]


# ---------------------------------------------------------------------------
# 1. Weight loading
# ---------------------------------------------------------------------------
class Sapiens2PoseLoader:
    """Load the Sapiens2-Pose model and the DETR person detector"""

    @classmethod
    def INPUT_TYPES(cls):
        ckpts = _options(backend.list_checkpoints(), "(no checkpoint found)")
        dets = _options(backend.list_detectors(), "(no detector found)")
        return {
            "required": {
                "checkpoint": (ckpts, {"tooltip": "Sapiens2-Pose weights under ComfyUI/models/checkpoints"}),
                "detector": (dets, {"tooltip": "DETR detector: a single weight file under ComfyUI/models/checkpoints "
                                               "(the config ships with this node) or an HF folder under weights"}),
                "model_size": (["1b", "0.8b", "0.4b", "5b"], {"default": "1b",
                                "tooltip": "Must match the weights; decides which 308-keypoint config is used"}),
            },
            "optional": {
                "precision": (["fp16", "int8_convrot", "fp32"], {"default": "fp16",
                              "tooltip": "int8_convrot requires converted weights (tools/convert_int8_convrot.py); "
                                         "linear layer weights 2.90GB->1.45GB, large FFN matrices 2.7~3.1x faster. "
                                         "Enabled automatically for quantized weights, falls back when the file does not match"}),
                "device": (["cuda", "cpu"], {"default": "cuda"}),
                "detector_device": (["cpu", "cuda"], {"default": "cpu",
                                    "tooltip": "Running the detector on the GPU is faster but takes about 1.2GB extra VRAM"}),
                "flip_test": ("BOOLEAN", {"default": True, "tooltip": "Flip test: slightly better accuracy, about 2x the time"}),
                "bbox_thr": ("FLOAT", {"default": 0.3, "min": 0.0, "max": 1.0, "step": 0.05}),
                "nms_thr": ("FLOAT", {"default": 0.3, "min": 0.0, "max": 1.0, "step": 0.05}),
                "keep_on_gpu": ("BOOLEAN", {"default": False,
                                "tooltip": "Keep resident in VRAM (no per-run copy, but competes with SD models for 11GB)"}),
                "unload_comfy_models": ("BOOLEAN", {"default": True,
                                       "tooltip": "Unload models already loaded by ComfyUI before loading, to avoid OOM"}),
            },
        }

    RETURN_TYPES = ("SAPIENS2_POSE",)
    RETURN_NAMES = ("sapiens2_pose",)
    FUNCTION = "load"
    CATEGORY = "Sapiens2Pose"
    DESCRIPTION = "Load Sapiens2-Pose (Sociopticon-308) weights and the DETR person detector"

    def load(self, checkpoint, detector, model_size, precision="fp16", device="cuda",
             detector_device="cpu", flip_test=True, bbox_thr=0.3, nms_thr=0.3,
             keep_on_gpu=False, unload_comfy_models=True):
        if checkpoint.startswith("(") or detector.startswith("("):
            raise FileNotFoundError(
                "Sapiens2-Pose checkpoint not found. Put the .safetensors file under "
                f"{backend.checkpoints_hint()}, restart ComfyUI, then pick it in the dropdown "
                "(the DETR detector is selected from the same folder).")
        ckpt_path = backend.resolve_checkpoint(checkpoint)
        if not backend.looks_like_sapiens2(ckpt_path):
            raise ValueError(
                f"'{checkpoint}' is not a Sapiens2-Pose checkpoint (no backbone / decode_head found). "
                "The dropdown shares models/checkpoints with the native loader, "
                "please make sure you selected a Sapiens file.")
        rt = backend.get_runtime(
            ckpt_path, backend.resolve_detector(detector),
            model_size=model_size, precision=precision, device=device,
            detector_device=detector_device, flip_test=flip_test,
            keep_on_gpu=keep_on_gpu, unload_comfy_models=unload_comfy_models,
            bbox_thr=bbox_thr, nms_thr=nms_thr)
        return (rt,)


# ---------------------------------------------------------------------------
# 2. Keypoint extraction + skeleton drawing (merged node, output format switchable)
# ---------------------------------------------------------------------------
KPF_OPENPOSE = "openpose"
KPF_NATIVE = "native"


def _person_to_134(person):
    """OpenPose frame person -> the 134-keypoint layout expected by KeypointDraw"""
    body = np.asarray(person["pose_keypoints_2d"], dtype=np.float32).reshape(18, 3)
    foot = np.asarray(person.get("foot_keypoints_2d", [0.0] * 18), dtype=np.float32).reshape(6, 3)
    face = np.asarray(person["face_keypoints_2d"], dtype=np.float32).reshape(70, 3)[:68]
    rh = np.asarray(person["hand_right_keypoints_2d"], dtype=np.float32).reshape(21, 3)
    lh = np.asarray(person["hand_left_keypoints_2d"], dtype=np.float32).reshape(21, 3)

    kp = np.zeros((134, 2), dtype=np.float32)
    sc = np.zeros((134,), dtype=np.float32)
    for start, blk in ((0, body), (18, foot), (24, face), (92, rh), (113, lh)):
        n = blk.shape[0]
        kp[start:start + n] = blk[:, :2]
        sc[start:start + n] = blk[:, 2]
    return kp, sc


def _native_frames(instances, boxes, width, height, min_score, max_people):
    """Raw 308 keypoints (no OpenPose mapping), keeping the original model scores"""
    sel = instances[:max_people] if max_people else instances
    people = []
    for i, (kps, scores) in enumerate(sel):
        # Share the same filter rule with the OpenPose branch so both formats report the same people count
        body, _hl, _hr, _face, _foot = backend.build_openpose(kps, scores, min_score, True)
        if not any(p for p in body):
            continue
        pts = []
        for j in range(len(kps)):
            x, y = float(kps[j][0]), float(kps[j][1])
            s = float(scores[j]) if scores is not None and j < len(scores) else 0.0
            if x != x or y != y:            # NaN guard
                x, y = 0.0, 0.0
            if s != s:
                s = 0.0
            pts.append([round(x, 3), round(y, 3), round(s, 4)])
        person = {"person_id": [-1], "keypoints_308": pts}
        if boxes is not None and i < len(boxes):
            person["box"] = [round(float(v), 3) for v in np.asarray(boxes[i]).reshape(-1)]
        people.append(person)
    return [{"canvas_width": int(width), "canvas_height": int(height),
             "keypoint_format": KPF_NATIVE, "people": people}]


class Sapiens2PoseKeypoints:
    """Image -> keypoints (OpenPose frame or raw 308) + pose control image, in a single node"""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "sapiens2_pose": ("SAPIENS2_POSE",),
                "image": ("IMAGE",),
                "keypoint_format": ([KPF_OPENPOSE, KPF_NATIVE], {
                    "default": KPF_OPENPOSE,
                    "tooltip": "openpose = official POSE_KEYPOINT structure (18 body + 6 foot + 70 face + 21x2 hands), "
                               "plugs straight into KeypointDraw / PoseEditor; native = raw Sociopticon-308 indices, "
                               "people[].keypoints_308 is 308x[x,y,score] with original scores, no mapping, "
                               "cannot be fed into standard OpenPose nodes"}),
                "min_score": ("FLOAT", {"default": 0.30, "min": 0.0, "max": 1.0, "step": 0.01,
                              "tooltip": "308 points below this confidence are treated as hallucinated and dropped "
                                         "(out-of-frame parts often get fake 0.01~0.25 points); "
                                         "also used to decide whether a person is kept"}),
            },
            "optional": {
                "drop_bad_hands": ("BOOLEAN", {"default": True,
                                   "tooltip": "Drop a whole hand when its wrist centre is too far, suppressing left/right hand copy errors"}),
                "max_people": ("INT", {"default": 0, "min": 0, "max": 32, "step": 1,
                               "tooltip": "0 = keep every detected person"}),
                "draw": ("BOOLEAN", {"default": True,
                                     "tooltip": "When off only keypoints are produced; openpose / overlay return black images (same size as input)"}),
                "draw_body": ("BOOLEAN", {"default": True}),
                "draw_head": ("BOOLEAN", {"default": True}),
                "draw_hands": ("BOOLEAN", {"default": True}),
                "draw_face": ("BOOLEAN", {"default": True}),
                "draw_feet": ("BOOLEAN", {"default": True}),
                "stick_width": ("INT", {"default": 4, "min": 1, "max": 20, "step": 1}),
                "face_point_size": ("INT", {"default": 3, "min": 1, "max": 10, "step": 1}),
                "score_threshold": ("FLOAT", {"default": 0.30, "min": 0.0, "max": 1.0, "step": 0.01,
                                              "tooltip": "Drawing only: points below this score are not painted"}),
                "image_visibility": ("FLOAT", {"default": 0.75, "min": 0.0, "max": 1.0, "step": 0.05,
                                               "tooltip": "Visibility of the source image in overlay: 1 = full image, "
                                                          "0 = black background (same as openpose output), default 0.75. "
                                                          "Affects the background only, never the skeleton"}),
            },
        }

    RETURN_TYPES = ("POSE_KEYPOINT", "INT", "IMAGE", "IMAGE")
    RETURN_NAMES = ("keypoints", "people_count", "openpose", "overlay")
    FUNCTION = "run"
    CATEGORY = "Sapiens2Pose"
    DESCRIPTION = ("Sapiens2-Pose inference + skeleton drawing in one node; keypoint_format switches the output: "
                   "openpose (default, official frame structure) or native (raw 308 keypoints). "
                   "openpose returns a black-background control image (ready for ControlNet openpose), "
                   "overlay returns the source image composited with the skeleton")

    # -- inference + keypoint assembly per format ---------------------------
    def run(self, sapiens2_pose, image, keypoint_format=KPF_OPENPOSE, min_score=0.30,
            drop_bad_hands=True, max_people=0, draw=True, draw_body=True, draw_head=True,
            draw_hands=True, draw_face=True, draw_feet=True, stick_width=4,
            face_point_size=3, score_threshold=0.30, image_visibility=0.75):
        fmt = str(keypoint_format).strip().lower()
        if fmt not in (KPF_OPENPOSE, KPF_NATIVE):
            fmt = KPF_OPENPOSE

        op_frames, frames = [], []
        for i in range(image.shape[0]):
            bgr = _tensor_to_bgr(image[i])
            h, w = bgr.shape[:2]
            instances, boxes = sapiens2_pose.predict(bgr)
            op = backend.to_frames(instances, w, h, min_score=min_score,
                                   drop_bad_hands=drop_bad_hands, max_people=max_people)
            op_frames.extend(op)
            if fmt == KPF_NATIVE:
                frames.extend(_native_frames(instances, boxes, w, h, min_score, max_people))
            else:
                frames.extend(op)

        total = sum(len(f["people"]) for f in op_frames)
        print(f"[Sapiens2Pose] {image.shape[0]} image(s) -> {total} person(s) with keypoints ({fmt} format)")

        if draw:
            blacks, overlays = self._paint(op_frames, image, draw_body, draw_head, draw_hands,
                                           draw_face, draw_feet, stick_width,
                                           face_point_size, score_threshold, image_visibility)
        else:
            empty = torch.zeros_like(image[:1])
            blacks = overlays = empty

        return (frames, total, blacks, overlays)

    # -- drawing (always uses the OpenPose skeleton, so native format still renders) --
    def _paint(self, op_frames, image, draw_body, draw_head, draw_hands, draw_face,
               draw_feet, stick_width, face_point_size, score_threshold, image_visibility=0.75):
        from comfy_extras.pose.keypoint_draw import KeypointDraw

        alpha = float(np.clip(image_visibility, 0.0, 1.0))   # 1 = full image, 0 = black background
        drawer = KeypointDraw()
        blacks, overlays = [], []
        for idx, frame in enumerate(op_frames):
            w = int(frame["canvas_width"])
            h = int(frame["canvas_height"])
            canvas = np.zeros((h, w, 3), dtype=np.uint8)
            for person in frame.get("people", []):
                kp, sc = _person_to_134(person)
                canvas = drawer.draw_wholebody_keypoints(
                    canvas, kp, sc, threshold=score_threshold,
                    draw_body=bool(draw_body), draw_head=bool(draw_head),
                    draw_feet=bool(draw_feet), draw_face=bool(draw_face),
                    draw_hands=bool(draw_hands),
                    stick_width=int(stick_width), face_point_size=int(face_point_size))
            blacks.append(_rgb_to_tensor(canvas))

            base = image[min(idx, image.shape[0] - 1)]
            base_np = (base.detach().cpu().numpy() * 255.0).round().clip(0, 255).astype(np.uint8)
            if base_np.shape[:2] != (h, w):
                raise ValueError(
                    f"Source image size {base_np.shape[1]}x{base_np.shape[0]} does not match "
                    f"the keypoint canvas {w}x{h}")
            bg = base_np if alpha >= 1.0 else np.rint(base_np.astype(np.float32) * alpha).clip(0, 255).astype(np.uint8)
            mask = (canvas.any(axis=2))[..., None]
            overlays.append(_rgb_to_tensor(np.where(mask, canvas, bg)))

        return (torch.cat(blacks, dim=0), torch.cat(overlays, dim=0))


NODE_CLASS_MAPPINGS = {
    "Sapiens2PoseLoader": Sapiens2PoseLoader,
    "Sapiens2PoseKeypoints": Sapiens2PoseKeypoints,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "Sapiens2PoseLoader": "Sapiens2 Pose Loader",
    "Sapiens2PoseKeypoints": "Sapiens2 Pose Keypoints (Extract + Draw)",
}
