@echo off
chcp 65001 >nul
setlocal EnableExtensions

REM 立体声转 5.1/7.1 混音工具启动脚本 / Stereo to 5.1/7.1 mixer startup script
REM 优先使用项目内 Conda 环境，兼容旧版内置 Python 目录。
REM Prefer the project-local Conda environment while remaining compatible with the legacy bundled Python directory.

set "ROOT=%~dp0"
set "CONDA_ENV=%ROOT%.conda"
set "PYTHON_EXE="

if exist "%CONDA_ENV%\python.exe" (
    set "PYTHON_EXE=%CONDA_ENV%\python.exe"
    REM 将 Conda 环境及 FFmpeg 所在目录加入 PATH / Add the Conda environment and FFmpeg directory to PATH
    set "PATH=%CONDA_ENV%;%CONDA_ENV%\Library\bin;%CONDA_ENV%\Scripts;%PATH%"
) else if exist "%ROOT%Python\python.exe" (
    set "PYTHON_EXE=%ROOT%Python\python.exe"
    REM 兼容旧版整合包 / Compatibility with legacy portable packages
    set "PATH=%ROOT%Python;%ROOT%Python\Library\bin;%ROOT%Python\Scripts;%PATH%"
) else (
    echo 未找到可用的 Python 环境。请先运行 envInstall.bat 安装环境。
    echo No usable Python environment was found. Run envInstall.bat first.
    pause
    exit /b 1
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

echo 使用 Python / Using Python: "%PYTHON_EXE%"
"%PYTHON_EXE%" -X utf8 "%ROOT%main.py" %*
if errorlevel 1 goto error

exit /b 0

:error
echo 程序执行失败，请根据上方日志排查问题。
echo The application failed. Check the log output above for details.
pause
exit /b 1
