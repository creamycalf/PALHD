@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\launch-yuhang.ps1"
if errorlevel 1 pause
