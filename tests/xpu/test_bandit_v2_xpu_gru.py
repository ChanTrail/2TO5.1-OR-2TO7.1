# -*- coding: utf-8 -*-
"""Tests for Bandit v2 Intel XPU GRU precomputation and fallback."""

import unittest
import warnings
from unittest import mock

import torch
from torch import nn

from separator.models.bandit_v2 import xpu_gru
from separator.models.bandit_v2.tfmodel import ResidualRNN


def _tested_xpu_available():
    try:
        return (
            torch.xpu.is_available()
            and xpu_gru.xpu_gru_precompute_backend_available()
        )
    except Exception:
        return False


class TestXPUGRUPrecomputeContext(unittest.TestCase):

    def test_context_is_disabled_by_default(self):
        self.assertFalse(xpu_gru.is_xpu_gru_precompute_enabled())

    def test_context_restores_previous_value(self):
        self.assertFalse(xpu_gru.is_xpu_gru_precompute_enabled())

        with xpu_gru.xpu_gru_precompute_context(enabled=True):
            self.assertTrue(xpu_gru.is_xpu_gru_precompute_enabled())

        self.assertFalse(xpu_gru.is_xpu_gru_precompute_enabled())

    def test_context_can_be_disabled_during_inference(self):
        with xpu_gru.xpu_gru_precompute_context(enabled=True):
            self.assertTrue(xpu_gru.is_xpu_gru_precompute_enabled())

            xpu_gru.disable_xpu_gru_precompute_for_context()

            self.assertFalse(xpu_gru.is_xpu_gru_precompute_enabled())

        self.assertFalse(xpu_gru.is_xpu_gru_precompute_enabled())


class TestXPUGRUErrorClassification(unittest.TestCase):

    def test_recognizes_missing_fused_gru_kernel(self):
        error = RuntimeError(
            "Could not run 'aten::_thnn_fused_gru_cell' "
            "with arguments from the 'XPU' backend."
        )

        self.assertTrue(
            xpu_gru._is_missing_fused_gru_kernel_error(error)
        )

    def test_rejects_generic_out_of_memory_error(self):
        error = RuntimeError(
            "Allocation on device failed because the device is out of memory."
        )

        self.assertFalse(
            xpu_gru._is_missing_fused_gru_kernel_error(error)
        )

    def test_rejects_unrelated_operator_error(self):
        error = RuntimeError(
            "Could not run aten::some_other_operator on XPU."
        )

        self.assertFalse(
            xpu_gru._is_missing_fused_gru_kernel_error(error)
        )


class TestXPUGRUFallback(unittest.TestCase):

    def test_backend_error_falls_back_to_native_gru(self):
        module = ResidualRNN(
            emb_dim=8,
            rnn_dim=4,
            bidirectional=True,
            rnn_type="GRU",
        ).eval()

        x = torch.randn(1, 2, 5, 8)

        backend_error = xpu_gru.XPUGRUBackendError(
            "Simulated missing fused GRU kernel."
        )

        with (
            mock.patch(
                "separator.models.bandit_v2.tfmodel."
                "should_use_xpu_gru_precompute",
                return_value=True,
            ),
            mock.patch(
                "separator.models.bandit_v2.tfmodel.precomputed_gru",
                side_effect=backend_error,
            ),
            mock.patch.object(torch, "xpu", create=True) as fake_xpu,
            mock.patch.object(
                module.rnn,
                "forward",
                wraps=module.rnn.forward,
            ) as native_forward,
            warnings.catch_warnings(record=True) as caught,
        ):
            fake_xpu.synchronize = mock.Mock()
            warnings.simplefilter("always")

            with xpu_gru.xpu_gru_precompute_context(enabled=True):
                output = module(x)

                # The failure must disable optimization for subsequent
                # GRU modules and chunks in this same inference context.
                self.assertFalse(
                    xpu_gru.is_xpu_gru_precompute_enabled()
                )

            fake_xpu.synchronize.assert_called_once_with(torch.device("cpu"))
            native_forward.assert_called_once()

        self.assertEqual(tuple(output.shape), tuple(x.shape))
        self.assertTrue(torch.isfinite(output).all().item())

        fallback_warnings = [
            item for item in caught
            if "Falling back to native nn.GRU" in str(item.message)
        ]
        self.assertEqual(len(fallback_warnings), 1)

        # The outer context must restore its previous state.
        self.assertFalse(xpu_gru.is_xpu_gru_precompute_enabled())


@unittest.skipUnless(
    _tested_xpu_available(),
    "Requires the tested PyTorch 2.8.0 Intel XPU backend.",
)
class TestXPUGRUOnHardware(unittest.TestCase):

    def test_precomputed_output_matches_native_gru(self):
        torch.manual_seed(20261205)

        gru = nn.GRU(
            input_size=8,
            hidden_size=5,
            num_layers=1,
            batch_first=True,
            bidirectional=True,
        ).to("xpu").eval()

        x = torch.randn(
            2,
            129,
            8,
            device="xpu",
            dtype=torch.float32,
        )

        with torch.inference_mode():
            native = gru(x)[0]

            with xpu_gru.xpu_gru_precompute_context(enabled=True):
                self.assertTrue(
                    xpu_gru.should_use_xpu_gru_precompute(gru, x)
                )

                optimized = xpu_gru.precomputed_gru(gru, x)

        torch.testing.assert_close(
            optimized,
            native,
            rtol=1e-5,
            atol=1e-6,
        )

    def test_sequence_threshold_is_preserved(self):
        gru = nn.GRU(
            input_size=8,
            hidden_size=5,
            num_layers=1,
            batch_first=True,
            bidirectional=True,
        ).to("xpu").eval()

        short = torch.randn(
            2, 128, 8, device="xpu", dtype=torch.float32
        )
        long = torch.randn(
            2, 129, 8, device="xpu", dtype=torch.float32
        )

        with torch.inference_mode():
            with xpu_gru.xpu_gru_precompute_context(enabled=True):
                self.assertFalse(
                    xpu_gru.should_use_xpu_gru_precompute(gru, short)
                )
                self.assertTrue(
                    xpu_gru.should_use_xpu_gru_precompute(gru, long)
                )


if __name__ == "__main__":
    unittest.main()
