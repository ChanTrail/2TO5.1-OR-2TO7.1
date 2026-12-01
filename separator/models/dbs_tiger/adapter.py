# -*- coding: utf-8 -*-
"""
DBS-TIGER 项目推理接口适配器。
DBS-TIGER project inference-interface adapter.

该适配器把单声道 DBS-TIGER 包装成项目通用的张量推理接口：
输入 ``(batch, channels, time)``，输出 ``(batch, stems, channels, time)``，
与 Bandit v2 的适配方式一致，从而复用 Hann 窗重叠相加分块推理引擎。
This adapter wraps the mono DBS-TIGER model into the project's common tensor
inference interface: input ``(batch, channels, time)`` and output
``(batch, stems, channels, time)``, matching the Bandit v2 adaptation so the
Hann-windowed overlap-add chunked inference engine can be reused.
"""

from __future__ import annotations

import torch

from .tiger import DBSTIGER

# DBS-TIGER DnR 权重的输出顺序，与上游 ``SOURCES = ("music", "sfx", "speech")`` 一致。
# Output order of the DBS-TIGER DnR weights, matching the upstream
# ``SOURCES = ("music", "sfx", "speech")``.
DBS_TIGER_STEMS = ["music", "sfx", "speech"]


class DBSTIGERAdapter(DBSTIGER):
    """
    适配项目张量推理接口的 DBS-TIGER 子类。
    DBSTIGER subclass adapting the project tensor inference interface.

    直接继承 :class:`DBSTIGER` 可保证 state_dict 键名与官方 safetensors
    权重完全一致，无需任何键名映射。
    Subclassing :class:`DBSTIGER` directly keeps state-dict key names exactly
    aligned with the official safetensors weights, so no key remapping is needed.

    Attributes:
        stems (list): stem 名称列表，顺序与模型输出维度一致 / Stem names in
            model output dimension order.
    """

    # 供分块推理引擎解析 stem 名称；实例化时用构造参数覆盖默认值。
    # Read by the chunked inference engine when resolving stem names;
    # the constructor overwrites this default with the configured value.
    stems = DBS_TIGER_STEMS

    def forward(self, batch: torch.Tensor) -> torch.Tensor:
        """
        执行多声道分批次前向分离。
        Run the batched multi-channel separation forward pass.

        模型本身是单声道网络；这里把 batch 与 channel 维展平，使每个声道
        独立通过单声道模型，再把输出恢复为带声道维度的四 stem 维排列。
        The model itself is a mono network; the batch and channel dimensions
        are flattened so each channel passes through the mono model
        independently, and the output is restored with the channel dimension.

        Params：
            batch (torch.Tensor): 形状为 ``(batch, channels, time)`` 的音频张量 /
                Audio tensor with shape ``(batch, channels, time)``.

        Returns:
            torch.Tensor: 形状为 ``(batch, stems, channels, time)`` 的分离结果 /
                Separated tensor with shape ``(batch, stems, channels, time)``.
        """
        if not isinstance(batch, torch.Tensor):
            raise TypeError("DBS-TIGER adapter input must be a tensor")
        if batch.ndim != 3:
            raise ValueError("DBS-TIGER adapter input must have shape (batch, channels, time)")

        batch_size, channels, n_samples = batch.shape
        mono = batch.reshape(batch_size * channels, 1, n_samples)

        # 上游 forward 在 return_aux=False 时直接返回 (batch, sources, time) 张量。
        # The upstream forward returns a (batch, sources, time) tensor directly
        # when return_aux=False.
        estimate = super().forward(mono)
        if isinstance(estimate, (tuple, list)):
            estimate = estimate[0]
        if estimate.ndim != 3:
            raise RuntimeError(f"Unexpected DBS-TIGER inner output shape: {tuple(estimate.shape)}")

        stems = int(estimate.shape[1])
        restored = estimate.reshape(batch_size, channels, stems, n_samples)
        return restored.permute(0, 2, 1, 3)
