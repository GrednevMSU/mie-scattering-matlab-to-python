#!/usr/bin/env bash
# verify.sh — one-command verification of the Mie MATLAB->Python migration.
#
#   1. runs the ORIGINAL MATLAB (via MATLAB or Octave) to (re)generate the
#      input fixtures and the golden reference outputs;
#   2. runs the Python port on the same inputs and compares;
#   3. builds report.html + verification_report.md and opens the report.
#
# Exit code is non-zero if any check fails (CI-friendly).

set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

# -------------------------------------------------------------------------
# 1. detect the MATLAB engine (MATLAB preferred, Octave is the free fallback)
# -------------------------------------------------------------------------
MATLAB_BIN=""
ENGINE=""
if command -v matlab >/dev/null 2>&1; then
  ENGINE="matlab"; MATLAB_BIN="matlab"
elif [ "$(uname -s)" = "Darwin" ]; then
  # macOS GUI installers often don't add MATLAB to PATH; check /Applications.
  for cand in /Applications/MATLAB_*.app/bin/matlab; do
    if [ -x "$cand" ]; then ENGINE="matlab"; MATLAB_BIN="$cand"; break; fi
  done
fi
if [ -z "$ENGINE" ]; then
  if command -v octave >/dev/null 2>&1; then ENGINE="octave"
  elif command -v octave-cli >/dev/null 2>&1; then ENGINE="octave-cli"
  fi
fi
if [ -z "$ENGINE" ]; then
  echo "ERROR: neither MATLAB nor Octave was found." >&2
  echo "       Checked PATH and (on macOS) /Applications/MATLAB_*.app" >&2
  echo "       Octave is free: https://octave.org/download" >&2
  echo "       macOS:  brew install octave" >&2
  echo "       Ubuntu: sudo apt-get install octave" >&2
  exit 3
fi
echo ">> MATLAB engine detected: $ENGINE (using: ${MATLAB_BIN:-$ENGINE})"

run_matlab_code() {
  local code="$1"
  case "$ENGINE" in
    matlab)             "$MATLAB_BIN" -nodisplay -nosplash -batch "$code" ;;
    octave|octave-cli)  "$ENGINE" --norc --no-gui --eval "$code" ;;
  esac
}

# -------------------------------------------------------------------------
# 2. generate fixtures + reference outputs from the UNMODIFIED harness/matlab_src
# -------------------------------------------------------------------------
echo ">> [$ENGINE] generating fixtures and golden reference outputs ..."
run_matlab_code "cd('$DIR'); addpath('harness'); generate_fixtures; run_reference;"

# -------------------------------------------------------------------------
# 3. Python side: venv + deps, then compare
# -------------------------------------------------------------------------
PY="python3"; command -v python3 >/dev/null 2>&1 || PY="python"
if [ ! -d .venv ]; then
  echo ">> creating Python virtual environment (.venv) ..."
  "$PY" -m venv .venv
fi
# shellcheck disable=SC1091
. .venv/bin/activate
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt

echo ">> running the comparison engine ..."
set +e
python -m harness.compare
CODE=$?
set -e

# -------------------------------------------------------------------------
# 4. open the report
# -------------------------------------------------------------------------
REPORT="$DIR/report.html"
if [ -f "$REPORT" ]; then
  echo ">> report: $REPORT"
  if   command -v open     >/dev/null 2>&1; then open "$REPORT" || true
  elif command -v xdg-open >/dev/null 2>&1; then xdg-open "$REPORT" >/dev/null 2>&1 || true
  fi
fi

if [ "$CODE" -eq 0 ]; then echo ">> VERIFICATION PASSED"; else echo ">> VERIFICATION FAILED"; fi
exit "$CODE"
