@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Buat lingkungan Python sesuai README sebelum menjalankan aplikasi.
  pause
  exit /b 1
)
if not exist "private\skd.sqlite3" (
  .venv\Scripts\python.exe manage.py import --json "private\sources\Bank_Latihan_SKD_450.json" --pdf "private\sources\Bank_Latihan_SKD_450.pdf" --version original-0.1-bootstrap
  if errorlevel 1 (
    pause
    exit /b 1
  )
)
echo Buka http://127.0.0.1:8767 . Tekan Ctrl+C untuk berhenti.
.venv\Scripts\python.exe app.py %*
if errorlevel 1 pause
