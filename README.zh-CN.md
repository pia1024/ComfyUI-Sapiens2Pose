# ComfyUI-Sapiens2Pose

[English](README.md) | **简体中文**

**版本 1.0.0**

变更记录：[CHANGELOG.zh-CN.md](CHANGELOG.zh-CN.md) · 依赖清单：[requirements.txt](requirements.txt)

> **非官方封装声明**：本仓库是第三方社区维护的 ComfyUI 节点包，与 Meta 及其 Sapiens2 / Sapiens2-Pose 官方团队
> 无隶属、赞助或支持关系，亦非官方发布。第三方代码与模型授权详见 `vendor/THIRD_PARTY_NOTICES.md`；
> Sapiens2 权重采用**非商用**授权，禁止商业使用。

把 Sapiens2-Pose 推理代码（Sociopticon-308 点格式）封装为 ComfyUI 节点，
输出 OpenPose 风格关键点与黑底姿势控制图，可直接接 ControlNet (openpose)。

官方模型代码已内嵌在本仓库的 `vendor/sapiens/` 下，`git clone` 后即可直接使用，
无需再单独准备推理代码目录，也无需填写任何绝对路径；权重仍需另外下载，本仓库不内置任何权重。

接口与数据格式对齐官方 `SDPoseKeypointExtractor` / `SDPoseDrawKeypoints`：
`POSE_KEYPOINT` 为 OpenPose frame 列表，元素为 `{canvas_width, canvas_height, people[]}`，
每人含 `pose_keypoints_2d(18) / foot_keypoints_2d(6) / face_keypoints_2d(70) / hand_right_keypoints_2d(21) / hand_left_keypoints_2d(21)`，
均为绝对像素坐标的扁平 `[x, y, score]` 数组。因此本节点的输出**可与官方 SDPose 绘制节点互换使用**。

## 节点

| 节点 | 输入 | 输出 | 说明 |
|---|---|---|---|
| `Sapiens2 Pose Loader` | 权重、检测器、模型尺寸（`1b` / `0.8b` / `0.4b` / `5b`）、precision；可选 `device`、`detector_device`、`flip_test`、`bbox_thr`、`nms_thr`、`keep_on_gpu`、`unload_comfy_models` | `SAPIENS2_POSE` | 加载 `.safetensors` 与 DETR 检测器；支持 int8_convrot 量化权重；同一组参数只加载一次 |
| `Sapiens2 Pose Keypoints (Extract + Draw)` | `SAPIENS2_POSE` + `IMAGE` | `keypoints`, `people_count`, `skeleton` 黑底图（跟随 `keypoint_format`）, `overlay` 骨架叠加原图 | 一个节点完成推理、格式切换与骨架绘制 |

分类目录：`Sapiens2Pose`。

> 旧版的 `Sapiens2 Pose Keypoint Extractor` 与 `Sapiens2 Pose Draw Keypoints (OpenPose)` 已合并为上表节点，
> 旧工作流里这两个节点会显示为丢失节点，重新添加一个 `Sapiens2 Pose Keypoints (Extract + Draw)` 即可。

## 推荐接线

![节点连线](node_wiring.jpg)

上图即基础接线方式：本文档所有示例都基于这些节点的这一接法，也是验证安装是否成功最快的办法。
`Sapiens2 Pose Loader` 提供 `sapiens2_pose`，`Load Image` 提供 `image`，二者汇入
`Sapiens2 Pose Keypoints (Extract + Draw)`；该节点四个输出分别对应：`overlay` → `Save Image`（骨架叠加原图，通常存这张）、
`skeleton` → `Preview Image`（或直接接 ControlNet openpose，需 `keypoint_format=openpose`）、`keypoints` → 仅限消费
OpenPose `pose_keypoint` 格式的节点；`people_count` 只作信息输出，示例中不接线。

```
Sapiens2 Pose Loader ─┐
Load Image ───────────┴─→ Sapiens2 Pose Keypoints (Extract + Draw) ─┬─→ overlay   ─→ Save Image
                                                                     ├─→ skeleton  ─→ Preview Image / ControlNet（openpose 模式）
                                                                     └─→ keypoints ─→ 下游 OpenPose 节点（仅 openpose 格式）
```

这一基础接线同时以 `workflows/ComfyUI-Sapiens2Pose.json` 提供——用 *Workflow → Open* 打开（或直接拖到画布上）即可得到
同样的接线，无需手动连线；随附的 workflow 共 5 个节点（比上图多一个接在 `skeleton` 上的 `Preview Image`），
其中 `draw_feet` 为 `false`；本地工作目录里可能还有 `workflows\ComfyUI-Sapiens2Pose_*.png` 示例出图，但
`workflows/*.png` 已被 `.gitignore` 排除，因此新 clone 下来只有 `.json`。

## 关键点格式开关（`keypoint_format`）

| 取值 | `keypoints` 输出结构 | 用途 |
|---|---|---|
| `openpose`（默认） | 官方 `POSE_KEYPOINT`：`{canvas_width, canvas_height, people[]}`，每人 18 身 + 6 足 + 70 脸 + 21×2 手 | 直连官方 `KeypointDraw`、PoseEditor、ControlNet openpose 一类节点 |
| `native` | 同层结构，但 frame 多带 `keypoint_format="native"`，每人只有 `person_id` / `keypoints_308`（308×`[x, y, score]`）/ `box`（检测框） | 需要 Sociopticon-308 原始索引与模型原始分数时使用；保留未过滤分数，`min_score` 只用于判定该人是否保留 |

- `native` 模式下 `keypoints` **不能**接标准 OpenPose 绘制节点（结构不同）。`skeleton` 与 `overlay` 两张图都跟随该开关：`openpose` 用 `KeypointDraw` 画 OpenPose 134 点骨架，`native` 画 `pose_skeleton308.py` 内置的 308 点 goliath 骨架（0..62 走上游 65 条连线，其余点以圆点绘制）。`overlay` 即同一张骨架叠加原图。
- `draw`（默认开）关闭后只出关键点，`skeleton` 与 `overlay` 均输出为同尺寸全黑图（仅一帧，输入为批次时也不重复），便于下游占位。

## 与官方 SDPose 节点的差异

| 项目 | 官方 SDPose | 本节点 |
|---|---|---|
| 关键点来源 | 自研 SDPose 单一模型，134 点布局 | Sapiens2-Pose 308 点（DETR 检测 + UDP 热力图解码） |
| 输出格式 | OpenPose frame | 默认相同，另有 `native`（308 原始点）可选 |
| 手部置信度 | 由 heatmap 直接给出 | 复用映射点置信度，另加 `drop_bad_hands` 几何护栏 |
| 脚点 | 6 点 | 6 点（308 的大趾/小趾/跟） |

308 → OpenPose 映射并非运行时推导：`sapiens2_pose_backend.py` 中的 `COCO2GOL`、`RIGHT_HAND_GOL`、`LEFT_HAND_GOL`、
`FOOT_GOL` 是 `vendor/sapiens/pose/configs/_base_/keypoints308.py` 中 `coco_wholebody_to_goliath_mapping` 及手/脚子集的
硬编码副本（已通过 8 张图批量校验），未在此二次发明映射。

## 关键参数

- `min_score`（默认 0.30）：低于该置信度的 308 点视为臆造点丢弃。出画部位模型常给 0.01~0.25 的假点。
- `drop_bad_hands`（默认开）：手部质心到手腕距离超过"前臂长 2 倍且 >100px"时整只手丢弃，抑制左右手被复制到两侧的错误。
- `image_visibility`（默认 0.75）：`overlay` 中原图底图的可见度。`1` = 原图原样（与旧版 overlay 完全一致），`0` = 纯黑底图（背景等同 `skeleton` 输出），中间值按线性衰减。只影响原图，骨架像素在任何取值下保持不变。
- `flip_test`（默认开）：左右翻转测试，精度略升、耗时约 2 倍。
- `precision`（`fp16` / `int8_convrot` / `fp32`）：`int8_convrot` 需搭配转换后的量化权重，见下节。选中量化权重时会自动启用。
- `keep_on_gpu`（默认关）：默认每轮推理后把模型退回内存，避免与 SD 模型争抢 11GB 显存。
- `unload_comfy_models`（默认开）：加载前卸载 ComfyUI 已加载模型，防止显存不足。
- `device`（默认 `cuda`）/ `detector_device`（默认 `cpu`）：姿态模型与 DETR 检测器各自的运行设备。CUDA 不可用时 `device`
  自动静默回退 `cpu`；检测器留在 `cpu` 可避免与姿态模型争抢显存。
- `bbox_thr` / `nms_thr`（默认 0.30）：DETR 人体框分数阈值与 NMS IoU 阈值。人多场景调高可压制误检，人小或被遮挡时调低。
- `max_people`（默认 0 = 不限，上限 32）：每张图检测后保留的人数。
- `draw` / `draw_body` / `draw_head` / `draw_hands` / `draw_face` / `draw_feet`（均默认开）：分别控制 `skeleton` 与
  `overlay` 上绘制哪些部位。
- `stick_width`（默认 4）/ `face_point_size`（默认 3）：肢体线条粗细，以及脸部 / 细节点的半径。
- `score_threshold`（默认 0.30）：只影响绘制，不影响 `keypoints` 输出。`openpose` 模式下作为透明度阈值交给
  `KeypointDraw`；`native` 模式下低于该值的点直接不画。

## 权重与路径
以下指令中 `<ComfyUI>` 指你的 ComfyUI 安装根目录（含 `custom_nodes` 的那一层）。


### 下载

> ⚠️ **两个模型文件都请放进 `ComfyUI\models\checkpoints\` 目录**，不要另建 `models\detection`、`models\sapiens2` 之类的目录——节点的 `checkpoint` 与 `detector` 下拉框直接扫描 `folder_paths.get_filename_list("checkpoints")`，放错位置下拉框里就不会出现。

量化主权重与 DETR 检测器同在一个 HF repo（`pia1024/sapiens2_1b_pose_int8_convrot`）：

| 文件 | 链接 | 大小 |
|---|---|---|
| `sapiens2_1b_pose_int8_convrot.safetensors` | https://huggingface.co/pia1024/sapiens2_1b_pose_int8_convrot/blob/main/sapiens2_1b_pose_int8_convrot.safetensors | 1.48 GB |
| `detr-resnet-101-dc5.safetensors` | https://huggingface.co/pia1024/sapiens2_1b_pose_int8_convrot/blob/main/detr-resnet-101-dc5.safetensors | 231 MB |
| repo 目录（全部文件） | https://huggingface.co/pia1024/sapiens2_1b_pose_int8_convrot/tree/main | — |

国内网络可把域名换成 `hf-mirror.com`；直接落到 ComfyUI 模型目录：

```powershell
$dst = "<ComfyUI>\ComfyUI\models\checkpoints"
$base = "https://hf-mirror.com/pia1024/sapiens2_1b_pose_int8_convrot/resolve/main"
curl.exe -L -o "$dst\sapiens2_1b_pose_int8_convrot.safetensors" "$base/sapiens2_1b_pose_int8_convrot.safetensors"
curl.exe -L -o "$dst\detr-resnet-101-dc5.safetensors"            "$base/detr-resnet-101-dc5.safetensors"
```

原始 fp16 权重（5.66 GB）取自官方 Sapiens2 发布
（https://huggingface.co/facebook/sapiens2-pose-1b/tree/main）；量化版无需它。如需 `precision = fp16`，
从该仓库下载 `sapiens2_1b_pose.safetensors`，保持文件名放入 `ComfyUI\models\checkpoints\`——`tools/convert_int8_convrot.py` 仅用于自行把 fp16 转成 int8_convrot，直接下上面的量化版可跳过转换。

| 内容 | 位置 | 说明 |
|---|---|---|
| 主权重 | `ComfyUI\models\checkpoints\` | 与原生 Load Checkpoint 同一来源（`folder_paths`），子目录与 `extra_model_paths.yaml` 均生效 |
| DETR 检测器（推荐） | `ComfyUI\models\checkpoints\detr-resnet-101-dc5.safetensors` | 单个权重文件即可，`config.json` / `preprocessor_config.json` 已内置在 `configs\detr-resnet-101-dc5\` |
| DETR 检测器（兼容） | `<解析出的根>\weights\detr-resnet-101-dc5\` | 旧式 HF snapshot 目录；存在时优先于内置 config |

```
ComfyUI\models\checkpoints\sapiens2_1b_pose_int8_convrot.safetensors   # 1.48 GB，量化版
ComfyUI\models\checkpoints\sapiens2_1b_pose.safetensors                 # 5.66 GB，原始 fp16
ComfyUI\models\checkpoints\detr-resnet-101-dc5.safetensors              # DETR 检测器，231 MB，单文件即可
```

checkpoint 下拉框列出 `models\checkpoints` 下全部模型（后缀 `.safetensors/.ckpt/.pt/.pth/.bin`），条目名即相对文件名，新增文件后重启 ComfyUI 或刷新节点即可见。

### 推理代码位置（已内嵌，无需配置）

官方模型代码已内嵌在节点的 `vendor/sapiens/`（上游源码）与 `vendor/sapiens2_pose/common.py`（`PoseAdapter` 胶水层），
`git clone` 后开箱即用，默认**无需任何配置**。`project_root()` 解析顺序：① 环境变量 `SAPIENS2_POSE_ROOT`（进阶覆盖）；
② `sapiens2_pose_backend.py` 里的 `DEFAULT_PROJECT_ROOT`（旧版覆盖）；③ `nodes.py` 同级的 `sapiens2_pose_root.txt`
（首个非注释行，UTF-8，可选，仅用于想指向自建 `sapiens2-pose-inference` 检出的场景；因含本机绝对路径而被
`.gitignore` 排除，需要时自行创建）；④ 节点自带的 `vendor/`（默认）。
权重从不内嵌：checkpoint 一律从 `ComfyUI\models\checkpoints` 读取，解析出的根目录只服务于旧式 `<根>\weights\...` 布局。
若 `vendor/sapiens/` 缺失，节点会直接报错并给出应存在的路径，不会静默失败。内嵌代码的上游提交号、文件级出处以及
刷新 `vendor/` 的操作步骤见 `vendor/README.md`、`vendor/UPSTREAM_SOURCE.json` 与 `vendor/THIRD_PARTY_NOTICES.md`。

### DETR 检测器：单权重文件模式

节点包自带 `configs\detr-resnet-101-dc5\`（`config.json` + `preprocessor_config.json`），所以把
`detr-resnet-101-dc5.safetensors` 丢进 `models\checkpoints` 就能直接在 `detector` 下拉里选用，
不必再准备 HF 目录。这两个配置来自 `facebook/detr-resnet-101-dc5`（架构出自 `facebook/detr`，**Apache-2.0**），
仅含模型结构与前处理超参，不含权重与训练数据。

两个下拉框的筛选规则不同，这也是「文件明明放了却选不到」的主要原因：

| 下拉框 | 从 `models\checkpoints` 列出的文件 | 额外来源 |
|---|---|---|
| `checkpoint` | 所有以 `.safetensors / .ckpt / .pt / .pth / .bin` 结尾的文件 | — |
| `detector` | 仅**文件名含 `detr`** 且以 `.safetensors / .bin / .pt / .pth` 结尾的文件 | `<解析根目录>\weights\<目录>\` 下含 DETR 配置的 HF 文件夹 |

因此把检测器权重改成不含 `detr` 的名字后，它就不会出现在 `detector` 下拉里。新增文件需重启 ComfyUI 或刷新节点定义后才可见。

config 解析顺序：

1. 权重同目录 / 同级 `<stem>-config` 目录里的 `config.json`
2. `<解析出的根>\weights\<stem>\config.json`
3. 节点内置 `configs\<stem>\`（祖先目录依次向上匹配）

载入时按当前 `transformers` 版本自动对齐权重键名（`conv_encoder` 前缀、`out_proj→o_proj`、
`fc1/fc2→mlp.fc1/fc2`），多余键（如 FrozenBN 的 `num_batches_tracked`）忽略并打印数量。
启动日志会打印实际使用的 config 目录与来源（`built-in` / `external`）。

旧工作流里写死的 `1b\sapiens2_1b_pose.safetensors` 这类相对路径仍可解析——在 checkpoints 下找不到时会回退到 `weights\` 查找。

因为与原生加载器共用同一目录，下拉框会出现 SDXL 之类无关模型；选中非 Sapiens2 权重时节点会直接报错拦截，不会静默出错图。

## int8_convrot 量化（可选，显存约减半）

原理：把 240 个线性层（ViT 的 attn `wq/wk/wv/proj`、FFN 的 `w12/w3`）用 ComfyUI 随附的
`comfy_kitchen.TensorWiseINT8Layout(convrot=True)` 做逐通道 int8 量化，叠加 Hadamard 旋转
（convrot）压掉权重离群值；其余张量（LayerNorm、位置编码、patch_embed、decode_head、bias）
保持 fp16。前向走 `comfy_kitchen.int8_linear` 融合 kernel（IMMA + 在线旋转），**不新增任何依赖**。

### 转换（只需一次）

已经发布现成量化权重，能直接下载就不必自己转：
https://huggingface.co/pia1024/sapiens2_1b_pose_int8_convrot/blob/main/sapiens2_1b_pose_int8_convrot.safetensors
（镜像 `hf-mirror.com` 同路径；下载命令见上文「下载」）

自行转换（需要手里已有 fp16 原始权重）：

```powershell
$py = "<ComfyUI>\python_embeded\python.exe"
$env:PYTHONPATH = "<ComfyUI>\ComfyUI"

& $py "<ComfyUI>\ComfyUI\custom_nodes\ComfyUI-Sapiens2Pose\tools\convert_int8_convrot.py" `
  --src "<ComfyUI>\ComfyUI\models\checkpoints\sapiens2_1b_pose.safetensors" `
  --dst "<ComfyUI>\ComfyUI\models\checkpoints\sapiens2_1b_pose_int8_convrot.safetensors"
```

1b 实测 **2.8 s**，5.66 GB → **1.48 GB（26%）**。转换时逐层做反量化自检（单层相对误差 >0.2 直接中止），
并在同目录写出 `<name>.quant_report.json` 记录每层误差，便于排查。

参数：`--groupsize 256`（须保持 256，否则节点加载时报 `group size mismatch`）、`--keep-dtype fp16|fp32`、
`--device cuda`（必须为 CUDA 设备：`TensorWiseINT8Layout` 没有 CPU 实现）、`--dry-run`（只统计不写盘）、`--verbose`。

### 使用

把量化文件放进 `ComfyUI\models\checkpoints\`，Loader 的 checkpoint 下拉框即会列出，`precision` 选 `int8_convrot`。选 `fp16` 也不会出错——加载时读 safetensors 头自动识别为量化权重并切到 int8_convrot。
反之选了原始 fp16 权重却指定 `int8_convrot`，会自动回退 fp16 并告警。

### 实测（RTX 2080 Ti / 1b / flip_test 开 / 900×600 单人）

| 指标 | fp16 | int8_convrot | 变化 |
|---|---|---|---|
| 加载耗时 | 26.3 s | 19.4 s | -26% |
| 单图推理 | 6.11 s | 5.01 s | 1.22x |
| 显存峰值（allocated） | 3.16 GB | 1.83 GB | -42% |
| 线性层权重 | 2.90 GB | 1.36 GB | 47% |

精度（同一张图，308 点全域，292 个共同有效点）：

| 指标 | 数值 |
|---|---|
| 位移 mean / p95 / max | 0.07 px / 0.25 px / 1.31 px |
| 归一化位移（占图像对角） | 0.007% / 0.023% / 0.121% |
| score 差 mean / max | 0.0010 / 0.0117 |
| 位移 >2 px 的点 | 0 个 |

单层微基准（M=1024 前向）：FFN `12288×1536` fp16 1.21 ms → int8 0.39 ms（**3.07x**）；
`1536×1536` 因 K 小无收益（0.76x）。加速集中在 FFN，与 ViT 的计算分布一致。

### 边界

- 只量化 K 能被 256 整除的 2D 权重。1b 的 240 个线性层全部满足（K=1536 / 6144）；不满足的层会被跳过并打印原因，按 fp16 保留。
- convrot 分组固定 256。换分组需同时改 `--groupsize` 与 `load_int8_convrot(groupsize=...)`，目前未暴露为节点参数。
- `decode_head` 的 1×1 / 4×4 / 16×16 卷积（共 7 个）未量化：数量少，且本方案只覆盖 Linear。
- 5b 模型未实测（本机只有 1b 权重）；流程一致，但需确认其 K 同样满足 256 分组。
- 量化加载的实现位于 `sapiens2_pose_int8.py`；该文件缺失时，选中量化权重会直接报
  `sapiens2_pose_int8.py is missing, cannot load the quantized checkpoint`，不会静默回退。

## 已知限制

- affine 项：OpenPose 脸部 0–16 为下颌轮廓，Sociopticon-308 中不存在对应点，输出 `(0,0,0)` 占位，不做插值伪造。
- 半身 / 蹲姿图中不可见部位（脚、手）有效点会减少，属模型能力边界。
- 单张推理实测（900×600 单人）：fp16 + flip_test 约 6 s，int8_convrot 约 5 s 且显存 3.16→1.83 GB；模型加载 fp16 约 26 s、int8 约 19 s。

## 安装

```bash
cd <ComfyUI>/custom_nodes
git clone https://github.com/pia1024/ComfyUI-Sapiens2Pose.git
# 用 ComfyUI 自带的 Python，例如 <ComfyUI>/python_embeded/python.exe -m pip install prettytable
pip install prettytable
```

重启 ComfyUI 后，两个节点出现在 `Sapiens2Pose` 分类下。官方模型代码已内嵌于 `vendor/`，无需另外 clone 推理代码，也无需配置路径；只差权重（见下）。

## 依赖

- ComfyUI 及其内置 Python（在 Windows 便携版 + CUDA torch 上测试）。
- `transformers`（DETR）、`safetensors`、`numpy`、`opencv-python` 由代码直接 import，但均由 ComfyUI 自带，
  除非你的构建把它们裁掉了，否则无需另装。
- `pip install prettytable` —— `vendor/sapiens/dense/src/evaluators/albedo_evaluator.py` 导入链所需。
- `comfy_kitchen`（较新的 ComfyUI 已随附，实测 0.2.44）—— 仅 `precision = int8_convrot` 需要。
- 权重：`sapiens2_1b_pose_int8_convrot.safetensors`（或 fp16 版）与 `detr-resnet-101-dc5.safetensors` 放在
  `ComfyUI\models\checkpoints` 下，不会自动下载。

许可证：Sapiens2 权重为 CC BY-NC 4.0，禁止商用；`vendor/` 内的上游代码沿用 Sapiens2 License（见 `vendor/LICENSE`
与 `vendor/THIRD_PARTY_NOTICES.md`，为原样拷贝，未重新授权）；本仓库自写的节点代码采用 MIT License，见根目录 `LICENSE`。

## 授权

本仓库自行编写的节点代码（节点、后端胶水层、工具脚本、README）采用 **MIT License**，见根目录 `LICENSE`。
该授权**不覆盖**：

- `vendor/sapiens/`、`vendor/sapiens2_pose/` —— 衍生自 Meta Sapiens2 代码，适用 **Sapiens2 License**（`vendor/LICENSE`），未改标为 MIT/Apache；
- 模型权重（`sapiens2_1b_pose*`、`detr-resnet-101-dc5`）—— 仅限**非商用**；
- `configs/detr-resnet-101-dc5/` —— DETR 配置，适用 **Apache-2.0**。

完整分项见 `vendor/THIRD_PARTY_NOTICES.md`，内嵌代码的逐档 blob SHA 见 `vendor/UPSTREAM_SOURCE.json`。
