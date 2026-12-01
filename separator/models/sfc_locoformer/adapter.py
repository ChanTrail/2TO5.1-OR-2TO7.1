# -*- coding: utf-8 -*-
"""
SFC-LoCoformer 项目推理接口适配器。
SFC-LoCoformer project inference-interface adapter.

该适配器按上游 merged_config.yaml 的超参数构造 CrossAttn 编码器/解码器与
BSLocoformer 主干，并包装成项目通用的张量推理接口：
输入 ``(batch, channels, time)``，输出 ``(batch, stems, channels, time)``。
This adapter constructs the CrossAttn encoder/decoder and BSLocoformer backbone
according to the upstream merged_config.yaml hyperparameters and wraps them into
the project's common tensor inference interface: input ``(batch, channels, time)``
and output ``(batch, stems, channels, time)``.
"""

from __future__ import annotations

import torch

from .bslocoformer import BSLocoformer
from .crossattn_enc_dec import CrossAttnDecoder, CrossAttnEncoder
from .model_wrapper import ModelWrapper

# SFC-LoCoformer DnR 权重的输出顺序；上游评估脚本按 est0/1/2 依次对齐
# speech/music/sfx 参考轨，且训练损失关闭了置换求解。
# Output order of the SFC-LoCoformer DnR weights; the upstream evaluation script
# aligns est0/1/2 with speech/music/sfx reference stems in order, and the
# training loss disables permutation solving.
SFC_LOCOFORMER_STEMS = ["speech", "music", "sfx"]


class SFCLocoformerAdapter(ModelWrapper):
    """
    适配项目张量推理接口的 SFC-LoCoformer。
    SFC-LoCoformer adapting the project tensor inference interface.

    直接继承上游 ``ModelWrapper`` 可保证 state_dict 键名与官方 checkpoint
    剥离一层 ``model.`` 前缀后完全一致。构造参数对应上游 merged_config.yaml
    中 medium 模型的超参数，small 模型仅需调整 ``emb_dim``/``d_inner`` 等尺寸参数。
    Inheriting the upstream ``ModelWrapper`` directly keeps state-dict key names
    exactly aligned with the official checkpoint after stripping one ``model.``
    prefix. Constructor parameters mirror the medium-model hyperparameters of the
    upstream merged_config.yaml; the small model only requires adjusting size
    parameters such as ``emb_dim``/``d_inner``.

    Attributes:
        stems (list): stem 名称列表，顺序与模型输出维度一致 / Stem names in
            model output dimension order.
    """

    stems = SFC_LOCOFORMER_STEMS

    def __init__(  # noqa: C901
        self,
        n_src: int = 3,
        emb_dim: int = 128,
        d_inner: int = 96,
        n_layers: int = 6,
        n_heads: int = 8,
        attention_dim: int = 128,
        ffn_hidden_dim: int = 192,
        enc_dec_heads: int = 4,
        n_bands: int = 64,
        band_config: str = "musical",
        n_fft: int = 2048,
        hop_length: int = 512,
        sample_rate: int = 44100,
        scaling: bool = True,
        css_segment_size: int = 12,
        css_shift_size: int = 6,
    ):
        """
        按上游配置构造完整的 SFC-LoCoformer 推理模型。
        Construct the complete SFC-LoCoformer inference model per the upstream config.

        Params：
            n_src (int): 分离音源数量 / Number of separated sources.
            emb_dim (int): 主干隐藏维度 / Hidden dimension of the backbone.
            d_inner (int): SFC 频带压缩内部维度 / Inner dimension of spectral-feature compression.
            n_layers (int): TF-Locoformer 块数量 / Number of TF-Locoformer blocks.
            n_heads (int): 主干自注意力头数 / Self-attention head count of the backbone.
            attention_dim (int): 注意力总维度 / Total attention dimension.
            ffn_hidden_dim (int): 每个 FFN 的隐藏维度 / Hidden dimension of each FFN.
            enc_dec_heads (int): 编码器/解码器交叉注意力头数 / Cross-attention head count of encoder/decoder.
            n_bands (int): SFC 频带数量 / Number of SFC bands.
            band_config (str): 频带划分配置 / Band-split configuration.
            n_fft (int): STFT 窗口大小 / STFT window size.
            hop_length (int): STFT hop 长度 / STFT hop length.
            sample_rate (int): 模型采样率 / Model sample rate.
            scaling (bool): 是否启用输入能量归一化 / Whether to enable input energy scaling.
            css_segment_size (int): 上游 CSS 分块秒数（本项目使用自己的分块引擎，仅为构造兼容保留）/
                Upstream CSS segment seconds (kept for construction compatibility; this project
                uses its own chunking engine).
            css_shift_size (int): 上游 CSS 平移秒数 / Upstream CSS shift seconds.
        """
        common = dict(
            d_inner=d_inner,
            d_model=emb_dim,
            n_chan=1,
            sample_rate=sample_rate,
            n_fft=n_fft,
            n_bands=n_bands,
            band_config=band_config,
            query_type="learnable",
            n_heads=enc_dec_heads,
            slope=[1, 1, 1, 1],
            learnable_slope=False,
            learnable_pos_bias=True,
            mask_outside_bands=False,
        )
        encoder = CrossAttnEncoder(**common)
        decoder = CrossAttnDecoder(**{**common, "n_src": n_src})

        # flash_attention 仅选择注意力计算后端而不改变权重；fp32 推理下
        # FLASH_ATTENTION 后端不可用，因此固定使用高效后端。
        # flash_attention only selects the attention compute backend without
        # changing weights; the FLASH_ATTENTION backend is unavailable for fp32
        # inference, so the efficient backend is always used.
        inner = BSLocoformer(
            encoder=encoder,
            decoder=decoder,
            n_src=n_src,
            n_chan=1,
            n_layers=n_layers,
            emb_dim=emb_dim,
            norm_type="rmsgroupnorm",
            num_groups=8,
            tf_order="ft",
            n_heads=n_heads,
            flash_attention=False,
            attention_dim=attention_dim,
            ffn_type=["swiglu_conv1d", "swiglu_conv1d"],
            ffn_hidden_dim=[ffn_hidden_dim, ffn_hidden_dim],
            conv1d_kernel=8,
            conv1d_shift=1,
            dropout=0.1,
            eps=1.0e-5,
        )
        super().__init__(
            model=inner,
            n_fft=n_fft,
            hop_length=hop_length,
            fs=sample_rate,
            scaling=scaling,
            css_segment_size=css_segment_size,
            css_shift_size=css_shift_size,
        )

    def forward(self, batch: torch.Tensor) -> torch.Tensor:
        """
        执行多声道分批次前向分离。
        Run the batched multi-channel separation forward pass.

        模型本身是单声道网络；这里把 batch 与 channel 维展平，使每个声道
        独立通过单声道模型。上游 ``ModelWrapper.forward`` 输出形状为
        ``(batch, stems, 1, time)``，恢复后排列为项目统一的四维格式。
        The model itself is a mono network; the batch and channel dimensions
        are flattened so each channel passes through the mono model
        independently. The upstream ``ModelWrapper.forward`` output has shape
        ``(batch, stems, 1, time)``, which is restored into the project's
        unified four-dimensional format.

        Params：
            batch (torch.Tensor): 形状为 ``(batch, channels, time)`` 的音频张量 /
                Audio tensor with shape ``(batch, channels, time)``.

        Returns:
            torch.Tensor: 形状为 ``(batch, stems, channels, time)`` 的分离结果 /
                Separated tensor with shape ``(batch, stems, channels, time)``.
        """
        if not isinstance(batch, torch.Tensor):
            raise TypeError("SFC-LoCoformer adapter input must be a tensor")
        if batch.ndim != 3:
            raise ValueError("SFC-LoCoformer adapter input must have shape (batch, channels, time)")

        batch_size, channels, n_samples = batch.shape
        mono = batch.reshape(batch_size * channels, 1, n_samples)

        estimate = super().forward(mono)
        if estimate.ndim != 4 or int(estimate.shape[2]) != 1:
            raise RuntimeError(f"Unexpected SFC-LoCoformer inner output shape: {tuple(estimate.shape)}")

        stems = int(estimate.shape[1])
        # (batch*channels, stems, 1, time) -> (batch, channels, stems, time) -> (batch, stems, channels, time)
        restored = estimate.squeeze(2).reshape(batch_size, channels, stems, n_samples)
        return restored.permute(0, 2, 1, 3)
