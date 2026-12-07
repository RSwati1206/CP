@echo off
title BizConnect Portal - Public Share Link
echo ========================================================
echo   BizConnect - Starting Server ^& Public Share Tunnel
echo ========================================================
echo.
echo [1/3] Building frontend production bundle...
call npm --prefix frontend run build
if errorlevel 1 (
    echo Frontend build failed!
    pause
    exit /b 1
)

echo.
echo [2/3] Starting Flask backend (serving API + Frontend on port 5000)...
start "BizConnect Server" /min cmd /c "python backend/app.py"
timeout /t 3 /nobreak > nul

echo.
echo [3/3] Creating public HTTPS link via Cloudflare Tunnel...
echo Look for the https://....trycloudflare.com link below and share it!
echo Keep this window open while your friend views the site.
echo.
where cloudflared >nul 2>nul
if %errorlevel%==0 (
    cloudflared tunnel --url http://127.0.0.1:5000
) else if exist "%ProgramFiles(x86)%\cloudflared\cloudflared.exe" (
    "%ProgramFiles(x86)%\cloudflared\cloudflared.exe" tunnel --url http://127.0.0.1:5000
) else (
    "%ProgramFiles%\cloudflared\cloudflared.exe" tunnel --url http://127.0.0.1:5000
)
pause
