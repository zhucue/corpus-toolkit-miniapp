@echo off
if not exist "%~dp0.local-run" mkdir "%~dp0.local-run"
call "%~dp0run-frontend-h5.cmd" > "%~dp0.local-run\frontend-h5.log" 2>&1
