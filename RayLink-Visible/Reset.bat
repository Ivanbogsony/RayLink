@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python ray.py --reset) else (py -3 ray.py --reset)
pause
