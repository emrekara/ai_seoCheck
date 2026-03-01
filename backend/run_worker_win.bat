@echo off
REM Windows'ta Celery worker --pool=solo ile calistirilir (PermissionError onlenir)
cd /d "%~dp0"
if exist .venv\Scripts\activate.bat (
    call .venv\Scripts\activate.bat
)
celery -A app.worker worker --pool=solo --loglevel=info
