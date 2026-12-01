@echo off
chcp 65001 >nul
REM GPU 分离入口；实际逻辑位于 scripts\separate_cli.bat。
REM GPU separation entry point; the implementation lives in scripts\separate_cli.bat.
call "%~dp0..\scripts\separate_cli.bat" gpu
exit /b %errorlevel%
