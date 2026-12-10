#!/usr/bin/env bash
# Run from any directory. Keep independent outputs if an upstream stage fails.
set -uo pipefail
cd "$(dirname "$0")/../.."
py="${AP_PYTHON:-../.venv/bin/python}"
r="${AP_RSCRIPT:-.runtime/r/bin/Rscript}"
export PYTHONPATH="$PWD/.runtime/full-python${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
full=outputs/intermediate/full
logs="$full/logs"
mkdir -p "$logs" outputs/tables/full outputs/figures/full
failed=0
run() {
    local label="$1"
    shift
    if "$@" >"$logs/$label.log" 2>&1; then
        echo "$label OK"
    else
        echo "$label FAILED ($logs/$label.log)" >&2
        failed=1
    fi
}
run compile g++ -std=c++17 -O3 -shared -fPIC replication/full/nodes.cpp -o "$full/nodes.so"
run stock_panel "$py" replication/full/panel.py
run portfolios "$py" replication/full/portfolios.py
run grid_batch "$py" replication/full/batch.py
run size_inputs "$py" replication/full/size_inputs.py
run large_universe "$py" replication/full/portfolios.py 38
run fit_38 "$r" --vanilla replication/full/fit.R 38
run size_filter "$r" --vanilla replication/full/size_filter.R
run vtrain "$r" --vanilla replication/full/vtrain.R
run public "$py" replication/full/verify.py
run high_inputs "$py" replication/full/high_inputs.py combine
for pool in Quintile Decile DS6 DS25 tree10 tree40 public10; do
    run "high_$pool" "$r" --vanilla replication/full/high.R "$pool"
done
run high_variance "$r" --vanilla replication/full/high_variance.R
run empirical "$py" replication/full/experiments.py
run factor_diagnostic "$py" replication/full/diagnostics.py
run publication_comparison "$py" replication/full/results.py
run case "$py" replication/full/case.py
run c1 "$py" replication/full/distributions.py
for group in 24 30; do
    if [[ ! -s "$full/g$group/native.csv" ]]; then
        run "native_$group" "$r" --vanilla replication/full/native_check.R "$group"
    fi
done
for ((group=1; group<=36; group++)); do
    run "cv_$group" "$r" --vanilla replication/full/cv.R "$group"
done
run fig_c7 "$py" replication/full/results.py cv
run size_reference "$py" replication/full/size_diagnostic.py
run size_within "$r" --vanilla replication/full/size_filter.R within
run size_comparison "$py" replication/full/size_diagnostic.py evaluate
run check_results "$py" replication/full/check_results.py
run catalog "$py" replication/full/catalog.py
exit "$failed"
