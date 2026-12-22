---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 9db169438bfd0e2b88d9465768f3f4d1_3e938045fe6311f19b6352540072b1e8
    ReservedCode1: 7ld2wJMScbbIFJXTbLPK7F0JDgMVGg97L1j0dcnvf5VQuvv/zbIZmcmFVNdgjSOI1PbRKZLetzmOOHW/06R4gc8Qy7VnB1ZWZLX1t7wmm3d4kuB3ExD5B/Lqf8d+31n+mkfaLJwWa+hxBOeo7A3hHTzhnqBorEVqQ+gFFHuQW2jBy4X+B5oUF4F4d4k=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 9db169438bfd0e2b88d9465768f3f4d1_3e938045fe6311f19b6352540072b1e8
    ReservedCode2: 7ld2wJMScbbIFJXTbLPK7F0JDgMVGg97L1j0dcnvf5VQuvv/zbIZmcmFVNdgjSOI1PbRKZLetzmOOHW/06R4gc8Qy7VnB1ZWZLX1t7wmm3d4kuB3ExD5B/Lqf8d+31n+mkfaLJwWa+hxBOeo7A3hHTzhnqBorEVqQ+gFFHuQW2jBy4X+B5oUF4F4d4k=
---

# 变更记录

**ComfyUI-Sapiens2Pose** 的重要变更记录。英文版本：[CHANGELOG.md](CHANGELOG.md)。

## 版本递增规则

> **提交任何改动前请先读这一节。**

- 当前版本为 **1.0.0**。该版本号同时出现在 `README.md` 与 `README.zh-CN.md` 中，且必须与本文最上方最新一笔记录保持一致。
- **每次修改在末位（patch）加 0.0.1**：`1.0.0` → `1.0.1` → `1.0.2` → … → `1.0.9`。
- **末位到 9 后进位，不写成 10**：`1.0.9` → `1.1.0`，随后 `1.1.1` → … → `1.1.9` → `1.2.0`，再 `1.2.1` → … → `1.2.9` → `1.3.0`，以此类推。
- 版本号不复用，已有记录不删改。若先前描述有误，应新增一笔记录说明修正，而不是改写旧记录。
- 一次升级需在同一提交内改四个文件：`CHANGELOG.md`、`CHANGELOG.zh-CN.md`、`README.md` 的版本行、`README.zh-CN.md` 的版本行。

## [1.0.0] - 2026-12-23

首个带版本号的发布。本次建立了两份 README 中的版本行、这份中英双份变更记录以及 `requirements.txt`；以下各节即为该版本所包含的内容。

### 新增

- `CHANGELOG.md` / `CHANGELOG.zh-CN.md`——沿用 README 既有的中英分档惯例，并在文件开头写明上述版本递增规则。
- `requirements.txt`——仅列出节点加载时确实被导入、且 ComfyUI 标准安装不提供的第三方包；可选项以注释标示。清单依据 `nodes.py` → `sapiens2_pose_backend.py` → `sapiens.pose.models`（`vendor/`）的真实导入链核对得出，而非凭印象罗列。
- `README.md` 与 `README.zh-CN.md` 各新增版本行（`1.0.0`），并各加一行指向变更记录与 `requirements.txt`。

### 本版本所含节点功能

- **`Sapiens2 Pose Keypoints (Extract + Draw)`**——推理、关键点格式切换与骨架绘制合并在同一个节点内。输入为 `SAPIENS2_POSE` + `IMAGE`；输出按序为 `keypoints`（`POSE_KEYPOINT`）、`people_count`（`INT`）、`skeleton`（`IMAGE`，黑底，跟随 `keypoint_format`）、`overlay`（`IMAGE`，骨架叠加原图）。其中**第 3 个输出已改名为 `skeleton`**，使名称与实际内容一致。分类目录：`Sapiens2Pose`。
- **`native` 关键点格式（308 点骨架）**——当 `keypoint_format=native` 时，每帧额外携带每人的 `keypoints_308`，`skeleton` 按完整的 Sociopticon-308 布局绘制，不再局限于 OpenPose 的 134 点。实现在 `pose_skeleton308.py`：`NUM_KEYPOINTS = 308`，`SKELETON_LINKS` 共 65 条连线，覆盖关键点索引 `0..307`；切片为躯干 `0..14`、脚部 `15..20`、双手 `21..41` 与 `42..62`、躯干附加点 `63..69`、面部 `70..132`、头部细节 `133..307`。`openpose` 格式仍输出与 OpenPose 兼容的 134 点结果。
- **`image_visibility`**——`FLOAT`，范围 `0.0`–`1.0`，步长 `0.05`，默认 `0.75`。只控制 `overlay` 中骨架下方原图的不透明度，`1.0` 为原图原样，`0.0` 为纯黑底。骨架像素本身不随该值变化，因此控制图不受影响。
- **官方代码内嵌于仓库**——`vendor/sapiens/` 为 Meta 代码的原样副本，来源 [facebookresearch/sapiens2](https://github.com/facebookresearch/sapiens2) 提交 `7e5bae88456ac418ff0e58e74106c9fe192055d4`；`vendor/sapiens2_pose/` 为本项目的黏合层（`PoseAdapter`、`config_path`）。合计 202 个文件，每档的 Git blob SHA-1 记录于 `vendor/UPSTREAM_SOURCE.json`。因此 `git clone` 后即可直接使用，无需另备推理代码目录，也无需填写任何绝对路径；权重仍需另外下载。
- **授权与出处文件**——节点代码为 MIT（根目录 `LICENSE`）。`vendor/sapiens/` 与 `vendor/sapiens2_pose/` 保持 **Sapiens2 License**（全文转录于 `vendor/LICENSE`，权重为非商用），未改名、未重授权。`configs/detr-resnet-101-dc5/` 来自 `facebook/detr-resnet-101-dc5`，适用 Apache-2.0。来源、固定版本与逐类处理方式记录于 `vendor/THIRD_PARTY_NOTICES.md` 与 `vendor/UPSTREAM_SOURCE.json`。

### 文档

- 对 `README.md` 与 `README.zh-CN.md` 逐条对照 `nodes.py`、`sapiens2_pose_backend.py`、`sapiens2_pose_int8.py`、`tools/convert_int8_convrot.py` 完成核对，共修正 **9 处**（涉及 7 个不同问题，其中 2 个问题在两份语言版本中同时存在）：
  1. int8 转换：`--device` 仅支持 CUDA（`TensorWiseINT8Layout` 无 CPU 实现），`--device cuda|cpu` 已收敛为 `--device cuda`。
  2. int8 转换：补充说明 `--groupsize` 非 `256` 会在加载时报 `group size mismatch`。
  3. 权重与检测器查找：改为指向内嵌出处文件（`vendor/README.md`、`vendor/UPSTREAM_SOURCE.json`、`vendor/THIRD_PARTY_NOTICES.md`）作为推理代码的查看位置。
  4. 解析顺序第 3 项：补充说明该本机路径 JSON 被 `.gitignore` 排除，需用户自行创建。
  5. int8 小节：补充 `sapiens2_pose_int8.py` 缺失时的报错说明。
  6. int8 限制：补充量化加载文件缺失时的报错说明。
  7. `workflows/*.png`：说明改为这些预览图已被 `.gitignore` 排除，新 clone 的仓库只有 `.json` 工作流。
- `node_wiring.jpg` 本轮未改动，两份 README 仍以相对路径引用。
*（内容由AI生成，仅供参考）*
