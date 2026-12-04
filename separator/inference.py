# coding: utf-8
"""
音频源分离推理入口。
Audio source-separation inference entry point.

支持 BS-RoFormer 音乐六轨模型，以及 Bandit v2、DBS-TIGER、SFC-LoCoformer 影视剧三分离模型。
Supports BS-RoFormer music six-stem models and the Bandit v2, DBS-TIGER and
SFC-LoCoformer cinematic three-stem models.
"""

__author__ = "Roman Solovyev (ZFTurbo): https://github.com/ZFTurbo/"

import glob
import os
import sys
import time
import warnings

import librosa
import numpy as np
import soundfile as sf
import torch
import torch.nn as nn
from tqdm.auto import tqdm

# Using the embedded version of Python can also correctly import the utils module.
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)

# 以下本地 utils 导入必须位于 sys.path 调整后，因此保留有意的 E402。
# The local utils imports must stay after the sys.path adjustment, so E402 is intentional.
from utils.device import get_device_name, resolve_device  # noqa: E402
from utils.audio_utils import denormalize_audio, draw_spectrogram, normalize_audio  # noqa: E402
from utils.model_utils import (  # noqa: E402
    apply_tta,
    demix,
    load_inference_checkpoint_file,
    load_start_checkpoint,
    prefer_target_instrument,
)
from utils.settings import get_model_from_config, parse_args_inference  # noqa: E402

warnings.filterwarnings("ignore")


def run_folder(model, args, config, device, verbose: bool = False):  # noqa: C901
    """
    Process a folder of audio files for source separation.

    Parameters:
    ----------
    model : torch.nn.Module
        Pre-trained model for source separation.
    args : Namespace
        Arguments containing input folder, output folder, and processing options.
    config : Dict
        Configuration object with audio and inference settings.
    device : torch.device
        Device for model inference (CPU or CUDA).
    verbose : bool, optional
        If True, prints detailed information during processing. Default is False.
    """

    start_time = time.time()
    model.eval()

    mixture_paths = sorted(glob.glob(os.path.join(args.input_folder, "*.*")))
    sample_rate = getattr(config.audio, "sample_rate", 44100)

    print(f"Total files found: {len(mixture_paths)}. Using sample rate: {sample_rate}")

    instruments = prefer_target_instrument(config)[:]
    os.makedirs(args.store_dir, exist_ok=True)

    if not verbose:
        mixture_paths = tqdm(mixture_paths, desc="Total progress")

    if args.disable_detailed_pbar:
        detailed_pbar = False
    else:
        detailed_pbar = True

    for path in mixture_paths:
        print(f"Processing track: {path}")
        try:
            mix, sr = librosa.load(path, sr=sample_rate, mono=False)
        except Exception as e:
            print(f"Cannot read track: {format(path)}")
            print(f"Error message: {str(e)}")
            continue

        # If mono audio we must adjust it depending on model
        if len(mix.shape) == 1:
            mix = np.expand_dims(mix, axis=0)
            if "num_channels" in config.audio:
                if config.audio["num_channels"] == 2:
                    print("Convert mono track to stereo...")
                    mix = np.concatenate([mix, mix], axis=0)
        elif len(mix.shape) == 2 and mix.shape[0] == 2:
            # Bandit v2 等配置没有 model 段；只有显式声明 stereo=false 的模型才需要压成 mono。
            # Configs such as Bandit v2 have no model section; only models explicitly
            # declaring stereo=false need stereo-to-mono conversion.
            model_config = getattr(config, "model", {})
            if "stereo" in model_config and not model_config["stereo"]:
                print("Converted stereo to mono to match config requirements")
                mix = np.mean(mix, axis=0, keepdims=True)

        mix_orig = mix.copy()
        if "normalize" in config.inference:
            if config.inference["normalize"] is True:
                mix, norm_params = normalize_audio(mix)

        waveforms_orig = demix(config, model, mix, device, model_type=args.model_type, pbar=detailed_pbar)

        if args.use_tta:
            waveforms_orig = apply_tta(config, model, mix, waveforms_orig, device, args.model_type)

        if args.extract_instrumental:
            instr = "vocals" if "vocals" in instruments else instruments[0]
            waveforms_orig["instrumental"] = mix_orig - waveforms_orig[instr]
            if "instrumental" not in instruments:
                instruments.append("instrumental")

        file_name = os.path.splitext(os.path.basename(path))[0]

        output_dir = os.path.join(args.store_dir, file_name)
        os.makedirs(output_dir, exist_ok=True)

        for instr in instruments:
            estimates = waveforms_orig[instr]
            if "normalize" in config.inference:
                if config.inference["normalize"] is True:
                    estimates = denormalize_audio(estimates, norm_params)

            codec = "flac" if getattr(args, "flac_file", False) else "wav"
            subtype = "PCM_16" if args.flac_file and args.pcm_type == "PCM_16" else "FLOAT"

            output_path = os.path.join(output_dir, f"{instr}.{codec}")
            sf.write(output_path, estimates.T, sr, subtype=subtype)
            if args.draw_spectro > 0:
                output_img_path = os.path.join(output_dir, f"{instr}.jpg")
                draw_spectrogram(estimates.T, sr, args.draw_spectro, output_img_path)

    print(f"Elapsed time: {time.time() - start_time:.2f} seconds.")


def proc_folder(dict_args):
    args = parse_args_inference(dict_args)
    device = resolve_device(
        force_cpu=args.force_cpu,
        device_ids=args.device_ids,
    )

    print(f"Using device: {device} ({get_device_name(device)})")

    model_load_start_time = time.time()

    # cuDNN benchmark is CUDA-specific; do not enable it for Intel XPU.
    if device.type == "cuda":
        torch.backends.cudnn.benchmark = True

    model, config = get_model_from_config(args.model_type, args.config_path)

    if args.start_check_point:
        # 按模型类型感知加载 checkpoint：支持 safetensors 格式与 SFC-LoCoformer 的 EMA 权重提取。
        # Model-type-aware checkpoint loading: supports the safetensors format and
        # EMA weight extraction for SFC-LoCoformer.
        checkpoint = load_inference_checkpoint_file(args.start_check_point, args.model_type, config)
        load_start_checkpoint(args, model, checkpoint, type_="inference")

    print("Instruments: {}".format(config.training.instruments))

    # DataParallel is retained for multi-CUDA inference only.
    # Intel XPU currently uses a single-device inference path.
    if (
        device.type == "cuda"
        and isinstance(args.device_ids, list)
        and len(args.device_ids) > 1
        and not args.force_cpu
    ):
        model = nn.DataParallel(model, device_ids=args.device_ids)

    model = model.to(device)

    print("Model load time: {:.2f} sec".format(time.time() - model_load_start_time))

    run_folder(model, args, config, device, verbose=True)


if __name__ == "__main__":
    proc_folder(None)
