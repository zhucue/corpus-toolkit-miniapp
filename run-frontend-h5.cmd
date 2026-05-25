@echo off
cd /d "%~dp0frontend"
".\node_modules\.bin\uni.CMD" -p h5 --host 127.0.0.1 --port 8088
