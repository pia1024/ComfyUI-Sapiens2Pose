# vendor/ — bundled Sapiens2 model code

The node is self-contained: the official Sapiens2-Pose model code ships here, so `git clone` +
`pip install prettytable` is all it takes. Nothing outside this folder is referenced at runtime.

## What is inside

| Path | Origin | Notes |
|---|---|---|
| `sapiens/` | [facebookresearch/sapiens2](https://github.com/facebookresearch/sapiens2) @ `7e5bae88456ac418ff0e58e74106c9fe192055d4` | Official source, copied verbatim (file headers untouched). Taken from the `sapiens2-pose-inference` packaging repo @ `0a287a3686475891571211d561995dafbe284605`. |
| `sapiens2_pose/common.py` | same packaging repo | Thin adapter: `PoseAdapter`, `config_path`, `official_modules`. Resolves the official code as `Path(__file__).parent.parent / "sapiens"`, i.e. this folder. |
| `sapiens2_pose/__init__.py` | this repo | Package marker only. |
| `LICENSE` | Sapiens2 License (Meta) | Full text, unchanged. |
| `THIRD_PARTY_NOTICES.md` | packaging repo | Upstream commit and file-level provenance. |

`__pycache__` folders are excluded from the copy and ignored by git.

## What is NOT inside

- **Model weights** (`.safetensors/.ckpt/.pt/.pth/.bin`). Load them from `ComfyUI\models\checkpoints` as usual; nothing
  is downloaded automatically.
- Training data, demo images, conda logs, or the packaging repo's tooling (`cli.py`, `export_onnx.py`, `migraphx_backend.py`,
  `torch_backend.py`, `_*.log`).

## License

The Sapiens2 materials are released under the **Sapiens2 License** (non-commercial). See `LICENSE` here and
`THIRD_PARTY_NOTICES.md`. Vendoring does not relicense anything: the files keep their original headers and license.

## Updating the vendored code

Only needed when upstream changes. Point the source at a fresh `sapiens2-pose-inference` checkout:

```powershell
$src = "E:\path\to\sapiens2-pose-inference"
$dst = "<ComfyUI>\custom_nodes\ComfyUI-Sapiens2Pose\vendor"
robocopy "$src\sapiens" "$dst\sapiens" /MIR /XD __pycache__
Copy-Item "$src\sapiens2_pose\common.py" "$dst\sapiens2_pose\common.py" -Force
Copy-Item "$src\LICENSE","$src\THIRD_PARTY_NOTICES.md" "$dst\" -Force
```

`/MIR` mirrors deletions as well — check `git diff --stat vendor/` before committing, and update the commit hashes in
the table above.
