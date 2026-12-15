@echo off
REM Run pytest using project virtualenv (.venv preferred, else venv).
cd /d %~dp0\..
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe -m pytest %*
  exit /b %ERRORLEVEL%
)
if exist venv\Scripts\python.exe (
  venv\Scripts\python.exe -m pytest %*
  exit /b %ERRORLEVEL%
)
echo No venv found. Create one:  python -m venv .venv
echo Then:  .venv\Scripts\python.exe -m pip install -r requirements.txt
exit /b 1
