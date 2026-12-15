@echo off
cd %~dp0\..
if exist .venv\Scripts\python.exe (set "PYEXE=.venv\Scripts\python.exe") else if exist venv\Scripts\python.exe (set "PYEXE=venv\Scripts\python.exe") else (
  echo No .venv or venv found. Run: python -m venv .venv
  exit /b 1
)
echo ==============================================================
echo RUNNING PYTEST WITH COVERAGE REPORT
echo ==============================================================
"%PYEXE%" -m pytest tests/test_intent_service.py tests/test_chatbot_api.py --cov=app.api.v1.chat --cov=app.services.intent_service --cov=app.services.chatbot_service --cov-report=html --cov-report=term
echo.
echo ==============================================================
echo DONE! Trình duyệt sẽ mở báo cáo coverage ngay bây giờ...
echo ==============================================================
start htmlcov\index.html
pause
