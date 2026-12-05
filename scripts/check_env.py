# -*- coding: utf-8 -*-
"""
Conda 开发环境验证脚本 / Conda development environment validation script

该脚本检查 Python 版本、核心依赖、FFmpeg、CUDA/XPU 后端以及项目关键文件。
This script checks the Python version, core dependencies, CUDA/XPU backends, FFmpeg,
and required project files.
"""

from __future__ import annotations

import argparse
import importlib
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

CORE_MODULES: Dict[str, str] = {
    "flask": "Flask",
    "pydub": "pydub",
    "numpy": "NumPy",
    "soundfile": "SoundFile",
    "torch": "PyTorch",
    "torchaudio": "TorchAudio",
    "torchvision": "TorchVision",
    "librosa": "librosa",
    "audiomentations": "audiomentations",
    "matplotlib": "matplotlib",
    "tqdm": "tqdm",
    "pedalboard": "pedalboard",
    "auraloss": "auraloss",
    "ml_collections": "ml-collections",
    "torch_log_wmse": "torch-log-wmse",
    "loralib": "loralib",
    "omegaconf": "omegaconf",
    "einops": "einops",
    "beartype": "beartype",
    "rotary_embedding_torch": "rotary-embedding-torch",
    "hyper_connections": "hyper-connections",
    "wandb": "Weights & Biases",
    # DBS-TIGER 官方权重的 safetensors 格式加载 / safetensors loading for official DBS-TIGER weights
    "safetensors": "safetensors",
}

# SageAttention 是可选的 CUDA 优化；XPU 与 CPU 可使用 PyTorch 原生 SDPA。
# SageAttention is an optional CUDA optimization; XPU and CPU use PyTorch native SDPA.
OPTIONAL_MODULES: Dict[str, str] = {
    "sageattention": "SageAttention",
}

REQUIRED_PROJECT_FILES: Tuple[str, ...] = (
    "main.py",
    "web_mixer.py",
    "requirements-xpu.txt",
    "environment-xpu.yml",
    "models.yaml",
    "frontend/package.json",
    "frontend/src/main.ts",
    "frontend/src/App.vue",
    "frontend/src/views/SetupView.vue",
    "frontend/src/views/MixerView.vue",
    "separator/inference.py",
    "separator/configs/BS-Rofo-SW-Fixed.yaml",
)


def sanitize_console_text(text: str) -> str:
    """
    将文本转换为可安全经过 Windows GBK 控制台与 ``conda run`` 转发的形式。
    Convert text into a form that can safely pass through Windows GBK consoles and ``conda run``.

    Params：
        text (str): 待输出文本 / Text to be printed.

    Returns：
        str: 无法被 GBK 编码的字符已替换为问号 / Text with characters unsupported by GBK replaced by question marks.
    """
    return text.encode("gbk", errors="replace").decode("gbk")


def parse_args() -> argparse.Namespace:
    """
    解析命令行参数 / Parse command-line arguments.

    Params：
        无 / None

    Returns：
        argparse.Namespace: 解析后的参数对象 / Parsed argument namespace.
    """
    parser = argparse.ArgumentParser(description="验证项目 Conda 环境 / Validate the project Conda environment")
    parser.add_argument(
        "--strict-cuda",
        action="store_true",
        help="要求 NVIDIA CUDA 设备必须可用 / Require an NVIDIA CUDA device",
    )
    parser.add_argument(
        "--require-xpu-build",
        action="store_true",
        help="要求 PyTorch 必须为 2.8.0+xpu / Require the PyTorch 2.8.0+xpu build",
    )
    parser.add_argument(
        "--require-xpu-device",
        action="store_true",
        help="要求 Intel XPU 设备可用并执行张量测试 / Require an available Intel XPU device and run a tensor test",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="项目根目录 / Project root directory",
    )
    return parser.parse_args()


def check_python_version() -> Tuple[bool, str]:
    """
    检查当前 Python 是否为项目要求的 3.12 版本。
    Check whether the current Python version is the required Python 3.12 release.

    Params：
        无 / None

    Returns：
        Tuple[bool, str]: 检查是否通过及说明消息 / Whether the check passed and a message.
    """
    version = sys.version_info
    version_text = f"{version.major}.{version.minor}.{version.micro}"
    if (version.major, version.minor) == (3, 12):
        return True, f"Python {version_text}（符合 cp312 依赖要求 / matches cp312 requirements）"
    return (
        False,
        f"Python {version_text}（需要 Python 3.12 / Python 3.12 is required）",
    )


def check_modules() -> Tuple[List[str], List[str]]:
    """
    检查核心 Python 模块与可选模块是否可导入。
    Check whether core and optional Python modules can be imported.

    Params：
        无 / None

    Returns：
        Tuple[List[str], List[str]]: 错误列表与警告列表 / Error and warning lists.
    """
    errors: List[str] = []
    warnings: List[str] = []

    for module_name, display_name in CORE_MODULES.items():
        try:
            importlib.import_module(module_name)
        except Exception as exc:  # noqa: BLE001 - 需要展示完整导入错误 / full import error is useful
            errors.append(f"{display_name} 导入失败 / import failed: {exc}")

    for module_name, display_name in OPTIONAL_MODULES.items():
        try:
            importlib.import_module(module_name)
        except Exception as exc:  # noqa: BLE001 - 可选依赖只警告 / optional dependencies only warn
            warnings.append(f"{display_name} 可选依赖不可用 / optional dependency unavailable: {exc}")

    return errors, warnings


def find_ffmpeg(repo_root: Path) -> str | None:
    """
    查找 FFmpeg 可执行文件，优先使用项目内 Conda 环境，其次检查 PATH。
    Find the FFmpeg executable, preferring the project-local Conda environment and then PATH.

    Params：
        repo_root (Path): 项目根目录路径 / Project root directory path.

    Returns：
        str | None: FFmpeg 路径；未找到时为 None / FFmpeg path, or None when missing.
    """
    candidates = [
        repo_root / ".conda-xpu" / "Library" / "bin" / "ffmpeg.exe",
        repo_root / ".conda-xpu" / "bin" / "ffmpeg",
        repo_root / ".conda" / "Library" / "bin" / "ffmpeg.exe",
        repo_root / ".conda" / "bin" / "ffmpeg",
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)

    # 非标准环境或手动安装场景下回退到 PATH。
    # Fall back to PATH for non-standard environments or manual installations.
    return shutil.which("ffmpeg")


def check_ffmpeg(repo_root: Path) -> Tuple[bool, str]:
    """
    检查 FFmpeg 是否可用并读取其版本。
    Check whether FFmpeg is available and read its version.

    Params：
        repo_root (Path): 项目根目录路径 / Project root directory path.

    Returns：
        Tuple[bool, str]: 检查是否通过及说明消息 / Whether the check passed and a message.
    """
    ffmpeg_path = find_ffmpeg(repo_root)
    if not ffmpeg_path:
        return False, "未找到 FFmpeg / FFmpeg was not found"

    try:
        # FFmpeg 在部分 Windows 环境中可能输出非 UTF-8 字节，因此手动解码并替换异常字符。
        # FFmpeg may emit non-UTF-8 bytes on some Windows systems, so decode manually and replace invalid characters.
        result = subprocess.run(
            [ffmpeg_path, "-version"],
            check=False,
            capture_output=True,
            timeout=10,
        )
    except Exception as exc:  # noqa: BLE001 - 需要报告执行异常 / execution errors must be reported
        return False, f"FFmpeg 执行失败 / FFmpeg execution failed: {exc}"

    stdout_text = result.stdout.decode("utf-8", errors="replace")
    stderr_text = result.stderr.decode("utf-8", errors="replace")

    if result.returncode != 0:
        return False, f"FFmpeg 返回错误 / FFmpeg returned an error: {stderr_text.strip()}"

    first_line = stdout_text.splitlines()[0] if stdout_text else "FFmpeg"
    return True, f"{first_line}（{ffmpeg_path}）"


def check_cuda(strict_cuda: bool) -> Tuple[List[str], List[str], List[str]]:
    """
    检查 PyTorch CUDA 可用性，并在可用时执行一次最小 CUDA 张量操作。
    Check PyTorch CUDA availability and run a minimal CUDA tensor operation when possible.

    Params：
        strict_cuda (bool): 是否将 CUDA 不可用视为错误 / Whether unavailable CUDA is an error.

    Returns：
        Tuple[List[str], List[str], List[str]]: 信息、警告与错误列表 / Info, warning, and error lists.
    """
    infos: List[str] = []
    warnings: List[str] = []
    errors: List[str] = []

    try:
        import torch
    except Exception as exc:  # noqa: BLE001 - torch 导入失败是关键错误 / torch import failure is critical
        errors.append(f"PyTorch 导入失败 / PyTorch import failed: {exc}")
        return infos, warnings, errors

    infos.append(f"PyTorch {torch.__version__}")
    cuda_build = getattr(torch.version, "cuda", None)
    infos.append(f"PyTorch CUDA 构建版本 / CUDA build version: {cuda_build or 'not included'}")

    if not torch.cuda.is_available():
        message = "未检测到 NVIDIA CUDA 设备；继续检查其他计算后端 / No NVIDIA CUDA device detected; checking other compute backends"
        if strict_cuda:
            errors.append(message)
        else:
            warnings.append(message)
        return infos, warnings, errors

    try:
        device_name = torch.cuda.get_device_name(0)
        test_tensor = torch.zeros(1, device="cuda") + 1
        torch.cuda.synchronize()
        infos.append(f"CUDA 设备 / CUDA device: {device_name}")
        infos.append(f"CUDA 最小张量测试通过 / Minimal CUDA tensor test passed: {int(test_tensor.item())}")
    except Exception as exc:  # noqa: BLE001 - CUDA 执行错误需要完整呈现 / CUDA execution errors need details
        errors.append(f"CUDA 张量测试失败 / CUDA tensor test failed: {exc}")

    return infos, warnings, errors


def check_xpu(
    require_xpu_build: bool,
    require_xpu_device: bool,
) -> Tuple[List[str], List[str], List[str]]:
    """
    检查 PyTorch Intel XPU 构建，并在有硬件时执行最小张量运算。
    Validate the PyTorch Intel XPU build and run a minimal tensor operation when hardware is available.
    """
    infos: List[str] = []
    warnings: List[str] = []
    errors: List[str] = []

    try:
        import torch
    except Exception as exc:  # noqa: BLE001
        errors.append(f"PyTorch 导入失败 / PyTorch import failed: {exc}")
        return infos, warnings, errors

    version = str(torch.__version__)
    infos.append(f"PyTorch build / PyTorch 构建: {version}")
    if require_xpu_build and version != "2.8.0+xpu":
        errors.append(
            "便携包必须使用 PyTorch 2.8.0+xpu；实际为 "
            f"{version} / Portable package requires PyTorch 2.8.0+xpu; found {version}"
        )

    backend = getattr(torch, "xpu", None)
    if backend is None:
        message = "当前 PyTorch 不包含 torch.xpu 接口 / This PyTorch build has no torch.xpu API"
        (errors if (require_xpu_build or require_xpu_device) else warnings).append(message)
        return infos, warnings, errors

    try:
        available = bool(backend.is_available())
    except Exception as exc:  # noqa: BLE001
        message = f"Intel XPU 初始化检查失败 / Intel XPU availability check failed: {exc}"
        (errors if require_xpu_device else warnings).append(message)
        return infos, warnings, errors

    if not available:
        if torch.cuda.is_available():
            infos.append("Intel XPU 不可用；当前可使用 NVIDIA CUDA / Intel XPU unavailable; NVIDIA CUDA is available")
        else:
            message = (
                "未检测到可用的 Intel XPU 设备；程序将回退到 CPU / "
                "No usable Intel XPU device detected; the application will fall back to CPU"
            )
            (errors if require_xpu_device else warnings).append(message)
        if require_xpu_device and not errors:
            errors.append("需要可用的 Intel XPU 设备 / An available Intel XPU device is required")
        return infos, warnings, errors

    try:
        device_name = backend.get_device_name(0)
        test_tensor = torch.ones((1,), device="xpu")
        backend.synchronize()
        result_value = int(test_tensor.item())
        if result_value != 1:
            raise RuntimeError(f"Unexpected XPU tensor result: {result_value}")
        infos.append(f"Intel XPU device / Intel XPU 设备: {device_name}")
        infos.append("Intel XPU 张量测试通过 / Intel XPU tensor smoke test passed")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Intel XPU 张量测试失败 / Intel XPU tensor test failed: {exc}")

    return infos, warnings, errors


def check_project_files(repo_root: Path) -> Tuple[List[str], List[str]]:
    """
    检查项目关键文件是否存在，并将模型权重缺失作为警告处理。
    Check required project files and treat missing model weights as warnings.

    Params：
        repo_root (Path): 项目根目录路径 / Project root directory path.

    Returns：
        Tuple[List[str], List[str]]: 错误列表与警告列表 / Error and warning lists.
    """
    errors: List[str] = []
    warnings: List[str] = []

    for relative_path in REQUIRED_PROJECT_FILES:
        if not (repo_root / relative_path).exists():
            errors.append(f"缺少项目文件 / Missing project file: {relative_path}")

    model_dir = repo_root / "separator" / "models"
    model_suffixes = ("*.ckpt", "*.pt", "*.pth", "*.bin", "*.safetensors")
    has_model_file = any(list(model_dir.glob(pattern)) for pattern in model_suffixes)
    if not has_model_file:
        warnings.append(
            "未找到模型权重；请从 HuggingFace 下载后才能执行实际音频分离 / "
            "No model weights found; download them from HuggingFace before real audio separation"
        )

    return errors, warnings


def main() -> int:
    """
    执行所有环境检查并输出汇总结果。
    Run all environment checks and print a summary.

    Params：
        无 / None

    Returns：
        int: 进程退出码，0 表示通过 / Process exit code; 0 means success.
    """
    args = parse_args()
    repo_root = args.repo_root.resolve()

    errors: List[str] = []
    warnings: List[str] = []
    infos: List[str] = []

    python_ok, python_message = check_python_version()
    (infos if python_ok else errors).append(python_message)

    module_errors, module_warnings = check_modules()
    errors.extend(module_errors)
    warnings.extend(module_warnings)

    ffmpeg_ok, ffmpeg_message = check_ffmpeg(repo_root)
    (infos if ffmpeg_ok else errors).append(ffmpeg_message)

    cuda_infos, cuda_warnings, cuda_errors = check_cuda(args.strict_cuda)
    infos.extend(cuda_infos)
    warnings.extend(cuda_warnings)
    errors.extend(cuda_errors)

    xpu_infos, xpu_warnings, xpu_errors = check_xpu(
        require_xpu_build=args.require_xpu_build,
        require_xpu_device=args.require_xpu_device,
    )
    infos.extend(xpu_infos)
    warnings.extend(xpu_warnings)
    errors.extend(xpu_errors)

    file_errors, file_warnings = check_project_files(repo_root)
    errors.extend(file_errors)
    warnings.extend(file_warnings)

    print("=" * 72)
    print("环境验证结果 / Environment validation result")
    print("=" * 72)

    for info in infos:
        print(sanitize_console_text(f"[信息/INFO] {info}"))
    for warning in warnings:
        print(sanitize_console_text(f"[警告/WARN] {warning}"))
    for error in errors:
        print(sanitize_console_text(f"[错误/ERROR] {error}"))

    if errors:
        print(sanitize_console_text("环境验证失败 / Environment validation failed"))
        return 1

    print(sanitize_console_text("环境验证通过 / Environment validation passed"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
