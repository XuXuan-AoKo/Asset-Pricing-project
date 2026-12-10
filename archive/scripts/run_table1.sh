#!/usr/bin/env bash
# Rebuild Table I from the archived author files in this project.
set -euo pipefail
cd "$(dirname "$0")/.."
python_bin="${AP_PYTHON:-../.venv/bin/python}"
r_bin="${AP_RSCRIPT:-.runtime/r/bin/Rscript}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export AP_WORKERS="${AP_WORKERS:-6}"
"$python_bin" replication/audit_inputs.py
"$python_bin" replication/check_public_nodes.py
"$python_bin" replication/replay_table1.py
"$r_bin" --vanilla replication/fit_clean_table1.R smoke
"$python_bin" replication/prepare_clean_inputs.py
"$python_bin" replication/check_accounting_dates.py
"$python_bin" replication/check_clean_universe.py
"$r_bin" --vanilla replication/build_clean_returns.R
"$r_bin" --vanilla replication/fit_clean_table1.R
"$python_bin" replication/evaluate_clean.py
"$r_bin" --vanilla replication/check_clean_metrics.R
"$r_bin" --vanilla replication/check_author_fits.R
"$python_bin" -m unittest discover -s tests -v
