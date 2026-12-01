# DBS-TIGER 适配说明 / DBS-TIGER Adaptation Notes

[简体中文版](#简体中文) | [English](#english)

## 简体中文

### 来源与许可

本目录代码 vendored 自上游仓库 [JusperLee/Dynamic-Band-Splitting](https://github.com/JusperLee/Dynamic-Band-Splitting)（清华大学，arXiv 2510.14993），采用 **Apache License 2.0**（见 `LICENSE`）。权重的上游 HuggingFace 仓库 `JusperLee/DBS-TIGER-DnR` 同样标注为 Apache-2.0。

### 相对上游的修改

1. 移除了 `PyTorchModelHubMixin` 继承与 `huggingface_hub` 运行时依赖（本项目手动加载权重，不使用 Hub 自动下载）；
2. 目录扁平化：`dbs/models/tiger.py` 与 `dbs/modules/{band_split,dbs}.py` 合并到同一目录，导入路径相应调整，`modules/dbs.py` 重命名为 `dbs_ops.py` 避免与包名歧义；
3. 新增本项目文件：`adapter.py`（项目推理接口适配）、`__init__.py`、本说明文件。

### 权重与输出

- 权重文件：从 [ChanTrail/Separator](https://huggingface.co/ChanTrail/Separator/resolve/main/dbs_tiger_dnr.safetensors) 下载 `dbs_tiger_dnr.safetensors` 放入 `separator/models/`，无需重命名；
- 模型为单声道、44.1 kHz，参数约 1.01M；
- 输出顺序固定为 **music → sfx → speech**（上游 `SOURCES = ("music", "sfx", "speech")`）；
- 上游推荐推理窗口为 6 秒 chunk / 3 秒 hop。

## English

### Source and license

The code in this directory is vendored from the upstream repository
[JusperLee/Dynamic-Band-Splitting](https://github.com/JusperLee/Dynamic-Band-Splitting)
(Tsinghua University, arXiv 2510.14993) under the **Apache License 2.0** (see `LICENSE`).
The upstream HuggingFace weight repository `JusperLee/DBS-TIGER-DnR`
is also marked Apache-2.0.

### Modifications relative to upstream

1. Removed the `PyTorchModelHubMixin` inheritance and the `huggingface_hub` runtime dependency
   (this project loads weights manually instead of using Hub auto-download);
2. Flattened the directory: `dbs/models/tiger.py` and `dbs/modules/{band_split,dbs}.py` now live
   in the same directory with adjusted imports, and `modules/dbs.py` is renamed to `dbs_ops.py`
   to avoid ambiguity with the package name;
3. Added project-specific files: `adapter.py` (project inference-interface adapter),
   `__init__.py`, and this document.

### Weights and output

- Weight file: download `dbs_tiger_dnr.safetensors` from [ChanTrail/Separator](https://huggingface.co/ChanTrail/Separator/resolve/main/dbs_tiger_dnr.safetensors) and place it in `separator/models/` without renaming it;
- The model is mono, 44.1 kHz, about 1.01M parameters;
- Output order is fixed as **music → sfx → speech** (upstream `SOURCES = ("music", "sfx", "speech")`);
- The upstream recommended inference geometry is a 6-second chunk with a 3-second hop.
