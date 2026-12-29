#!/bin/bash
# Optional low-cost runner. No selection and no model training.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
export PYTHONPATH=src OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
: "${RG_PRIVATE:?Use the same private root as the main queue}"
s=20261228
exec 8>"$RG_PRIVATE/first_diagnostic.lock"
flock -n 8 || exit 2
while ! test -s "$RG_PRIVATE/fit/M1_$s/done.json";do
    if test -s "$RG_PRIVATE/fit/M1_$s/budget_hold.json" || test -s "$RG_PRIVATE/fit/M2_$s/done.json";then exit 3;fi
    sleep 10
done
if ! test -s "advance_v2/metrics/image_M1_$s.csv";then
    python -u src/rg_vision.py "$s" M1
fi
if ! test -s "advance_v2/metrics/bench_M1_$s.csv";then
    python -u src/rg_bench.py "$s" M1
fi
