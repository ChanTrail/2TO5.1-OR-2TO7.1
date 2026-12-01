@echo off
chcp 65001 >nul
REM CPU 分离入口；实际逻辑位于 scripts\separate_cli.bat。
REM CPU separation entry point; the implementation lives in scripts\separate_cli.bat.
call "%~dp0..\scripts\separate_cli.bat" cpu
exit /b %errorlevel%
