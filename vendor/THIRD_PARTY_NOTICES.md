# 第三方來源與授權聲明

本檔說明 `vendor/` 目錄與 `configs/` 目錄中第三方內容的來源、固定版本與授權狀態。

## 一、Meta Sapiens2 官方程式碼

| 內容 | 來源 | 固定版本 | 本項目處理 |
| --- | --- | --- | --- |
| `vendor/sapiens/`（171 個 `.py`、31 個 `.sh`） | https://github.com/facebookresearch/sapiens2 | `7e5bae88456ac418ff0e58e74106c9fe192055d4` | 原樣內嵌，保留各檔案版權頭，未改名、未重授權、未改寫邏輯 |
| `vendor/sapiens2_pose/`（`__init__.py`、`common.py`） | 本項目自寫的整合層，取自 `sapiens2-pose-inference` 打包快照 `0a287a3686475891571211d561995dafbe284605` | — | 提供 `PoseAdapter`、`config_path` 等黏合代碼，呼叫上述官方模組 |
| `vendor/LICENSE` | 上游授權全文轉錄 | 同上 | 原文保留，未改名為 MIT/Apache |

上述 202 個程式碼檔案的 Git blob SHA-1 清單記錄於 `vendor/UPSTREAM_SOURCE.json`。該清單由本地檔案計算（`sha1("blob <size>\0" + content)`，等同 `git hash-object`），供與上游 commit 的 `git ls-tree -r` 輸出逐檔比對；**清單為本地計算，尚未連網與上游逐檔核對**。

## 二、DETR 偵測器配置

| 內容 | 來源 | 授權 | 本項目處理 |
| --- | --- | --- | --- |
| `configs/detr-resnet-101-dc5/config.json`、`configs/detr-resnet-101-dc5/preprocessor_config.json` | https://huggingface.co/facebook/detr-resnet-101-dc5 （架構出自 https://github.com/facebookresearch/detr） | Apache License 2.0 | 僅內含模型結構與前處理超參（`architectures: DetrForObjectDetection`、`backbone: resnet101`、`size 800`／`max_size 1333`、ImageNet 正規化參數），不含權重與訓練資料 |

此二檔為 Hugging Face `transformers` 標準格式的配置，供 `DetrForObjectDetection` 於本地載入；對應權重 `detr-resnet-101-dc5.safetensors` 不隨倉庫分發。

## 三、模型權重

模型權重不隨本倉庫分發，需使用者自行下載：

| 權重 | 建議來源 | 授權 |
| --- | --- | --- |
| `sapiens2_1b_pose.safetensors`（fp16 原始版） | `huggingface.co/facebook/sapiens2-pose-1b` | Sapiens2 License／CC BY-NC 4.0，禁止商業使用 |
| `sapiens2_1b_pose_int8_convrot.safetensors`（社群量化版） | `huggingface.co/pia1024/sapiens2_1b_pose_int8_convrot` | 承襲上游非商用限制 |
| `detr-resnet-101-dc5.safetensors` | 由 `facebook/detr-resnet-101-dc5` 轉換 | Apache License 2.0 |

## 四、授權邊界

- 本倉庫根目錄 `LICENSE`（MIT）**僅覆蓋本項目自寫的節點代碼**（`nodes.py`、`sapiens2_pose_backend.py` 等 ComfyUI 節點與工具腳本）。
- `vendor/sapiens/` 與模型權重**不適用** MIT，仍受 Sapiens2 License 約束；商用需另行取得 Meta 授權。
- 未將 Meta 原始程式碼改標為 MIT 或 Apache-2.0。

本倉庫不攜帶模型權重、示例人物照片、GPU 編譯器、私有動態庫或訓練資料。
