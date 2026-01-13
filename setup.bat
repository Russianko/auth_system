@echo off
setlocal enabledelayedexpansion

REM ============================
REM  Auth System quick setup
REM  - creates .venv (optional)
REM  - installs requirements
REM ============================

set PY=python
set NOVENV=0

:parse_args
if "%~1"=="" goto args_done
if /I "%~1"=="/novenv" set NOVENV=1
if /I "%~1"=="-novenv" set NOVENV=1
if /I "%~1"=="--novenv" set NOVENV=1
if /I "%~1"=="-p" (
  shift
  if not "%~1"=="" set PY=%~1
)
shift
goto parse_args
:args_done

echo [setup] Using python: %PY%
echo [setup] novenv: %NOVENV%

REM --- create venv ---
if %NOVENV%==0 (
  if not exist ".venv\\Scripts\\python.exe" (
    echo [setup] Creating venv .venv ...
    %PY% -m venv .venv
    if errorlevel 1 (
      echo [setup] ERROR: failed to create venv
      exit /b 1
    )
  ) else (
    echo [setup] venv already exists: .venv
  )
) else (
  echo [setup] Skipping venv creation
)

REM --- choose pip ---
set PIP=%PY% -m pip
if %NOVENV%==0 (
  set PIP=.venv\\Scripts\\python.exe -m pip
)

echo [setup] Upgrading pip ...
%PIP% install --upgrade pip

echo [setup] Installing requirements ...
%PIP% install -r requirements.txt
if errorlevel 1 (
  echo [setup] ERROR: pip install failed
  exit /b 1
)

echo.
echo [setup] Done ✅
echo [setup] Next:
if %NOVENV%==0 (
  echo   call .venv\\Scripts\\activate
)
echo   python manage.py migrate
echo   python manage.py seed_demo
echo   python manage.py runserver
echo.
endlocal
