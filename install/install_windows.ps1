<#
SPIDERWEB - Windows install (PowerShell 5.1 or 7). Nothing is uploaded. The ONLY steps that need the network are step 3 (pip) and step 4 (browser download).
  powershell -ExecutionPolicy Bypass -File install\install_windows.ps1 [-Python <path to python.exe>] [-Venv <folder>] [-OfflineOnly]
-OfflineOnly creates the virtual environment and checks the machine, and says NOT RUN for every step that needs the network.
#>
param([string]$Python = "python", [string]$Venv = "", [switch]$OfflineOnly)
$root = Split-Path -Parent $PSScriptRoot
if (-not $Venv) { $Venv = Join-Path $root ".venv" }
$req = Join-Path $root "requirements.txt"
Write-Host "[1/6] interpreter (offline)"
& $Python --version
if ($LASTEXITCODE -ne 0) { Write-Host "STOP: no usable Python (the build host used 3.15.2)"; exit 2 }
Write-Host "[2/6] create the virtual environment: $Venv (offline)"
& $Python -m venv $Venv
if ($LASTEXITCODE -ne 0) { Write-Host "STOP: venv creation failed"; exit 2 }
$vpy = Join-Path $Venv "Scripts\python.exe"
if ($OfflineOnly) {
  Write-Host "[3/6] pip install -r requirements.txt : NOT RUN (-OfflineOnly; needs the network)"
  Write-Host "[4/6] python -m playwright install chromium : NOT RUN (-OfflineOnly; downloads a browser)"
} else {
  & $vpy -m pip install -r $req
  if ($LASTEXITCODE -ne 0) { Write-Host "STOP: pip install failed"; exit 3 }
  Write-Host "[3/6] pip install: done"
  & $vpy -m playwright install chromium
  if ($LASTEXITCODE -ne 0) { Write-Host "STOP: browser download failed"; exit 3 }
  Write-Host "[4/6] browser: done"
}
Write-Host "[5/6] external programs (NOT installed by this script): pandoc and pdftotext must be on PATH; Java 17+ and EPUBCheck are optional for CANDIDATE builds (set EPUBCHECK_JAR to an existing epubcheck.jar)."
Write-Host "[6/6] check the machine (offline)"
& $vpy (Join-Path $PSScriptRoot "check_environment.py") --profile all
exit $LASTEXITCODE
