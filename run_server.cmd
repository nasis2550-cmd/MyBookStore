@echo off
setlocal enabledelayedexpansion
set "ROOT=%~dp0"
set "APP=%ROOT%app.py"

rem Use system "python" directly for running app.py
set "PYTHON=python"
set "PYTHON_IS_FILE=0"

set "PORT=%PORT%"
if "%PORT%"=="" set "PORT=8080"
set FLASK_DEBUG=0
set FLASK_ENV=production
echo [run_server] Serving %APP% on http://localhost:%PORT% (Ctrl+C to stop)
echo [run_server] Using Python: %PYTHON%

:run
if "%PYTHON_IS_FILE%"=="1" (
  "%PYTHON%" "%APP%"
) else (
  call %PYTHON% "%APP%"
)
set "EXIT_CODE=%ERRORLEVEL%"
if %EXIT_CODE% EQU 0 (
  echo [run_server] Server stopped normally.
  goto :eof
)
echo [run_server] Server exited with code %EXIT_CODE%. Restarting in 5 seconds...
timeout /t 5 >nul
goto :run

exit /b 0

:tryPython
set "CAND=%~1"
if "%CAND%"=="" goto :eof
if exist "%CAND%" (
  "%CAND%" --version >nul 2>&1 || goto :eof
  set "PYTHON=%CAND%"
  set "PYTHON_IS_FILE=1"
  goto :eof
)
call %CAND% --version >nul 2>&1 || goto :eof
set "PYTHON=%CAND%"
set "PYTHON_IS_FILE=0"
goto :eof
