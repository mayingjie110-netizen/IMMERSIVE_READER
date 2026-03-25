@echo off
setlocal enabledelayedexpansion

echo [1/3] Cleaning up old build artifacts...
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build
if exist ImmersiveReader.spec del /q ImmersiveReader.spec

echo [2/3] Checking frontend build...
if not exist frontend\dist (
    echo Error: frontend\dist not found. Please run "npm run build" in frontend folder first.
    exit /b 1
)

echo [3/3] Starting PyInstaller packaging (One-file mode)...
:: The command for CMD
pyinstaller --onefile ^
            --noconsole ^
            --name "ImmersiveReader" ^
            --add-data "frontend/dist;frontend/dist" ^
            --paths "backend" ^
            --collect-all "uvicorn" ^
            --collect-all "jieba" ^
            --hidden-import "pydantic_core._pydantic_core" ^
            backend/app/main.py

if %ERRORLEVEL% equ 0 (
    echo.
    echo Packaging Success!
    echo Executable location: dist\ImmersiveReader.exe
) else (
    echo.
    echo Packaging failed. Please check the logs.
)

pause
