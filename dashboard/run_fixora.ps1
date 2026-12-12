# FIXORA dashboard launcher (Windows PowerShell). Run from anywhere:  .\dashboard\run_fixora.ps1
# First run creates a virtual environment in the project root (".venv-fixora") and installs the pinned libraries.
# Wheels only: if a library has no Python 3.15 wheel, pip stops and names it instead of trying to compile.
$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $PSScriptRoot
Set-Location $project
$venv = Join-Path $project ".venv-fixora"
if (-not (Test-Path (Join-Path $venv "Scripts\python.exe"))) {
    Write-Host "Creating virtual environment .venv-fixora ..."
    python -m venv $venv
    & "$venv\Scripts\python.exe" -m pip install --upgrade pip
    & "$venv\Scripts\python.exe" -m pip install --only-binary :all: -r "dashboard\requirements.txt"
    & "$venv\Scripts\python.exe" -m pip check
}
& "$venv\Scripts\python.exe" -m streamlit run "dashboard\app.py"
