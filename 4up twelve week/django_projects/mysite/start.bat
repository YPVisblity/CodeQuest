@echo off
REM CodeQuest launcher: Django + Caddy + ngrok
REM Keep this file in mysite/ (same folder as manage.py and Caddyfile)
REM If Caddy cannot run (not installed, or blocked by Device Guard on school PCs),
REM Django listens on port 8000 by itself and ngrok still points to 8000.

cd /d "%~dp0"

REM ---- settings ----
REM Python: auto-detect conda env "pythonclean" (set PYTHON here to force a path)
set "PYTHON="
for %%P in (
    "%USERPROFILE%\anaconda3\envs\pythonclean\python.exe"
    "%USERPROFILE%\miniconda3\envs\pythonclean\python.exe"
    "%LOCALAPPDATA%\anaconda3\envs\pythonclean\python.exe"
    "%LOCALAPPDATA%\miniconda3\envs\pythonclean\python.exe"
    "C:\ProgramData\anaconda3\envs\pythonclean\python.exe"
    "C:\ProgramData\miniconda3\envs\pythonclean\python.exe"
) do if not defined PYTHON if exist %%P set "PYTHON=%%~P"
if not defined PYTHON (
    echo Cannot find conda env "pythonclean".
    echo Create it:  conda env create -f pythonclean.yaml
    echo or edit PYTHON in start.bat.
    pause
    exit /b 1
)
echo Python: %PYTHON%

REM Must match Caddyfile: ":8000" and "reverse_proxy 127.0.0.1:8001"
REM CADDY_PORT is the port ngrok connects to (Django uses it directly when Caddy is unavailable)
set "CADDY_PORT=8000"
set "DJANGO_PORT=8001"
REM Fixed ngrok domain, e.g. https://xxx.ngrok-free.dev  (empty = random URL)
set "NGROK_URL=https://makeshift-mothball-tactful.ngrok-free.dev"

echo [1/4] collectstatic
"%PYTHON%" manage.py collectstatic --noinput
if errorlevel 1 (
    echo collectstatic failed.
    pause
    exit /b 1
)

REM Can Caddy run on this computer? (fails if not installed or blocked by policy)
set "USE_CADDY="
call caddy version >nul 2>&1 && set "USE_CADDY=1"
if defined USE_CADDY goto with_caddy

echo.
echo Caddy cannot run on this computer - not installed, or blocked by Device Guard.
echo Django will listen on port %CADDY_PORT% directly; static files are served by Django.
echo.
echo [2/4] Django  127.0.0.1:%CADDY_PORT%
start "Django" cmd /k ""%PYTHON%" manage.py runserver 127.0.0.1:%CADDY_PORT%"
echo [3/4] Caddy   skipped
goto start_ngrok

:with_caddy
echo [2/4] Django  127.0.0.1:%DJANGO_PORT%
start "Django" cmd /k ""%PYTHON%" manage.py runserver 127.0.0.1:%DJANGO_PORT%"

echo [3/4] Caddy   :%CADDY_PORT%
start "Caddy" cmd /k "caddy run --config Caddyfile"

:start_ngrok
echo [4/4] ngrok   -^> %CADDY_PORT%
if "%NGROK_URL%"=="" (
    start "ngrok" cmd /k "ngrok http %CADDY_PORT%"
) else (
    start "ngrok" cmd /k "ngrok http %CADDY_PORT% --url %NGROK_URL%"
)

echo.
echo Local: http://127.0.0.1:%CADDY_PORT%
echo Close the Django / Caddy / ngrok windows to stop.
