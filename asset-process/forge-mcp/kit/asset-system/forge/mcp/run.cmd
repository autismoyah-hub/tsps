@echo off
setlocal
set "FORGE_DIR=%~dp0.."

if defined OSRS_ADAPTER_PYTHON (
    if exist "%OSRS_ADAPTER_PYTHON%" (
        "%OSRS_ADAPTER_PYTHON%" -B "%FORGE_DIR%\mcp\server.py" %*
        exit /b %ERRORLEVEL%
    )
)
if defined VIRTUAL_ENV (
    if exist "%VIRTUAL_ENV%\Scripts\python.exe" (
        "%VIRTUAL_ENV%\Scripts\python.exe" -B "%FORGE_DIR%\mcp\server.py" %*
        exit /b %ERRORLEVEL%
    )
)
if exist "%FORGE_DIR%\.venv\Scripts\python.exe" (
    "%FORGE_DIR%\.venv\Scripts\python.exe" -B "%FORGE_DIR%\mcp\server.py" %*
    exit /b %ERRORLEVEL%
)
if exist "%FORGE_DIR%\..\.venv\Scripts\python.exe" (
    "%FORGE_DIR%\..\.venv\Scripts\python.exe" -B "%FORGE_DIR%\mcp\server.py" %*
    exit /b %ERRORLEVEL%
)

set "FOUND_PY="
call :probe_py "C:\Python313\python.exe"
if defined FOUND_PY goto :run_py
call :probe_py "C:\Python312\python.exe"
if defined FOUND_PY goto :run_py
call :probe_py "C:\Program Files\Python313\python.exe"
if defined FOUND_PY goto :run_py
call :probe_py "python"
if defined FOUND_PY goto :run_py
set "FOUND_PY=python"

:run_py
"%FOUND_PY%" -B "%FORGE_DIR%\mcp\server.py" %*
exit /b %ERRORLEVEL%

:probe_py
if not "%~1"=="python" (
    if not exist "%~1" exit /b 1
)
"%~1" -B -c "import numpy, PIL" >nul 2>&1
if not errorlevel 1 set "FOUND_PY=%~1"
exit /b 0
