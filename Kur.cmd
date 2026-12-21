@echo off
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
where py.exe >nul 2>nul
if errorlevel 1 goto use_python
py -3 "%~dp0kur.py" %*
set "YAMA_EXIT=%errorlevel%"
goto finish

:use_python
where python.exe >nul 2>nul
if errorlevel 1 goto no_python
python "%~dp0kur.py" %*
set "YAMA_EXIT=%errorlevel%"
goto finish

:no_python
echo Python 3.10 veya sonraki bir surum gerekli.
set "YAMA_EXIT=1"

:finish
pause
exit /b %YAMA_EXIT%
