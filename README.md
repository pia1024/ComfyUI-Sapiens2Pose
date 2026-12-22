# ComfyUI-Sapiens2Pose

**English** | [简体中文](README.zh-CN.md)

**Version 1.0.0**

Changes: [CHANGELOG.md](CHANGELOG.md) · Dependencies: [requirements.txt](requirements.txt)

> **Unofficial wrapper.** This is a community ComfyUI node package for Meta's Sapiens2-Pose model. It is not
> affiliated with, endorsed by, or supported by Meta. Third-party code and model licenses are documented in
> `vendor/THIRD_PARTY_NOTICES.md`; the Sapiens2 weights are released under a **non-commercial** license.

Wraps [Sapiens2-Pose](https://github.com/facebookresearch/sapiens2) (Sociopticon-308 keypoint format) into ComfyUI
nodes that output OpenPose-style keypoints plus a black-background pose control image, ready to drive ControlNet
(openpose).

The official model code is vendored under `vendor/sapiens/`, so cloning this repository is enough — no separate
inference code tree to check out and no absolute path to configure. Only the weights are not bundled: place them under
`ComfyUI\models\checkpoints` and select them from the node dropdowns.

The interface and data format follow the official `SDPoseKeypointExtractor` / `SDPoseDrawKeypoints` nodes:
`POSE_KEYPOINT` is a list of OpenPose frames shaped `{canvas_width, canvas_height, people[]}`, where each person
carries `pose_keypoints_2d(18) / foot_keypoints_2d(6) / face_keypoints_2d(70) / hand_right_keypoints_2d(21) /
hand_left_keypoints_2d(21)`, all flat `[x, y, score]` arrays in absolute pixel coordinates. The output can therefore
**be swapped with the official SDPose drawing nodes**.

## Nodes

| Node | Inputs | Outputs | Notes |
|---|---|---|---|
| `Sapiens2 Pose Loader` | checkpoint, detector, model size (`1b` / `0.8b` / `0.4b` / `5b`), precision; optional `device`, `detector_device`, `flip_test`, `bbox_thr`, `nms_thr`, `keep_on_gpu`, `unload_comfy_models` | `SAPIENS2_POSE` | Loads the `.safetensors` weights and the DETR detector; supports int8_convrot quantized weights; a given parameter set is loaded only once |
| `Sapiens2 Pose Keypoints (Extract + Draw)` | `SAPIENS2_POSE` + `IMAGE` | `keypoints`, `people_count`, `skeleton` (black background, follows `keypoint_format`), `overlay` (skeleton on the source image) | Inference, format switching and skeleton drawing in a single node |

Category: `Sapiens2Pose`.

> The former `Sapiens2 Pose Keypoint Extractor` and `Sapiens2 Pose Draw Keypoints (OpenPose)` nodes have been merged
> into the node above. Old workflows will show them as missing nodes; add one
> `Sapiens2 Pose Keypoints (Extract + Draw)` in their place.

## Recommended wiring

![Node wiring](node_wiring.jpg)

The screenshot above is the baseline wiring - every example in this README assumes these nodes connected this way, and
it is the fastest way to confirm the install works. `Sapiens2 Pose Loader` supplies `sapiens2_pose` and `Load Image`
supplies `image`; both feed `Sapiens2 Pose Keypoints (Extract + Draw)`, whose outputs go to `overlay` -> `Save Image`
(the composited result that is usually archived), `skeleton` -> `Preview Image` (or straight to ControlNet openpose when
`keypoint_format` is `openpose`), and `keypoints` -> only nodes that consume the OpenPose `pose_keypoint` format.
`people_count` is informational and left unconnected.

```
Sapiens2 Pose Loader ─┐
Load Image ───────────┴─→ Sapiens2 Pose Keypoints (Extract + Draw) ─┬─→ overlay   ─→ Save Image
                                                                     ├─→ skeleton  ─→ Preview Image / ControlNet (openpose mode)
                                                                     └─→ keypoints ─→ downstream OpenPose nodes (openpose format only)
```

This baseline is also shipped as `workflows/ComfyUI-Sapiens2Pose.json` - open it with *Workflow -> Open* (or drag it onto
the canvas) to get the same wiring without doing it by hand (the bundled workflow has five nodes: it adds a
`Preview Image` on `skeleton`). Sample renders named `workflows\ComfyUI-Sapiens2Pose_*.png` may sit next to it in a
working checkout, but `workflows/*.png` is git-ignored, so a fresh clone contains only the `.json`.

## Keypoint format switch (`keypoint_format`)

| Value | `keypoints` structure | Use case |
|---|---|---|
| `openpose` (default) | Official `POSE_KEYPOINT`: `{canvas_width, canvas_height, people[]}`, 18 body + 6 foot + 70 face + 21x2 hand points per person | Plugs directly into the official `KeypointDraw`, PoseEditor and ControlNet openpose style nodes |
| `native` | Same top-level structure, but each frame also carries `keypoint_format="native"` and each person only has `person_id` / `keypoints_308` (308 x `[x, y, score]`) / `box` (detection box) | Needed when you want raw Sociopticon-308 indices and unmodified model scores; scores are not filtered, `min_score` only decides whether a person is kept |

- In `native` mode `keypoints` **cannot** be fed into standard OpenPose drawing nodes (different structure). The
  `skeleton` and `overlay` images both follow the switch: `openpose` draws the OpenPose 134-point skeleton with
  `KeypointDraw`, `native` draws the 308-point goliath skeleton bundled in `pose_skeleton308.py` (65 upstream links over
  0..62, remaining points painted as dots). `overlay` is that same skeleton composited on the source image.
- Disabling `draw` (on by default) emits keypoints only; `skeleton` and `overlay` both become a black frame of the input
  size (a single frame, even when the input is a batch), which is handy for downstream placeholders.

## Differences vs the official SDPose nodes

| Item | Official SDPose | These nodes |
|---|---|---|
| Keypoint source | Dedicated SDPose model, 134 point layout | Sapiens2-Pose 308 points (DETR detection + UDP heatmap decoding) |
| Output format | OpenPose frame | Identical by default, plus an optional `native` (raw 308) mode |
| Hand confidence | Taken directly from the heatmap | Reuses the mapped point confidence, plus the `drop_bad_hands` geometric guard |
| Foot points | 6 points | 6 points (big toe / small toe / heel from the 308 layout) |

The 308 -> OpenPose mapping is not computed at runtime: `COCO2GOL`, `RIGHT_HAND_GOL`, `LEFT_HAND_GOL` and `FOOT_GOL` in
`sapiens2_pose_backend.py` are a hard-coded copy of `coco_wholebody_to_goliath_mapping` and of the matching hand / foot
subsets from `vendor/sapiens/pose/configs/_base_/keypoints308.py` (validated against a batch of 8 images); no mapping was
reinvented here.

## Key parameters

- `min_score` (default 0.30): 308 points below this confidence are treated as hallucinated and dropped. Parts outside
  the frame typically get fake 0.01~0.25 scores.
- `drop_bad_hands` (default on): drops a whole hand when its centre is more than "2x forearm length and >100px" away
  from the wrist, suppressing the error where one hand is duplicated onto both sides.
- `image_visibility` (default 0.75): visibility of the source image in `overlay`. `1` = the image as-is (identical to
  the old overlay), `0` = black background (matching the `skeleton` output), intermediate values fade linearly. Only
  the background is affected; skeleton pixels are identical for any value.
- `flip_test` (default on): flip test, slightly better accuracy at roughly 2x the runtime.
- `precision` (`fp16` / `int8_convrot` / `fp32`): `int8_convrot` requires converted quantized weights (see below).
  It is enabled automatically when a quantized checkpoint is selected.
- `keep_on_gpu` (default off): by default the model is moved back to system memory after each run so it does not
  compete with SD models for 11GB of VRAM.
- `unload_comfy_models` (default on): unload models already loaded by ComfyUI before loading, to avoid OOM.
- `device` (`cuda` default) / `detector_device` (`cpu` default): where the pose model and the DETR detector run. `device`
  falls back to `cpu` silently when CUDA is unavailable; keeping the detector on `cpu` stops it from competing with the
  pose model for VRAM.
- `bbox_thr` / `nms_thr` (default 0.30): DETR person-box score threshold and NMS IoU threshold; raise them to suppress
  spurious people in crowded scenes, lower them for small or partially visible people.
- `max_people` (default 0 = no limit, max 32): number of people kept per image after detection.
- `draw` / `draw_body` / `draw_head` / `draw_hands` / `draw_face` / `draw_feet` (all on): part-level control over what
  gets painted on `skeleton` and `overlay`.
- `stick_width` (default 4) / `face_point_size` (default 3): limb stroke width, and radius of face / detail dots.
- `score_threshold` (default 0.30): drawing-only filter, `keypoints` output is never affected. In `openpose` mode it is
  handed to `KeypointDraw` as the opacity threshold, in `native` mode points below it are skipped entirely.

## Weights and paths
In the snippets below, `<ComfyUI>` stands for your ComfyUI install root (the folder that contains `custom_nodes`).


### Download

> **Put both model files into `ComfyUI\models\checkpoints\`.** Do not create `models\detection`,
> `models\sapiens2` or similar folders: the `checkpoint` and `detector` dropdowns scan
> `folder_paths.get_filename_list("checkpoints")`, so files in other folders simply do not show up.

The quantized main weights and the DETR detector live in the same HF repo
(`pia1024/sapiens2_1b_pose_int8_convrot`):

| File | Link | Size |
|---|---|---|
| `sapiens2_1b_pose_int8_convrot.safetensors` | https://huggingface.co/pia1024/sapiens2_1b_pose_int8_convrot/blob/main/sapiens2_1b_pose_int8_convrot.safetensors | 1.48 GB |
| `detr-resnet-101-dc5.safetensors` | https://huggingface.co/pia1024/sapiens2_1b_pose_int8_convrot/blob/main/detr-resnet-101-dc5.safetensors | 231 MB |
| Repository tree (all files) | https://huggingface.co/pia1024/sapiens2_1b_pose_int8_convrot/tree/main | — |

In mainland China you can replace the domain with `hf-mirror.com`; download straight into the ComfyUI model folder:

```powershell
$dst = "<ComfyUI>\ComfyUI\models\checkpoints"
$base = "https://hf-mirror.com/pia1024/sapiens2_1b_pose_int8_convrot/resolve/main"
curl.exe -L -o "$dst\sapiens2_1b_pose_int8_convrot.safetensors" "$base/sapiens2_1b_pose_int8_convrot.safetensors"
curl.exe -L -o "$dst\detr-resnet-101-dc5.safetensors"            "$base/detr-resnet-101-dc5.safetensors"
```

The original fp16 weights (5.66 GB) come from the official Sapiens2 release
(https://huggingface.co/facebook/sapiens2-pose-1b/tree/main); the quantized build does not need them. If you want
`precision = fp16`, download `sapiens2_1b_pose.safetensors` from that repo, keep the file name and put it in
`ComfyUI\models\checkpoints\`.
`tools/convert_int8_convrot.py` is only for converting fp16 to int8_convrot yourself, so downloading the quantized file
above skips that step.

| What | Where | Notes |
|---|---|---|
| Main weights | `ComfyUI\models\checkpoints\` | Same source as the native Load Checkpoint node (`folder_paths`); sub folders and `extra_model_paths.yaml` apply |
| DETR detector (recommended) | `ComfyUI\models\checkpoints\detr-resnet-101-dc5.safetensors` | A single weight file is enough; `config.json` / `preprocessor_config.json` ship in `configs\detr-resnet-101-dc5\` |
| DETR detector (compatible) | `<inference root>\weights\detr-resnet-101-dc5\` | Legacy HF snapshot folder; takes precedence over the built-in config when present |

```
ComfyUI\models\checkpoints\sapiens2_1b_pose_int8_convrot.safetensors   # 1.48 GB, quantized
ComfyUI\models\checkpoints\sapiens2_1b_pose.safetensors                 # 5.66 GB, original fp16
ComfyUI\models\checkpoints\detr-resnet-101-dc5.safetensors              # DETR detector, 231 MB, single file
```

The checkpoint dropdown lists every model under `models\checkpoints` (`.safetensors/.ckpt/.pt/.pth/.bin`); the entry
name is the relative file name, and new files appear after restarting ComfyUI or refreshing the node definitions.

### Inference code location (bundled, nothing to configure)

The official model code ships inside this node: `vendor/sapiens/` (upstream source) plus `vendor/sapiens2_pose/common.py`
(the thin `PoseAdapter` glue). A plain `git clone` therefore works out of the box — there is no separate inference
code tree to clone and no absolute path to write down. `project_root()` resolves in this order:

1. environment variable `SAPIENS2_POSE_ROOT` (advanced override)
2. `DEFAULT_PROJECT_ROOT` in `sapiens2_pose_backend.py` (legacy override)
3. a text file `sapiens2_pose_root.txt` next to `nodes.py` (first non-comment line, UTF-8) — optional, only for people
   who prefer to point the node at their own `sapiens2-pose-inference` checkout; it is git-ignored because it holds a
   machine-specific absolute path, so create it yourself when needed
4. the bundled `vendor/` folder (default)

Weights are never vendored: checkpoints are read from `ComfyUI\models\checkpoints`, and the resolved root is only used
for the legacy `<root>\weights\...` layout and for the optional override above. If `vendor/sapiens/` is somehow missing,
the node raises an error naming the expected path instead of silently failing. The upstream commits, file-level
provenance and the procedure for refreshing the vendored copy are documented in `vendor/README.md`,
`vendor/UPSTREAM_SOURCE.json` and `vendor/THIRD_PARTY_NOTICES.md`.

### DETR detector: single weight file mode

This package ships `configs\detr-resnet-101-dc5\` (`config.json` + `preprocessor_config.json`), so dropping
`detr-resnet-101-dc5.safetensors` into `models\checkpoints` is enough to select it in the `detector` dropdown — no HF
folder required. The two config files come from `facebook/detr-resnet-101-dc5` (architecture: `facebook/detr`,
**Apache-2.0**) and contain only model hyperparameters and preprocessing settings — no weights, no training data.

The two dropdowns are filtered differently, which explains most "my file does not show up" cases:

| Dropdown | Lists from `models\checkpoints` | Extra source |
|---|---|---|
| `checkpoint` | every file ending in `.safetensors / .ckpt / .pt / .pth / .bin` | — |
| `detector` | only files whose **file name contains `detr`** and ends in `.safetensors / .bin / .pt / .pth` | `<resolved root>\weights\<dir>\` HF folders that contain a DETR config |

So renaming a detector weight to something without `detr` in the name hides it from the `detector` dropdown. New files are
picked up after a ComfyUI restart or a refresh of the node definitions.

Config resolution order:

1. `config.json` in the same folder as the weights, or in a sibling `<stem>-config` folder
2. `<resolved root>\weights\<stem>\config.json`
3. the built-in `configs\<stem>\` (ancestor folders are matched upwards)

When loading, weight key names are aligned to the installed `transformers` version (`conv_encoder` prefix,
`out_proj -> o_proj`, `fc1/fc2 -> mlp.fc1/fc2`); redundant keys (such as `num_batches_tracked` from FrozenBN) are
ignored and their count is printed. The startup log prints the config folder actually used and its origin
(`built-in` / `external`).

Relative paths hard-coded in old workflows such as `1b\sapiens2_1b_pose.safetensors` still resolve — when not found
under checkpoints the loader falls back to `weights\`.

Because the dropdown shares the folder with the native loader, unrelated models such as SDXL appear as well; selecting
a non-Sapiens2 checkpoint raises an error instead of silently producing a wrong result.

## int8_convrot quantization (optional, roughly halves VRAM)

How it works: 240 linear layers (ViT attn `wq/wk/wv/proj` and FFN `w12/w3`) are quantized per output channel to int8
with `comfy_kitchen.TensorWiseINT8Layout(convrot=True)` from the `comfy_kitchen` package bundled with ComfyUI, plus a Hadamard rotation (convrot) to
suppress weight outliers; all other tensors (LayerNorm, positional embedding, patch_embed, decode_head, bias) stay
fp16. The forward pass uses the fused `comfy_kitchen.int8_linear` kernel (IMMA + online rotation) and **adds no extra third-party
dependency**.

### Convert (once)

Ready-made quantized weights are published, so you do not have to convert anything:
https://huggingface.co/pia1024/sapiens2_1b_pose_int8_convrot/blob/main/sapiens2_1b_pose_int8_convrot.safetensors
(the mirror `hf-mirror.com` serves the same path; download commands are in the section above)

To convert yourself (requires the original fp16 weights):

```powershell
$py = "<ComfyUI>\python_embeded\python.exe"
$env:PYTHONPATH = "<ComfyUI>\ComfyUI"

& $py "<ComfyUI>\ComfyUI\custom_nodes\ComfyUI-Sapiens2Pose\tools\convert_int8_convrot.py" `
  --src "<ComfyUI>\ComfyUI\models\checkpoints\sapiens2_1b_pose.safetensors" `
  --dst "<ComfyUI>\ComfyUI\models\checkpoints\sapiens2_1b_pose_int8_convrot.safetensors"
```

Measured on the 1b model: **2.8 s**, 5.66 GB -> **1.48 GB (26%)**. Every layer is dequantized and checked during the
conversion (a relative error above 0.2 aborts the run), and `<name>.quant_report.json` is written next to the output
with the per-layer error, which makes debugging easier.

Arguments: `--groupsize 256` (must stay 256 — the node loads with 256 and raises `group size mismatch` otherwise),
`--keep-dtype fp16|fp32`, `--device cuda` (a CUDA device is mandatory: `TensorWiseINT8Layout` has no CPU
implementation), `--dry-run` (report only, write nothing), `--verbose`.

### Usage

Put the quantized file into `ComfyUI\models\checkpoints\`; it appears in the loader dropdown, then select
`int8_convrot` for `precision`. Selecting `fp16` also works — the safetensors header is inspected on load, the
checkpoint is detected as quantized and int8_convrot is enabled automatically. Conversely, selecting `int8_convrot`
with the original fp16 weights falls back to fp16 and prints a warning.

### Benchmarks (RTX 2080 Ti / 1b / flip_test on / 900x600 single person)

| Metric | fp16 | int8_convrot | Change |
|---|---|---|---|
| Load time | 26.3 s | 19.4 s | -26% |
| Single image inference | 6.11 s | 5.01 s | 1.22x |
| VRAM peak (allocated) | 3.16 GB | 1.83 GB | -42% |
| Linear layer weights | 2.90 GB | 1.36 GB | 47% |

Accuracy (same image, full 308 points, 292 jointly valid points):

| Metric | Value |
|---|---|
| Displacement mean / p95 / max | 0.07 px / 0.25 px / 1.31 px |
| Normalized displacement (of image diagonal) | 0.007% / 0.023% / 0.121% |
| Score difference mean / max | 0.0010 / 0.0117 |
| Points displaced more than 2 px | 0 |

Single layer micro benchmark (forward, M=1024): FFN `12288x1536` goes from 1.21 ms (fp16) to 0.39 ms (**3.07x**);
`1536x1536` gains nothing because K is small (0.76x). The speedup concentrates in the FFN, consistent with the
compute distribution of a ViT.

### Limits

- Only 2D weights whose K is divisible by 256 are quantized. All 240 linear layers of 1b qualify (K=1536 / 6144);
  layers that do not qualify are skipped, the reason is printed and they stay fp16.
- The convrot group size is fixed at 256. Changing it requires updating both `--groupsize` and
  `load_int8_convrot(groupsize=...)`; it is not exposed as a node parameter.
- The 1x1 / 4x4 / 16x16 convolutions of `decode_head` (7 in total) are not quantized: there are few of them and this
  scheme only covers Linear layers.
- The 5b model has not been benchmarked (only 1b weights are available here); the pipeline is the same, but its K must
  also satisfy the 256 grouping requirement.
- Quantized loading lives in `sapiens2_pose_int8.py`; if that file is missing, choosing a quantized checkpoint raises
  `sapiens2_pose_int8.py is missing, cannot load the quantized checkpoint` instead of falling back silently.

## Known limitations

- Affine terms: OpenPose face points 0-16 are the jaw contour and have no counterpart in Sociopticon-308, so they are
  emitted as `(0,0,0)` placeholders instead of being interpolated.
- In half-body or crouching images fewer points are valid for invisible parts (feet, hands); this is a model
  capability boundary.
- Measured on a single 900x600 image with one person: about 6 s with fp16 + flip_test, about 5 s with int8_convrot
  and 3.16 -> 1.83 GB VRAM; model load about 26 s for fp16 and 19 s for int8.

## Installation

```bash
cd <ComfyUI>/custom_nodes
git clone https://github.com/pia1024/ComfyUI-Sapiens2Pose.git
# ComfyUI embedded python, e.g. <ComfyUI>/python_embeded/python.exe -m pip install prettytable
pip install prettytable
```

Restart ComfyUI. The two nodes show up under the `Sapiens2Pose` category. The official Sapiens2 model code is already
vendored under `vendor/`, so no extra clone or path setup is required — only the weights (see below).

## Requirements

- ComfyUI with its bundled Python (tested on the Windows portable build with CUDA torch).
- `transformers` (DETR), `safetensors`, `numpy` and `opencv-python` are imported directly but ship with the ComfyUI
  build; nothing extra to install unless your build has stripped them.
- `pip install prettytable` - required by the import chain of
  `vendor/sapiens/dense/src/evaluators/albedo_evaluator.py`.
- `comfy_kitchen` (bundled with recent ComfyUI builds, 0.2.44 tested) - only needed for
  `precision = int8_convrot`.
- Model weights: `sapiens2_1b_pose_int8_convrot.safetensors` (or an fp16 release) and `detr-resnet-101-dc5.safetensors`
  under `ComfyUI\models\checkpoints`. Nothing is downloaded automatically.

License: the Sapiens2 weights are CC BY-NC 4.0, commercial use is not allowed. The vendored upstream code in `vendor/`
stays under the Sapiens2 License — see `vendor/LICENSE` and `vendor/THIRD_PARTY_NOTICES.md`; it is copied verbatim and
not relicensed. The node code written for this repository is MIT — see the root `LICENSE`.

## License

The ComfyUI node code written for this repository (nodes, backend glue, tools, READMEs) is released under the
**MIT License** — see the root `LICENSE` file. That license does **not** extend to:

- `vendor/sapiens/` and `vendor/sapiens2_pose/` — derived from Meta's Sapiens2 code, under the **Sapiens2 License**
  (`vendor/LICENSE`), not re-licensed as MIT/Apache.
- model weights (`sapiens2_1b_pose*`, `detr-resnet-101-dc5`) — **non-commercial** use only.
- `configs/detr-resnet-101-dc5/` — DETR configuration, **Apache-2.0**.

See `vendor/THIRD_PARTY_NOTICES.md` for the full breakdown and `vendor/UPSTREAM_SOURCE.json` for the per-file
blob SHA list of the vendored code.
