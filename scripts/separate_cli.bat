@echo off
chcp 65001 >nul
setlocal EnableExtensions

REM 音源分离命令行脚本 / Audio source-separation command-line script
REM 由 separator 目录中的 GPU/CPU 快捷脚本调用。
REM Invoked by the GPU/CPU shortcut scripts in the separator directory.

set "MODE=%~1"
set "ROOT=%~dp0.."
set "CONDA_ENV=%ROOT%\.conda"
set "PYTHON_EXE="
set "EXTRA_ARGS="

if /i "%MODE%"=="cpu" (
    set "EXTRA_ARGS=--force_cpu"
)

if exist "%CONDA_ENV%\python.exe" (
    set "PYTHON_EXE=%CONDA_ENV%\python.exe"
    REM 将 Conda 环境及 FFmpeg 所在目录加入 PATH / Add the Conda environment and FFmpeg directory to PATH
    set "PATH=%CONDA_ENV%;%CONDA_ENV%\Library\bin;%CONDA_ENV%\Scripts;%PATH%"
) else if exist "%ROOT%\Python\python.exe" (
    set "PYTHON_EXE=%ROOT%\Python\python.exe"
    REM 兼容旧版整合包 / Compatibility with legacy portable packages
    set "PATH=%ROOT%\Python;%ROOT%\Python\Library\bin;%ROOT%\Python\Scripts;%PATH%"
) else (
    echo 未找到可用的 Python 环境。请先运行 envInstall.bat 安装环境。
    echo No usable Python environment was found. Run envInstall.bat first.
    pause
    exit /b 1
)

pushd "%ROOT%\separator"
"%PYTHON_EXE%" -X utf8 inference.py --model_type bs_roformer --config_path configs/BS-Rofo-SW-Fixed.yaml --start_check_point models/BS-Rofo-SW-Fixed.ckpt --input_folder input --store_dir output --extract_instrumental %EXTRA_ARGS%
set "EXIT_CODE=%errorlevel%"
popd
exit /b %EXIT_CODE%
