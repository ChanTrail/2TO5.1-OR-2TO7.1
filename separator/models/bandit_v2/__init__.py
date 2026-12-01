"""
Bandit v2 模型封装包。
Bandit v2 model package.

代码移植自 ZFTurbo/Music-Source-Separation-Training，并移除了推理场景不需要的
pytorch_lightning 依赖；权重张量名与上游保持一致。
The code is adapted from ZFTurbo/Music-Source-Separation-Training. The
pytorch_lightning dependency unnecessary for inference was removed while
keeping upstream weight tensor names unchanged.
"""

from .bandit import Bandit

__all__ = ["Bandit"]
