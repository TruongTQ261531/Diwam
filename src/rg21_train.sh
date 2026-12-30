#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1 OMP_THREAD_LIMIT=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=src
for seed in 20261228 20261229 20261230; do
  for arm in R4 R6; do
    python -u src/rg_train.py "$arm" "$seed"
  done
  python -u -c "from rg_train import fit_fast;fit_fast($seed)"
done
