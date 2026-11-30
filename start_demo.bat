@echo off
cd /d "%~dp0"
title BoersenRadar – Vorschau
start "" http://localhost:8000/?demo=1
python -m http.server 8000 --directory docs
pause
