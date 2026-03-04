@echo off
title Kirmizi Renk Tespiti - Statik Goruntu
color 0A
echo.
echo  ==========================================
echo   KIRMIZI RENK TESPITI - Statik Goruntu
echo  ==========================================
echo.
echo  Baslatiliyor...
echo.
cd /d "%~dp0"
"C:\Program Files (x86)\Microsoft Visual Studio\Shared\Python39_64\python.exe" main.py
echo.
echo  Program kapandi. Cikis icin bir tusa basin.
pause >nul
