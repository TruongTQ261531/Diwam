#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=src OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_THREAD_LIMIT=1
export RG_PRIVATE="${RG_PRIVATE:-$PWD/../diwam_docshr/private/v2}"
mkdir -p "$RG_PRIVATE/lean"
exec 9>"$RG_PRIVATE/lean/queue.lock"
flock -n 9 || exit 2
python -c 'from rg21_config import verify; from rg_gate import require1; require1(); verify()'
bash src/rg21_train.sh
python -u src/rg21_eval.py screen
python -u src/rg21_diag.py PP &
a=$!
python -u src/rg21_diag.py Tess &
b=$!
python -u src/rg21_score.py val
wait "$a"
wait "$b"
python src/rg21_report.py
