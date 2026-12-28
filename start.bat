@echo off
title YouTube to MP3
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo First run: setting things up. This takes a minute...
  py -3 -m venv .venv || goto failed
)

rem YouTube changes often, so the downloader is updated on every start.
echo Checking for updates...
".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check --upgrade -r requirements.txt
if errorlevel 1 echo Could not update. Trying the installed version...

".venv\Scripts\python.exe" app.py || goto failed
exit /b 0

:failed
echo.
echo Something went wrong. The message above says what.
pause
exit /b 1