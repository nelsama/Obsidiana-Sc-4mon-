@echo off
rem Editor de sprites de Obsidiana: arranca el servidor local y abre el navegador.
rem Cierra esta ventana (o Ctrl+C) para terminar.
cd /d "%~dp0"
title Editor de sprites - Obsidiana
python tools\editor_sprites.py
if errorlevel 1 pause
