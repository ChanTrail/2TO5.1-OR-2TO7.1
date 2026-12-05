@echo off
chcp 65001 >nul
setlocal EnableExtensions
set "PYTHONUTF8=1"

REM Stereo to 5.1/7.1 mixer launcher
REM Prefer Intel XPU portable environment, then CUDA/source or legacy Python.

set "ROOT=%~dp0"
set "XPU_ENV=%ROOT%.conda-xpu"
set "CONDA_ENV=%ROOT%.conda"
set "PYTHON_EXE="
set "RUNTIME_ENV="

if exist "%XPU_ENV%\python.exe" (
    set "PYTHON_EXE=%XPU_ENV%\python.exe"
    set "RUNTIME_ENV=%XPU_ENV%"
) else if exist "%CONDA_ENV%\python.exe" (
    set "PYTHON_EXE=%CONDA_ENV%\python.exe"
    set "RUNTIME_ENV=%CONDA_ENV%"
) else if exist "%ROOT%Python\python.exe" (
    set "PYTHON_EXE=%ROOT%Python\python.exe"
    set "RUNTIME_ENV=%ROOT%Python"
) else (
    echo 未找到可用的 Python 环境。请检查环境是否完整。
    echo No usable Python environment was found. Check that the environment is complete.
    pause
    exit /b 1
)

set "PATH=%RUNTIME_ENV%;%RUNTIME_ENV%\Library\bin;%RUNTIME_ENV%\Scripts;%PATH%"

echo 使用 Python / Using Python: "%PYTHON_EXE%"
echo 检查计算设备 / Checking compute backend...
"%PYTHON_EXE%" -X utf8 -c "import torch; x=getattr(torch,'xpu',None); ok=bool(x is not None and x.is_available()); print('PyTorch:',torch.__version__); print('CUDA available:',torch.cuda.is_available()); print('Intel XPU:',x.get_device_name(0) if ok else 'Unavailable (CPU fallback if no other accelerator)')"
if errorlevel 1 (
    echo [WARN] Unable to query accelerator status. The application will still try to start.
)

if not exist "%ROOT%frontend\dist\index.html" (
    echo 未找到 Vue 前端构建产物，正在安装并构建前端...
    echo Vue frontend build output was not found. Installing dependencies and building the frontend...
    where pnpm >nul 2>nul
    if errorlevel 1 (
        echo 未找到 pnpm。请先安装 Node.js 与 pnpm，然后运行 pnpm -C frontend install ^&^& pnpm -C frontend build。
        echo pnpm was not found. Install Node.js and pnpm, then run pnpm -C frontend install ^&^& pnpm -C frontend build.
        pause
        exit /b 1
    )
    call pnpm -C "%ROOT%frontend" install
    if errorlevel 1 goto error
    call pnpm -C "%ROOT%frontend" build
    if errorlevel 1 goto error
)

"%PYTHON_EXE%" -X utf8 "%ROOT%main.py" %*
if errorlevel 1 goto error

exit /b 0

:error
echo 程序执行失败，请根据上方日志排查问题。
echo The application failed. Check the log output above for details.
pause
exit /b 1
