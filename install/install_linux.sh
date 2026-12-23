#!/usr/bin/env bash
# SPIDERWEB - Linux install. Nothing is uploaded. ONLY steps 3 and 4 need the network.
#   install/install_linux.sh [--offline-only]        environment: PYTHON=python3  VENV=<folder>
# --offline-only creates the virtual environment and checks the machine, and says NOT RUN for every step that needs the network.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(dirname "$HERE")"
PYTHON="${PYTHON:-python3}"; VENV="${VENV:-$ROOT/.venv}"; OFFLINE=0
[ "${1:-}" = "--offline-only" ] && OFFLINE=1
echo "[1/6] interpreter (offline)"
"$PYTHON" --version || { echo "STOP: no usable python3"; exit 2; }
echo "[2/6] create the virtual environment: $VENV (offline)"
"$PYTHON" -m venv "$VENV" || { echo "STOP: venv creation failed (Debian/Ubuntu: sudo apt install python3-venv)"; exit 2; }
VPY="$VENV/bin/python"
if [ "$OFFLINE" = 1 ]; then
  echo "[3/6] pip install -r requirements.txt : NOT RUN (--offline-only; needs the network)"
  echo "[4/6] python -m playwright install chromium : NOT RUN (--offline-only; downloads a browser)"
else
  "$VPY" -m pip install -r "$ROOT/requirements.txt" || { echo "STOP: pip install failed"; exit 3; }
  echo "[3/6] pip install: done"
  "$VPY" -m playwright install chromium || { echo "STOP: browser download failed"; exit 3; }
  echo "[4/6] browser: done"
fi
echo "[5/6] external programs (NOT installed by this script): pandoc; pdftotext (Debian/Ubuntu package poppler-utils); optional Java 17+ and EPUBCheck (set EPUBCHECK_JAR)."
echo "      if the browser will not start for missing system libraries: $VPY -m playwright install-deps chromium  (needs root and the network; NOT RUN here)"
echo "[6/6] check the machine (offline)"
"$VPY" "$HERE/check_environment.py" --profile all
exit $?
