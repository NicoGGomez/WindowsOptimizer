
@echo off
setlocal

cd /d "%~dp0"

echo ======================================
echo          WINDOWS OPTIMIZER
echo ======================================
echo.

where python >nul 2>nul

if errorlevel 1 (
    echo ERROR: No se encontro Python.
    pause
    exit /b 1
)

echo Limpiando compilaciones anteriores...

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist WindowsOptimizer.spec del /q WindowsOptimizer.spec

echo.
echo Compilando Windows Optimizer...
echo.

python -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --windowed ^
    --onedir ^
    --name WindowsOptimizer ^
    --icon=assets\windowsOptimizer.ico ^
    --add-data "assets\windowsOptimizer.ico;assets" ^
    main.py

if errorlevel 1 goto error

set "EXE_PATH=%CD%\dist\WindowsOptimizer\WindowsOptimizer.exe"

if not exist "%EXE_PATH%" goto error

echo.
echo Creando acceso directo...

powershell -NoProfile -ExecutionPolicy Bypass -Command "$desktop=[Environment]::GetFolderPath('Desktop'); $shell=New-Object -ComObject WScript.Shell; $shortcut=$shell.CreateShortcut((Join-Path $desktop 'Windows Optimizer.lnk')); $shortcut.TargetPath='%EXE_PATH%'; $shortcut.WorkingDirectory='%CD%\dist\WindowsOptimizer'; $shortcut.IconLocation='%EXE_PATH%,0'; $shortcut.Save()"

if errorlevel 1 goto error

echo.
echo ======================================
echo   COMPILACION FINALIZADA CORRECTAMENTE
echo ======================================
echo.
echo Ejecutable: dist\WindowsOptimizer\WindowsOptimizer.exe
echo Acceso directo actualizado.
echo.

pause
exit /b 0

:error
echo.
echo ERROR DURANTE LA COMPILACION.
pause
exit /b 1
