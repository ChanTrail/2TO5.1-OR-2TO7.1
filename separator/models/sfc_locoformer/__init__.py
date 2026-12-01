# -*- coding: utf-8 -*-
"""
SFC-LoCoformer 频谱特征压缩影视剧分离模型包。
SFC-LoCoformer spectral-feature-compression cinematic separation model package.

代码 vendored 自上游仓库（MIT）并做了少量适配修改，
详见本目录 README.md 与 LICENSE。
注意：代码为 MIT 许可，但预训练权重为 CC BY-NC-SA 4.0 非商业许可。
The code is vendored from the upstream repository (MIT) with minor adaptation
modifications; see README.md and LICENSE in this directory.
Note: the code is MIT-licensed, but the pretrained weights are licensed
CC BY-NC-SA 4.0 (non-commercial).
"""

from .adapter import SFC_LOCOFORMER_STEMS, SFCLocoformerAdapter

__all__ = ["SFCLocoformerAdapter", "SFC_LOCOFORMER_STEMS"]
