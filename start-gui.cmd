@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto check
echo Preparing the project environment...
python -m venv .venv || goto failed
:check
"%PY%" -c "import tkinter" || goto failed
"%PY%" -c "import graphviz" 2>nul && goto launch
echo Installing packages from requirements.txt ...
"%PY%" -m pip install -r requirements.txt || goto failed
:launch
"%PY%" gui.py || goto failed
exit /b 0
:failed
echo Cannot start Mini-C. See README.md and the error above.
pause
exit /b 1
