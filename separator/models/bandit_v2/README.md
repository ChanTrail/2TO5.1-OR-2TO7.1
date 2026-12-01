# Bandit v2 适配说明 / Bandit v2 Integration Notes

[简体中文](#简体中文) | [English](#english)

## 简体中文

本目录中的模型实现适配自：

- 上游推理实现：[ZFTurbo/Music-Source-Separation-Training](https://github.com/ZFTurbo/Music-Source-Separation-Training)（MIT License）
- 原始 Bandit 重构实现：[kwatcharasupat/bandit-v2](https://github.com/kwatcharasupat/bandit-v2)（Apache License 2.0）
- 论文：*Remastering Divide and Remaster: A Cinematic Audio Source Separation Dataset with Multilingual Support*

本项目为了降低推理依赖，移除了对 `pytorch_lightning` 的运行时依赖；模型结构、张量名和前向行为保持与上游推理实现兼容。

推荐权重文件：

- `bandit_v2_multi.ckpt`（约 149 MB，精简 state_dict，MD5 `295052a5d8743b1a48c1bbd1b211fa5e`）
- 下载：<https://huggingface.co/ChanTrail/Separator/resolve/main/bandit_v2_multi.ckpt>

上游 Zenodo 也发布了官方多语言 Lightning checkpoint（MD5 `fea2868787551b0cff36cfcf7c3622a3`）；统一镜像默认使用体积更小的精简 state_dict。若手动使用官方 `checkpoint-multi.ckpt`，需要自行在 `models.yaml` 的 `model_files` 中添加该候选文件名。加载器会自动剥离 Lightning 的 `model.` 前缀，并过滤训练系统的额外状态；已验证两种文件的模型张量完全一致。

官方 checkpoint 的底层网络输入为单声道。适配层分别处理左、右输入声道后再重组成立体声 stem，而不是先折叠立体声，因此可保留空间差异。

推理路径使用上游推荐的 8 秒窗口、1 秒 hop 与 Hann 窗重叠相加。实现会跳过完全不影响最终裁剪区的边缘帧，在保持裁剪区数学等价的同时减少无效计算；默认 `batch_size=1`，RTX 4060 Laptop 实测峰值显存约 1.2 GB。

### 权重许可

DnR/Bandit 系列模型权重按原始发布方要求遵循 **CC BY-SA 4.0**。如果你发布使用这些权重处理后的结果或再分发权重，请自行确认署名与相同方式共享要求。

## English

The model implementation in this directory is adapted from:

- Upstream inference implementation: [ZFTurbo/Music-Source-Separation-Training](https://github.com/ZFTurbo/Music-Source-Separation-Training) (MIT License)
- Original Bandit reimplementation: [kwatcharasupat/bandit-v2](https://github.com/kwatcharasupat/bandit-v2) (Apache License 2.0)
- Paper: *Remastering Divide and Remaster: A Cinematic Audio Source Separation Dataset with Multilingual Support*

To reduce inference dependencies, this project removes the runtime dependency on `pytorch_lightning`; the model architecture, tensor names, and forward behavior remain compatible with the upstream inference implementation.

Recommended weight file:

- `bandit_v2_multi.ckpt` (about 149 MB, compact state_dict, MD5 `295052a5d8743b1a48c1bbd1b211fa5e`)
- Download: <https://huggingface.co/ChanTrail/Separator/resolve/main/bandit_v2_multi.ckpt>

Upstream Zenodo also publishes the official multilingual Lightning checkpoint (MD5 `fea2868787551b0cff36cfcf7c3622a3`); the unified mirror uses the smaller compact state_dict by default. If you manually use the official `checkpoint-multi.ckpt`, add that candidate filename to `model_files` in `models.yaml` yourself. The loader automatically strips the Lightning `model.` prefix and filters extra training-system state; the model tensors in the two files were verified to be identical.

The official checkpoint accepts mono input at the network level. Instead of downmixing stereo first, the adapter processes the left and right input channels independently and then rebuilds stereo stems, preserving spatial differences.

The inference path uses the upstream-recommended 8-second windows, 1-second hops, and Hann-windowed overlap-add. It skips edge frames that cannot affect the final crop, reducing unnecessary computation while preserving mathematical equivalence inside the crop. The default `batch_size=1` measured about 1.2 GB peak VRAM on an RTX 4060 Laptop GPU.

### Weight license

DnR/Bandit model weights are distributed under **CC BY-SA 4.0** according to the original publisher. If you publish results processed with these weights or redistribute the weights, verify the attribution and share-alike requirements yourself.
