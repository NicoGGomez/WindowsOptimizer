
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

if not exist version.txt (
    echo ERROR: No se encontro version.txt.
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
    --add-data "version.txt;." ^
    main.py

if errorlevel 1 goto error

set "EXE_PATH=%CD%\dist\WindowsOptimizer\WindowsOptimizer.exe"

if not exist "%EXE_PATH%" goto error

echo.
echo ======================================
echo   COMPILACION FINALIZADA CORRECTAMENTE
echo ======================================
echo.
echo Ejecutable: dist\WindowsOptimizer\WindowsOptimizer.exe
echo.

pause
exit /b 0

:error
echo.
echo ERROR DURANTE LA COMPILACION.
pause
exit /b 1
