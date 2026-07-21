@echo off
REM verify.bat - one-command verification of the Mie MATLAB->Python migration (Windows).
REM 1) run original MATLAB/Octave to regenerate fixtures + reference outputs
REM 2) run the Python port and compare
REM 3) build report.html + verification_report.md and open the report
setlocal enabledelayedexpansion
cd /d "%~dp0"

REM ---- 1. detect engine ---------------------------------------------------
REM MATLAB installers don't always add matlab.exe to PATH; check the default
REM install location (Program Files\MATLAB\R20XXx\bin\matlab.exe) as fallback.
set "ENGINE="
set "MATLAB_BIN="
where matlab >nul 2>&1 && ( set "ENGINE=matlab" & set "MATLAB_BIN=matlab" )
if not defined ENGINE (
  for /d %%D in ("%ProgramFiles%\MATLAB\R*") do (
    if exist "%%D\bin\matlab.exe" ( set "ENGINE=matlab" & set "MATLAB_BIN=%%D\bin\matlab.exe" )
  )
)
if not defined ENGINE ( where octave >nul 2>&1 && set "ENGINE=octave" )
if not defined ENGINE (
  echo ERROR: neither MATLAB nor Octave was found on your PATH or in %ProgramFiles%\MATLAB. 1>&2
  echo        Octave is free: https://octave.org/download 1>&2
  exit /b 3
)
echo ^>^> MATLAB engine detected: %ENGINE% (using: %MATLAB_BIN%)

REM ---- 2. generate fixtures + reference outputs ---------------------------
echo ^>^> [%ENGINE%] generating fixtures and golden reference outputs ...
if "%ENGINE%"=="matlab" (
  "%MATLAB_BIN%" -nodisplay -nosplash -batch "addpath('harness'); generate_fixtures; run_reference;" || goto :fail
) else (
  octave --norc --no-gui --eval "addpath('harness'); generate_fixtures; run_reference;" || goto :fail
)

REM ---- 3. Python venv + compare -------------------------------------------
set "PY=python"
where py >nul 2>&1 && set "PY=py -3"
if not exist ".venv" (
  echo ^>^> creating Python virtual environment (.venv) ...
  %PY% -m venv .venv || goto :fail
)
call ".venv\Scripts\activate.bat"
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt

echo ^>^> running the comparison engine ...
python -m harness.compare
set "CODE=%ERRORLEVEL%"

REM ---- 4. open report -----------------------------------------------------
if exist "report.html" (
  echo ^>^> report: %CD%\report.html
  start "" "report.html"
)

if "%CODE%"=="0" ( echo ^>^> VERIFICATION PASSED ) else ( echo ^>^> VERIFICATION FAILED )
exit /b %CODE%

:fail
echo ERROR: the MATLAB/Octave step failed. 1>&2
exit /b 4
