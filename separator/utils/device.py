# -*- coding: utf-8 -*-
"""
统一计算设备管理模块。
Unified computation device management for CPU, CUDA, Intel XPU and Apple MPS.
"""

from __future__ import annotations

from contextlib import nullcontext
from typing import Any, Optional, Sequence

import torch


def _get_device_index(device_ids: Any = None) -> int:
    """
    从 device_ids 中获取首选设备索引。

    Supports an integer, list or tuple. Defaults to device 0.
    """
    if device_ids is None:
        return 0

    if isinstance(device_ids, int):
        index = device_ids
    elif isinstance(device_ids, (list, tuple)):
        index = int(device_ids[0]) if device_ids else 0
    else:
        raise TypeError(
            "device_ids must be an integer, list, tuple or None; "
            f"got {type(device_ids).__name__}"
        )

    if index < 0:
        raise ValueError(f"Device index must not be negative: {index}")

    return index


def _make_accelerator_device(
    backend: Any,
    device_type: str,
    device_ids: Any = None,
) -> torch.device:
    """
    Validate an accelerator backend and construct its device.
    """
    index = _get_device_index(device_ids)
    count = int(backend.device_count())

    if count <= 0:
        raise RuntimeError(
            f"{device_type.upper()} reports available but has no devices."
        )

    if index >= count:
        raise ValueError(
            f"Requested {device_type}:{index}, "
            f"but only {count} device(s) are available."
        )

    return torch.device(f"{device_type}:{index}")


def resolve_device(
    force_cpu: bool = False,
    device_ids: Any = None,
) -> torch.device:
    """
    Automatically select the best available computation device.

    Priority:
        1. CUDA
        2. Intel XPU
        3. Apple MPS
        4. CPU

    Args:
        force_cpu: Force CPU execution when True.
        device_ids: Preferred accelerator device index or index list.

    Returns:
        torch.device: Selected computation device.
    """
    if force_cpu:
        return torch.device("cpu")

    if torch.cuda.is_available():
        return _make_accelerator_device(
            torch.cuda,
            "cuda",
            device_ids,
        )

    xpu_backend = getattr(torch, "xpu", None)
    if xpu_backend is not None and xpu_backend.is_available():
        return _make_accelerator_device(
            xpu_backend,
            "xpu",
            device_ids,
        )

    mps_backend = getattr(torch.backends, "mps", None)
    if mps_backend is not None and mps_backend.is_available():
        return torch.device("mps")

    return torch.device("cpu")


def get_device_name(device: Any) -> str:
    """
    Return the human-readable name of a computation device.
    """
    device = torch.device(device)

    if device.type == "cuda":
        return torch.cuda.get_device_name(device)

    if device.type == "xpu":
        return torch.xpu.get_device_name(device)

    if device.type == "mps":
        return "Apple Metal Performance Shaders"

    return "CPU"


def get_autocast_context(
    device: Any,
    enabled: bool = True,
    dtype: Optional[torch.dtype] = None,
):
    """
    Create a device-aware automatic mixed precision context.

    CUDA and XPU use FP16 by default to preserve the previous CUDA behavior.
    CPU and MPS use a regular null context unless a future backend-specific
    policy is introduced.

    Args:
        device: Target device or device string.
        enabled: Whether automatic mixed precision is enabled.
        dtype: Optional autocast dtype, such as torch.float16 or torch.bfloat16.

    Returns:
        A PyTorch autocast context or nullcontext.
    """
    device = torch.device(device)

    if not enabled:
        return nullcontext()

    if device.type not in ("cuda", "xpu"):
        return nullcontext()

    if dtype is None:
        dtype = torch.float16

    return torch.autocast(
        device_type=device.type,
        dtype=dtype,
        enabled=True,
    )


def synchronize_device(device: Any) -> None:
    """
    Synchronize the selected accelerator.

    CPU and MPS require no synchronization through this helper.
    """
    device = torch.device(device)

    if device.type == "cuda":
        torch.cuda.synchronize(device)
    elif device.type == "xpu":
        torch.xpu.synchronize(device)


def is_accelerator_available(device: Any) -> bool:
    """
    Check whether a selected device is an available accelerator.
    """
    device = torch.device(device)

    if device.type == "cuda":
        return torch.cuda.is_available()

    if device.type == "xpu":
        return (
            hasattr(torch, "xpu")
            and torch.xpu.is_available()
        )

    if device.type == "mps":
        backend = getattr(torch.backends, "mps", None)
        return backend is not None and backend.is_available()

    return False
