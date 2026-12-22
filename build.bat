
@echo off
setlocal

cd /d "%~dp0"

echo ======================================
echo       WINDOWS OPTIMIZER
echo ======================================

where python >nul 2>nul

if errorlevel 1 (
    echo No se encontro Python.
    pause
    exit /b 1
)

python -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --windowed ^
    --onedir ^
    --name WindowsOptimizer ^
    --icon=assets\WindowsOptimizer.ico ^
    --add-data "assets\WindowsOptimizer.ico;assets" ^
    main.py

if errorlevel 1 goto error

python -m PyInstaller --noconfirm --clean --windowed --onedir --name WindowsOptimizer --collect-all PySide6 main.py

if errorlevel 1 goto error

set "EXE_PATH=%CD%\dist\WindowsOptimizer\WindowsOptimizer.exe"

if not exist "%EXE_PATH%" goto error

powershell -NoProfile -ExecutionPolicy Bypass -Command "$desktop=[Environment]::GetFolderPath('Desktop'); $shell=New-Object -ComObject WScript.Shell; $shortcut=$shell.CreateShortcut((Join-Path $desktop 'Windows Optimizer.lnk')); $shortcut.TargetPath='%EXE_PATH%'; $shortcut.WorkingDirectory='%CD%\dist\WindowsOptimizer'; $shortcut.Save()"

echo.
echo Ejecutable creado correctamente.
echo Acceso directo agregado al escritorio.
pause
exit /b 0

:error
echo Error durante la compilacion.
pause
exit /b 1
