@echo off
rem Spiderweb - the ONE command. Checks a typeset book against KDP's rules and assembles an upload set for every format that passes.
rem It never uploads, sends, publishes or shares anything, and never changes a book file (all outputs are byte copies).
rem Usage:   spiderweb.cmd BOOK     (BOOK = the name of a book profile in the books\ folder next to this file, without .json)
rem          Set SPW_PY to the interpreter that has PyMuPDF and Pillow (default: python on PATH). Nothing is uploaded.
setlocal
for %%I in ("%~dp0.") do set "ENG=%%~fI"
if defined SPW_PY (set "PY=%SPW_PY%") else (set "PY=python")
if "%~1"=="" (
  echo Usage: spiderweb BOOK   for example:  spiderweb WWW_I
  echo Book profiles available:
  dir /b "%ENG%\books\*.json"
  exit /b 2
)
if not exist "%ENG%\books\%~1.json" (
  echo No book profile "%ENG%\books\%~1.json" - nothing was checked.
  exit /b 2
)
set "TS="
for /f "usebackq delims=" %%t in (`call "%PY%" -c "import time; print(time.strftime('%%Y%%m%%dT%%H%%M%%S'))"`) do set "TS=%%t"
if "%TS%"=="" (
  echo Could not read the clock through Python - nothing was checked.
  exit /b 2
)
set "OUT=%ENG%\out\%~1_%TS%"
"%PY%" -B "%ENG%\engine\spiderweb_package.py" "%ENG%\books\%~1.json" "%OUT%"
set "RC=%ERRORLEVEL%"
echo.
if "%RC%"=="0" echo RESULT 0: every format READY. Upload it yourself from the READY_* folders in "%OUT%". Nothing was uploaded.
if "%RC%"=="3" echo RESULT 3: at least one format BLOCKED. Read "%OUT%\PREFLIGHT_REPORT.md". READY_* folders, if any, are still yours to upload.
if "%RC%"=="1" echo RESULT 1: a CANDIDATE check failed. Read "%OUT%\PREFLIGHT_REPORT.md".
if "%RC%"=="2" echo RESULT 2: the engine could not run (bad profile, unreadable file or crash). This says nothing about the book.
exit /b %RC%
