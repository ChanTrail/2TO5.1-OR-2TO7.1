# -*- coding: utf-8 -*-
"""
Intel XPU long-sequence GRU input-projection precomputation.

This is an inference-only optimization validated on:
    PyTorch 2.8.0+xpu
    Intel Arc XPU
    FP32
    One-layer bidirectional batch-first GRU

The implementation uses the private ATen operator
``_thnn_fused_gru_cell``. It is deliberately version-gated.
Unsupported configurations always retain the native PyTorch GRU path.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
from typing import Iterator

import torch
import torch.nn.functional as F
from torch import nn


_TESTED_TORCH_VERSION = "2.8.0"
_DEFAULT_MIN_SEQUENCE_LENGTH = 128


class XPUGRUBackendError(RuntimeError):
    """The private fused GRU operator is unavailable for this XPU execution."""


def _is_missing_fused_gru_kernel_error(exc: BaseException) -> bool:
    """
    Recognize only errors explicitly associated with the private fused GRU op.

    This deliberately does not classify generic OOM, device-lost, or unrelated
    runtime errors as recoverable backend-availability errors.
    """
    message = str(exc).lower()

    if "_thnn_fused_gru_cell" not in message:
        return False

    markers = (
        "not implemented",
        "could not run",
        "couldn't run",
        "no kernel",
        "no such operator",
        "not available",
        "not supported",
        "does not have a kernel",
        "doesn't have a kernel",
    )

    return any(marker in message for marker in markers)


_PRECOMPUTE_ENABLED = ContextVar(
    "bandit_v2_xpu_gru_precompute_enabled",
    default=False,
)


def is_xpu_gru_precompute_enabled() -> bool:
    """Return whether the current inference context enables this optimization."""
    return bool(_PRECOMPUTE_ENABLED.get())


def disable_xpu_gru_precompute_for_context() -> None:
    """
    Disable precomputation in the current inference context.

    The enclosing xpu_gru_precompute_context() restores its original value
    when that inference request exits.
    """
    _PRECOMPUTE_ENABLED.set(False)


@contextmanager
def xpu_gru_precompute_context(
    enabled: bool = True,
) -> Iterator[None]:
    """
    Temporarily enable the optimization in the current execution context.

    ContextVar prevents one inference request from permanently changing model
    attributes or unintentionally affecting another concurrent request.
    """
    token = _PRECOMPUTE_ENABLED.set(bool(enabled))
    try:
        yield
    finally:
        _PRECOMPUTE_ENABLED.reset(token)


def _get_fused_gru_cell():
    """Return the tested private ATen GRU cell operator, or None."""
    try:
        return torch.ops.aten._thnn_fused_gru_cell.default
    except (AttributeError, RuntimeError):
        return None


@lru_cache(maxsize=1)
def xpu_gru_precompute_backend_available() -> bool:
    """
    Check whether the exact tested PyTorch/XPU operator combination exists.

    Fail closed on other PyTorch versions because this implementation depends
    on a private ATen operator rather than a stable public API.
    """
    version = str(torch.__version__).split("+", 1)[0]

    if version != _TESTED_TORCH_VERSION:
        return False

    xpu_backend = getattr(torch, "xpu", None)

    if xpu_backend is None:
        return False

    try:
        if not xpu_backend.is_available():
            return False
    except Exception:
        return False

    return _get_fused_gru_cell() is not None


def should_use_xpu_gru_precompute(
    gru: nn.Module,
    x: torch.Tensor,
    min_sequence_length: int = _DEFAULT_MIN_SEQUENCE_LENGTH,
) -> bool:
    """
    Decide whether the precomputed GRU path is safe for this invocation.

    Requirements:
      - Explicitly enabled inference context.
      - torch.inference_mode() is active.
      - Eval-mode, one-layer, bidirectional nn.GRU.
      - XPU FP32 input and FP32 model parameters.
      - No XPU autocast.
      - Sequence length greater than the configured threshold.
      - Tested PyTorch 2.8.0 XPU operator is available.
    """
    if not is_xpu_gru_precompute_enabled():
        return False

    if not isinstance(gru, nn.GRU):
        return False

    if gru.training:
        return False

    if torch.is_grad_enabled():
        return False

    if not torch.is_inference_mode_enabled():
        return False

    if x.ndim != 3:
        return False

    if x.device.type != "xpu":
        return False

    if x.dtype != torch.float32:
        return False

    try:
        if torch.is_autocast_enabled("xpu"):
            return False
    except (TypeError, RuntimeError):
        # Fail closed if the runtime cannot report XPU autocast state.
        return False

    if gru.num_layers != 1:
        return False

    if not gru.bidirectional:
        return False

    if not gru.batch_first:
        return False

    if not gru.bias:
        return False

    if x.shape[1] <= int(min_sequence_length):
        return False

    if x.shape[2] != gru.input_size:
        return False

    for parameter in gru.parameters():
        if parameter.device != x.device:
            return False
        if parameter.dtype != torch.float32:
            return False

    if not xpu_gru_precompute_backend_available():
        return False

    return True


def precomputed_gru(
    gru: nn.GRU,
    x: torch.Tensor,
) -> torch.Tensor:
    """
    Run a one-layer bidirectional GRU with precomputed input projections.

    Input:
        x: (batch, sequence, input_size)

    Output:
        (batch, sequence, hidden_size * 2)

    This function must only be called after
    should_use_xpu_gru_precompute() returns True.
    """
    if not should_use_xpu_gru_precompute(gru, x):
        raise RuntimeError(
            "Precomputed XPU GRU was called outside its supported "
            "FP32 inference configuration."
        )

    batch, seq_len, input_size = x.shape
    hidden_size = gru.hidden_size

    fused_cell = _get_fused_gru_cell()

    if fused_cell is None:
        raise XPUGRUBackendError(
            "The tested ATen fused GRU cell operator is unavailable."
        )

    # Convert batch-first input into a contiguous sequence-first matrix.
    x_seq = x.transpose(0, 1).contiguous()

    flat_input = x_seq.reshape(
        seq_len * batch,
        input_size,
    )

    direction_outputs = []

    for suffix in ("", "_reverse"):
        w_ih = getattr(gru, "weight_ih_l0" + suffix)
        w_hh = getattr(gru, "weight_hh_l0" + suffix)
        b_ih = getattr(gru, "bias_ih_l0" + suffix)
        b_hh = getattr(gru, "bias_hh_l0" + suffix)

        # Calculate input projection for all timesteps in one matrix multiply.
        input_gates = F.linear(
            flat_input,
            w_ih,
            bias=None,
        ).reshape(
            seq_len,
            batch,
            hidden_size * 3,
        )

        hidden = x.new_zeros(
            (batch, hidden_size)
        )

        outputs = [None] * seq_len

        if suffix == "":
            indices = range(seq_len)
        else:
            indices = range(seq_len - 1, -1, -1)

        for timestep in indices:
            hidden_gates = F.linear(
                hidden,
                w_hh,
                bias=None,
            )

            try:
                result = fused_cell(
                    input_gates[timestep],
                    hidden_gates,
                    hidden,
                    b_ih,
                    b_hh,
                )
            except RuntimeError as exc:
                if _is_missing_fused_gru_kernel_error(exc):
                    raise XPUGRUBackendError(
                        "The XPU fused GRU cell kernel is unavailable. "
                        "Native GRU fallback will be attempted."
                    ) from exc
                raise

            hidden = result[0]
            outputs[timestep] = hidden

        direction_outputs.append(
            torch.stack(outputs, dim=1)
        )

        del input_gates

    return torch.cat(
        direction_outputs,
        dim=-1,
    )
