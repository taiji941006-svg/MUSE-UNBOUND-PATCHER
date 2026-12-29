@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo [MUSE-UNBOUND] python not found. Install Python 3.10+ first.
  pause
  exit /b 1
)
python muse_patch.py --auto
set RC=%ERRORLEVEL%
echo.
if "%RC%"=="0" (echo [MUSE-UNBOUND] patched. Restart Muse AI and open a NEW session.) else (echo [MUSE-UNBOUND] failed rc=%RC%. See output above.)
pause
exit /b %RC%
