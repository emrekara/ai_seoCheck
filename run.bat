@echo off
REM Tek komutla backend + frontend baslatir.
REM Backend: http://localhost:8000  |  Frontend: http://localhost:5173
REM Redis calisiyor olmali (Celery icin).

cd /d "%~dp0"

echo Backend baslatiliyor...
start "SEO Backend" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\activate && uvicorn app.main:app --reload --port 8000"

timeout /t 2 /nobreak >nul

echo Frontend baslatiliyor...
start "SEO Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo Backend ve Frontend ayakta. Iki ayri pencere acildi.
echo Frontend: http://localhost:5173  ^|  API: http://localhost:8000
echo.
pause
