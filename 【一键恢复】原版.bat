@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo [MUSE-UNBOUND] python not found. Install Python 3.10+ first.
  pause
  exit /b 1
)
python muse_patch.py --restore
set RC=%ERRORLEVEL%
echo.
if "%RC%"=="0" (echo [MUSE-UNBOUND] restored to original. Restart Muse AI.) else (echo [MUSE-UNBOUND] failed rc=%RC%. See output above.)
pause
exit /b %RC%
