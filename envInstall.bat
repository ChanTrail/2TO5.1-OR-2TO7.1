@echo off
chcp 65001 >nul
setlocal EnableExtensions

REM Conda 环境安装入口 / Conda environment setup entry point
REM 该脚本调用 scripts/setup_env.ps1 完成环境创建、依赖安装与验证。
REM This script invokes scripts/setup_env.ps1 to create the environment, install dependencies, and validate it.

set "ROOT=%~dp0"
set "PS_EXE="

where pwsh >nul 2>nul
if %errorlevel%==0 (
    set "PS_EXE=pwsh"
) else (
    set "PS_EXE=powershell"
)

if not exist "%ROOT%scripts\setup_env.ps1" (
    echo 缺少环境安装脚本 scripts\setup_env.ps1。
    echo Missing environment setup script scripts\setup_env.ps1.
    pause
    exit /b 1
)

"%PS_EXE%" -NoProfile -ExecutionPolicy Bypass -File "%ROOT%scripts\setup_env.ps1" %*
if errorlevel 1 goto error

echo 环境安装流程已完成。
echo Environment setup completed.
exit /b 0

:error
echo 环境安装失败，请根据上方日志排查问题；网络不稳定时可尝试：
echo Environment setup failed. If the network is unstable, retry with a proxy:
echo   envInstall.bat -UseProxy
pause
exit /b 1
