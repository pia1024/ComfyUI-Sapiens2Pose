---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 9db169438bfd0e2b88d9465768f3f4d1_3d889db4fe6311f19b6352540072b1e8
    ReservedCode1: dg50VTsjIp/Y+9ELiBD26C8td2VxxjsxRAFpQ2r9O52L/9bZ7pp7QWAi9x9pdmeDNYvBcTYrioeMM67yh3kiZbxW5tMabwBUiN9fXwlJ/ekId29WhualDO++chLK8+wP9u/1gZEBBvig3kvdodJSB+zjXL97vqxZuACXS7Unr94tyN9n6p3lvnqCBFc=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 9db169438bfd0e2b88d9465768f3f4d1_3d889db4fe6311f19b6352540072b1e8
    ReservedCode2: dg50VTsjIp/Y+9ELiBD26C8td2VxxjsxRAFpQ2r9O52L/9bZ7pp7QWAi9x9pdmeDNYvBcTYrioeMM67yh3kiZbxW5tMabwBUiN9fXwlJ/ekId29WhualDO++chLK8+wP9u/1gZEBBvig3kvdodJSB+zjXL97vqxZuACXS7Unr94tyN9n6p3lvnqCBFc=
---

# Changelog

Notable changes to **ComfyUI-Sapiens2Pose**. Chinese version: [CHANGELOG.zh-CN.md](CHANGELOG.zh-CN.md).

## Versioning rules

> **Read this before committing any change.**

- The current version is **1.0.0**. It is printed in both `README.md` and `README.zh-CN.md` and must always match the newest entry below.
- **Every change bumps the patch digit by one**: `1.0.0` → `1.0.1` → `1.0.2` → … → `1.0.9`.
- **A patch digit of 9 carries over instead of becoming 10**: `1.0.9` → `1.1.0`, then `1.1.1` → … → `1.1.9` → `1.2.0`, then `1.2.1` → … → `1.2.9` → `1.3.0`, and so on.
- Version numbers are never reused and entries are never deleted or rewritten. Fixing an earlier statement means a new entry, not an edit of the old one.
- One bump touches four files in the same commit: `CHANGELOG.md`, `CHANGELOG.zh-CN.md`, the version line in `README.md`, and the version line in `README.zh-CN.md`.

## [1.0.0] - 2026-12-23

First tagged release. It introduces the version line shown in both READMEs, this changelog pair, and `requirements.txt`; the sections below describe what that version contains.

### Added

- `CHANGELOG.md` / `CHANGELOG.zh-CN.md` — this changelog pair, following the existing English / `zh-CN` split of the READMEs, with the versioning rules stated above.
- `requirements.txt` — third-party packages that are actually imported when the nodes load and are **not** shipped with a standard ComfyUI install. Optional extras are listed as comments. The list was derived from the real import closure of `nodes.py` → `sapiens2_pose_backend.py` → `sapiens.pose.models` (`vendor/`), not from guesswork.
- Version line in `README.md` and `README.zh-CN.md` (`1.0.0`), plus one line in each linking to the changelog and to `requirements.txt`.

### Node features covered by this release

- **`Sapiens2 Pose Keypoints (Extract + Draw)`** — inference, keypoint-format switching and skeleton drawing in a single node. Inputs: `SAPIENS2_POSE` + `IMAGE`. Outputs, in order: `keypoints` (`POSE_KEYPOINT`), `people_count` (`INT`), `skeleton` (`IMAGE`, black background, follows `keypoint_format`), `overlay` (`IMAGE`, skeleton composited on the source image). The third output was **renamed to `skeleton`** so that the name matches what it actually carries. Category: `Sapiens2Pose`.
- **`native` keypoint format (308-point skeleton)** — with `keypoint_format=native`, each frame additionally carries per-person `keypoints_308`; the drawn `skeleton` uses the full Sociopticon-308 layout instead of being limited to the OpenPose 134 points. Implemented in `pose_skeleton308.py`: `NUM_KEYPOINTS = 308`, `SKELETON_LINKS` with 65 links over keypoint indices `0..307`, sliced as body `0..14`, feet `15..20`, hands `21..41` and `42..62`, extra body points `63..69`, face `70..132`, head detail `133..307`. The `openpose` format keeps emitting the 134-point OpenPose-compatible output.
- **`image_visibility`** — `FLOAT`, range `0.0`–`1.0`, step `0.05`, default `0.75`. Controls the alpha of the source image underneath the skeleton in `overlay` only; `1.0` is the plain image, `0.0` is a black background. Skeleton pixels are drawn identically regardless of the value, so the control image is unaffected.
- **Official code vendored in-repo** — `vendor/sapiens/` is an unmodified copy of Meta's code from [facebookresearch/sapiens2](https://github.com/facebookresearch/sapiens2) at commit `7e5bae88456ac418ff0e58e74106c9fe192055d4`; `vendor/sapiens2_pose/` is the local glue (`PoseAdapter`, `config_path`). 202 files in total, each with its Git blob SHA-1 recorded in `vendor/UPSTREAM_SOURCE.json`. Cloning the repository is therefore enough: no separate inference tree to check out and no absolute path to configure. Weights remain external.
- **License and provenance files** — node code is MIT (root `LICENSE`). `vendor/sapiens/` and `vendor/sapiens2_pose/` stay under the **Sapiens2 License** (full text transcribed in `vendor/LICENSE`), which is non-commercial for the weights and was not relicensed. `configs/detr-resnet-101-dc5/` comes from `facebook/detr-resnet-101-dc5` and is Apache-2.0. Sources, pinned versions and the per-file treatment are documented in `vendor/THIRD_PARTY_NOTICES.md` and `vendor/UPSTREAM_SOURCE.json`.

### Documentation

- `README.md` and `README.zh-CN.md` were audited statement by statement against `nodes.py`, `sapiens2_pose_backend.py`, `sapiens2_pose_int8.py` and `tools/convert_int8_convrot.py`. **9 corrections** were applied (7 distinct issues; 2 of them were present in both language versions):
  1. int8 conversion: `--device` is CUDA-only (`TensorWiseINT8Layout` has no CPU implementation), so `--device cuda|cpu` was narrowed to `--device cuda`.
  2. int8 conversion: documented that any `--groupsize` other than `256` fails at load with `group size mismatch`.
  3. Weights/detector lookup: the docs now name the vendored provenance files (`vendor/README.md`, `vendor/UPSTREAM_SOURCE.json`, `vendor/THIRD_PARTY_NOTICES.md`) as the place to read the inference code.
  4. Resolution order, step 3: noted that the local-path JSON is excluded by `.gitignore` and has to be created by the user.
  5. int8 section: documented the error raised when `sapiens2_pose_int8.py` is missing.
  6. int8 limits: documented the error raised when the quantized load files are absent.
  7. `workflows/*.png`: the note now states those previews are excluded by `.gitignore`, so a fresh clone only contains the `.json` workflows.
- `node_wiring.jpg` is unchanged and still referenced by both READMEs via a relative path.
*（内容由AI生成，仅供参考）*
