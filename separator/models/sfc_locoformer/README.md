# SFC-LoCoformer 适配说明 / SFC-LoCoformer Adaptation Notes

[简体中文版](#简体中文) | [English](#english)

## 简体中文

### 来源与许可

本目录代码 vendored 自上游仓库 [kwatcharasupat/spectral-feature-compression](https://github.com/kwatcharasupat/spectral-feature-compression)（AIST / MERL，IEEE TASLP 2026），代码采用 **MIT License**（见 `LICENSE`）。

> ⚠️ **重要：代码许可与权重许可不同。**
> 预训练权重上游仓库 `kwatcharasupat/sfc-locoformer` 采用 **CC BY-NC-SA 4.0**（署名-非商业性使用-相同方式共享）。**严禁将权重或其输出用于商业用途**；公开发布处理结果前请确认满足署名与相同方式共享要求。

### 相对上游的修改

1. 仅保留推理所需的 5 个模型文件（`model_wrapper.py`、`bslocoformer.py`、`crossattn_enc_dec.py`、`enc_dec_base.py`、`bandit_split.py`），未引入训练/数据/任务代码与 mamba 变体；
2. 包内绝对导入改为相对导入；
3. `bandit_split.py` 中 `spafe` 改为函数内惰性导入（本项目仅使用 musical 频带配置，不再需要安装 spafe）；
4. 新增本项目文件：`adapter.py`（项目推理接口适配）、`__init__.py`、本说明文件。

### 权重与输出

- 权重文件：从 [ChanTrail/Separator](https://huggingface.co/ChanTrail/Separator/resolve/main/sfc_locoformer_medium_dnr.pth) 下载 `sfc_locoformer_medium_dnr.pth` 放入 `separator/models/`，无需重命名；
- 模型为单声道、44.1 kHz，medium 参数约 16M；
- 输出顺序固定为 **speech → music → sfx**（上游评估脚本按 est0/1/2 对齐 speech/music/sfx 参考轨，训练损失关闭置换求解）；
- checkpoint 同时包含原始权重（`model.*`）与 EMA 权重（`ema_model.module.*`）；本项目默认使用 **EMA 权重**（推理质量更稳定，等效于上游多 checkpoint 平均的平滑效果），可通过配置切换；
- fp32 推理强制使用高效注意力后端（`flash_attention` 仅影响计算后端不影响权重）。

## English

### Source and license

The code in this directory is vendored from the upstream repository
[kwatcharasupat/spectral-feature-compression](https://github.com/kwatcharasupat/spectral-feature-compression)
(AIST / MERL, IEEE TASLP 2026) under the **MIT License** (see `LICENSE`).

> ⚠️ **Important: the code license differs from the weight license.**
> The upstream pretrained weight repository `kwatcharasupat/sfc-locoformer`
> is licensed **CC BY-NC-SA 4.0** (Attribution-NonCommercial-ShareAlike). **Commercial use of the
> weights or their outputs is prohibited**; confirm attribution and share-alike requirements
> before publishing processed results.

### Modifications relative to upstream

1. Only the 5 inference-required model files are kept (`model_wrapper.py`, `bslocoformer.py`,
   `crossattn_enc_dec.py`, `enc_dec_base.py`, `bandit_split.py`); training/data/task code and
   the mamba variant are not vendored;
2. Absolute intra-package imports converted to relative imports;
3. `spafe` in `bandit_split.py` changed to lazy in-function imports (this project only uses the
   musical band configuration, so spafe no longer needs to be installed);
4. Added project-specific files: `adapter.py` (project inference-interface adapter),
   `__init__.py`, and this document.

### Weights and output

- Weight file: download `sfc_locoformer_medium_dnr.pth` from [ChanTrail/Separator](https://huggingface.co/ChanTrail/Separator/resolve/main/sfc_locoformer_medium_dnr.pth)
  and place it in `separator/models/` without renaming it;
- The model is mono, 44.1 kHz, about 16M parameters for the medium variant;
- Output order is fixed as **speech → music → sfx** (the upstream evaluation script aligns
  est0/1/2 with speech/music/sfx reference stems in order, and the training loss disables
  permutation solving);
- The checkpoint contains both raw weights (`model.*`) and EMA weights (`ema_model.module.*`);
  this project uses **EMA weights** by default (more stable inference quality, similar to the
  smoothing effect of upstream multi-checkpoint averaging), switchable via configuration;
- fp32 inference always uses the efficient attention backend (`flash_attention` only affects
  the compute backend, not the weights).
