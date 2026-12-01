# -*- coding: utf-8 -*-
"""
DBS-TIGER 动态频带切分影视剧分离模型包。
DBS-TIGER dynamic band-splitting cinematic separation model package.

代码 vendored 自上游仓库（Apache-2.0）并移除了 HuggingFace Hub 运行时依赖，
详见本目录 README.md 与 LICENSE。
The code is vendored from the upstream repository (Apache-2.0) with the
HuggingFace Hub runtime dependency removed; see README.md and LICENSE in
this directory.
"""

from .adapter import DBS_TIGER_STEMS, DBSTIGERAdapter
from .tiger import DBSTIGER

__all__ = ["DBSTIGER", "DBSTIGERAdapter", "DBS_TIGER_STEMS"]
