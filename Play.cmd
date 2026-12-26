@echo off
cd /d "%~dp0"
title Orbit Arcade - Local Compiler
"tools\py\python.exe" -B "runner.py"
if errorlevel 1 pause
