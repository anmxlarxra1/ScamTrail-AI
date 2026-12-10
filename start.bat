@echo off
REM ==================================================================
REM  ScamShield AI - one-click start for Windows
REM  Double-click this file, or run it from a Command Prompt.
REM ==================================================================
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
title ScamShield AI Launcher

echo.
echo  ============================================
echo    ScamShield AI - Job Fraud Detection System
echo  ============================================
echo.

REM ---------- 1. Python ----------
set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY ( where py >nul 2>nul && set "PY=py -3" )
if not defined PY (
  echo [ERROR] Python was not found. Install Python 3.11+ from https://www.python.org/downloads/
  echo         and tick "Add python.exe to PATH" during installation.
  goto :fail
)
for /f "tokens=2" %%v in ('%PY% --version 2^>^&1') do set "PYVER=%%v"
echo [OK] Python !PYVER!
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)"
if errorlevel 1 (
  echo [ERROR] Python 3.11 or newer is required. Found !PYVER!.
  goto :fail
)

REM ---------- 2. Node.js ----------
where node >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Node.js was not found. Install the LTS version from https://nodejs.org/
  goto :fail
)
for /f %%v in ('node --version') do echo [OK] Node.js %%v

REM ---------- .env files ----------
if not exist ".env" ( copy /y ".env.example" ".env" >nul && echo [OK] Created .env from .env.example )
if not exist "frontend\.env" ( copy /y "frontend\.env.example" "frontend\.env" >nul && echo [OK] Created frontend\.env )

REM ---------- 3. Virtual environment ----------
cd backend
if not exist ".venv\Scripts\python.exe" (
  echo [..] Creating Python virtual environment backend\.venv
  %PY% -m venv .venv
  if errorlevel 1 ( echo [ERROR] Could not create virtual environment. & goto :fail )
)
set "VPY=%cd%\.venv\Scripts\python.exe"

REM ---------- 4. Python dependencies (only when requirements change) ----------
set "NEED_PIP=1"
if exist ".venv\.deps_installed" (
  fc /b requirements.txt ".venv\.deps_installed" >nul 2>nul && set "NEED_PIP=0"
)
if "!NEED_PIP!"=="1" (
  echo [..] Installing Python dependencies - first run can take a few minutes
  "%VPY%" -m pip install --upgrade pip >nul
  "%VPY%" -m pip install -r requirements.txt
  if errorlevel 1 ( echo [ERROR] pip install failed. & goto :fail )
  copy /y requirements.txt ".venv\.deps_installed" >nul
) else (
  echo [OK] Python dependencies already installed
)

REM ---------- 6. Database ----------
"%VPY%" init_db.py
if errorlevel 1 ( echo [ERROR] Database initialisation failed. & goto :fail )

REM ---------- 7. Trained model ----------
"%VPY%" -c "import joblib; joblib.load('trained_models/fraud_model.joblib')" >nul 2>nul
if errorlevel 1 (
  echo.
  echo [!] No usable trained model found in backend\trained_models.
  if not exist "data\raw\fake_job_postings.csv" (
    echo [..] Downloading the public EMSCAD dataset - about 50 MB
    "%VPY%" download_dataset.py
  )
  if exist "data\raw\fake_job_postings.csv" (
    echo [..] Training the model - takes about 2-4 minutes
    "%VPY%" train_model.py
  ) else (
    echo [!] Dataset unavailable. The app will run with RULES ONLY.
    echo     To train later:  cd backend ^&^& .venv\Scripts\python download_dataset.py ^&^& .venv\Scripts\python train_model.py
    echo     Or a clearly-labelled DEMO model:  .venv\Scripts\python train_model.py --demo
  )
) else (
  echo [OK] Trained ML model found
)
cd ..

REM ---------- 5. Frontend dependencies (only when package.json changes) ----------
cd frontend
set "NEED_NPM=1"
if exist "node_modules\.deps_installed" (
  fc /b package.json "node_modules\.deps_installed" >nul 2>nul && set "NEED_NPM=0"
)
if "!NEED_NPM!"=="1" (
  echo [..] Installing frontend dependencies - first run can take a few minutes
  call npm install --no-audit --no-fund
  if errorlevel 1 ( echo [ERROR] npm install failed. & goto :fail )
  copy /y package.json "node_modules\.deps_installed" >nul
) else (
  echo [OK] Frontend dependencies already installed
)
cd ..

REM ---------- 8 + 9. Start servers ----------
echo [..] Starting backend  (new window "ScamShield Backend")
start "ScamShield Backend" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
echo [..] Starting frontend (new window "ScamShield Frontend")
start "ScamShield Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

timeout /t 6 /nobreak >nul
start "" http://localhost:5173

REM ---------- 10. URLs ----------
echo.
echo  ============================================
echo    Frontend : http://localhost:5173
echo    Backend  : http://localhost:8000
echo    API Docs : http://localhost:8000/docs
echo  ============================================
echo  Close the two server windows to stop ScamShield AI.
echo.
pause
exit /b 0

:fail
echo.
echo Setup stopped. Fix the problem above and run start.bat again.
pause
exit /b 1
