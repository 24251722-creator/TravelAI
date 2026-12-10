@echo off
cd /d "%~dp0"
if exist "%USERPROFILE%\.local\bin\python3.15.exe" (
  "%USERPROFILE%\.local\bin\python3.15.exe" app.py
  goto done
)
where py >nul 2>&1
if not errorlevel 1 (
  py app.py
  goto done
)
python app.py
:done
pause
