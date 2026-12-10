#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
use_overlay=false
if [[ -z ${AP_PYTHON:-} ]]; then
    for exe in .venv/bin/python ../.venv/bin/python python3; do
        if command -v "$exe" >/dev/null; then
            AP_PYTHON="$exe"
            if [[ $exe == ../.venv/bin/python ]]; then use_overlay=true; fi
            break
        fi
    done
fi
# Preserve the virtualenv executable path (resolving its symlink loses site-packages).
export AP_PYTHON="$(command -v "$AP_PYTHON")"
[[ $AP_PYTHON = /* ]] || export AP_PYTHON="$PWD/$AP_PYTHON"
if [[ -z ${AP_RSCRIPT:-} && -x .runtime/r/bin/Rscript ]]; then
    export AP_RSCRIPT="$PWD/.runtime/r/bin/Rscript"
else
    export AP_RSCRIPT="$(command -v "${AP_RSCRIPT:-Rscript}" || true)"
    if [[ -n $AP_RSCRIPT && $AP_RSCRIPT != /* ]]; then export AP_RSCRIPT="$PWD/$AP_RSCRIPT"; fi
fi
if [[ $use_overlay == true && -d .runtime/full-python ]]; then export PYTHONPATH="$PWD/.runtime/full-python${PYTHONPATH:+:$PYTHONPATH}"; fi
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
exec "$AP_PYTHON" src/workflow.py "$@"
