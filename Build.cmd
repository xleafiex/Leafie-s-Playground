@echo off
setlocal DisableDelayedExpansion
where py.exe >nul 2>nul
if errorlevel 1 goto plain
py -3 -E -s -B "%~dp0build_local.py" %*
goto done
:plain
python -E -s -B "%~dp0build_local.py" %*
:done
set "result=%errorlevel%"
if "%~1"=="" pause
exit /b %result%
