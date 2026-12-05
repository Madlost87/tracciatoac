@echo off
setlocal
cd /d "%~dp0"
:menu
cls
echo AC TRACK EXPORTER - WINDOWS
echo.
echo 1. Apri il circuito demo in Blender
echo 2. Rigenera il circuito demo
echo 3. Esegui tutte le verifiche
echo 4. Mostra il piano di installazione in Assetto Corsa
echo 5. Apri Mizzole - Castagne via Bisano in Blender
echo 0. Chiudi
echo.
choice /C 123450 /N /M "Scegli: "
if errorlevel 6 exit /b
if errorlevel 5 goto realroad
if errorlevel 4 goto plan
if errorlevel 3 goto test
if errorlevel 2 goto demo
if errorlevel 1 goto blender
:realroad
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0windows.ps1" -Task RealRoad
goto menu
:blender
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0windows.ps1" -Task Blender
goto menu
:demo
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0windows.ps1" -Task Demo
pause
goto menu
:test
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0windows.ps1" -Task Test
pause
goto menu
:plan
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0windows.ps1" -Task Plan
pause
goto menu
