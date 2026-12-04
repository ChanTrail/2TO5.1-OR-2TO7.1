# -*- coding: utf-8 -*-
"""
Device-aware automatic mixed precision helpers for SFC-LoCoformer.
"""

from functools import wraps

import torch


def autocast_for_tensor_arg(dtype=torch.bfloat16, enabled=True):
    """
    Apply autocast using the device of the first tensor argument.

    CUDA and Intel XPU use the requested autocast dtype.
    CPU and other devices execute without autocast, matching the previous
    behavior when CUDA autocast was unavailable.
    """

    def decorator(fn):
        @wraps(fn)
        def wrapped(self, *args, **kwargs):
            tensor = next(
                (arg for arg in args if isinstance(arg, torch.Tensor)),
                None,
            )

            if tensor is None:
                tensor = next(
                    (
                        value
                        for value in kwargs.values()
                        if isinstance(value, torch.Tensor)
                    ),
                    None,
                )

            if tensor is None:
                return fn(self, *args, **kwargs)

            device_type = tensor.device.type

            if device_type in ("cuda", "xpu"):
                with torch.autocast(
                    device_type=device_type,
                    dtype=dtype,
                    enabled=enabled,
                ):
                    return fn(self, *args, **kwargs)

            return fn(self, *args, **kwargs)

        return wrapped

    return decorator
