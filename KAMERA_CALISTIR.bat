@echo off
title Kirmizi Renk Tespiti - Gercek Zamanli KAMERA
color 0B
echo.
echo  ==========================================
echo   KIRMIZI RENK TESPITI - Kamera Modu
echo  ==========================================
echo.
echo  Kontroller:
echo    Q veya ESC  = Kapat
echo    SPACE       = Dondur / Devam
echo    S           = Ekran goruntusu kaydet
echo.
echo  Kameraniz aciliyor...
echo.
cd /d "%~dp0"
"C:\Program Files (x86)\Microsoft Visual Studio\Shared\Python39_64\python.exe" camera.py
echo.
echo  Program kapandi. Cikis icin bir tusa basin.
pause >nul
