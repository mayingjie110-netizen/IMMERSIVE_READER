# Immersive Reader 一键打包脚本 (Windows)

Write-Host "正在清理旧的构建产物..." -ForegroundColor Cyan
if (Test-Path "dist") { Remove-Item -Recurse -Force "dist" }
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }

Write-Host "检查前端构建..." -ForegroundColor Cyan
if (!(Test-Path "frontend/dist")) {
    Write-Host "错误: 找不到 frontend/dist，请先在 frontend 目录下运行 npm run build" -ForegroundColor Red
    exit
}

Write-Host "开始执行 PyInstaller 打包 (单文件模式)..." -ForegroundColor Green
# 执行打包命令
pyinstaller --onefile `
            --noconsole `
            --name "ImmersiveReader" `
            --add-data "frontend/dist;frontend/dist" `
            --paths "backend" `
            --collect-all "uvicorn" `
            backend/app/main.py

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n打包成功！" -ForegroundColor Green
    Write-Host "可执行文件位置: dist/ImmersiveReader.exe" -ForegroundColor Yellow
} else {
    Write-Host "`n打包过程中出现错误，请检查日志。" -ForegroundColor Red
}
