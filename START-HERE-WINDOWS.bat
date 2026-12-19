@echo off
setlocal enabledelayedexpansion
title ELECTRA CODE
cd /d "%~dp0"
echo.
echo    ELECTRA CODE
echo    ============
echo.

rem Windows ships a fake "python" that only opens the Microsoft Store.
rem So a candidate only counts if it really runs and really reports Python 3.
set "PY="
for %%C in (py python python3) do (
    if not defined PY (
        for /f "delims=" %%O in ('%%C -c "import sys;print(sys.version_info[0])" 2^>nul') do (
            if "%%O"=="3" set "PY=%%C"
        )
    )
)

rem If the Store alias is shadowing a real install, find it directly.
if not defined PY (
    for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do (
        if exist "%%~fD\python.exe" set "PY=%%~fD\python.exe"
    )
)
if not defined PY (
    for /d %%D in ("C:\Python3*") do (
        if exist "%%~fD\python.exe" set "PY=%%~fD\python.exe"
    )
)
if not defined PY goto nopython

echo    Python found: %PY%
echo.
"%PY%" -c "import pymupdf" >nul 2>nul
if errorlevel 1 (
    echo    First run only: installing the two libraries this needs.
    echo    This takes a minute and needs an internet connection.
    echo.
    "%PY%" -m pip install --quiet --upgrade pymupdf pillow
    if errorlevel 1 (
        echo.
        echo    The libraries could not be installed. Check the internet
        echo    connection, then double-click this file again.
        echo.
        pause
        exit /b 1
    )
)

echo    Starting. Your browser opens by itself in a moment.
echo.
echo    Leave this window open while you use the app.
echo    Close it, or press Ctrl+C, to stop.
echo.
"%PY%" run.py serve
echo.
echo    The app has stopped. Press any key to close this window.
pause >nul
exit /b 0

:nopython
echo    Python is not installed on this computer, so the app cannot start.
echo.
echo    The message you may have seen about the Microsoft Store is Windows
echo    pretending Python is here when it is not. Ignore it.
echo.
echo    Fastest way, one click:
echo      Press any key, the Microsoft Store page opens, press Get / Install,
echo      wait for it to finish, then double-click this file again.
echo.
echo    Or install from https://www.python.org/downloads/ and, on the FIRST
echo    screen of the installer, tick  [x] Add python.exe to PATH
echo.
echo    Either way you do this once. After that this file just works.
echo.
pause >nul
start "" ms-windows-store://search/?query=Python
start "" https://www.python.org/downloads/
exit /b 1
