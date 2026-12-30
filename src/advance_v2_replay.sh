#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=src PYTHONUTF8=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
export RG_PRIVATE=/nonexistent/diwam-replay DIWAM_V1=/nonexistent/diwam-v1
sha256sum --strict --quiet -c SHA256SUMS
python src/rg_unit.py
python src/rg21_checks.py
python src/rg21_audit.py
sha256sum --strict --quiet -c SHA256SUMS
echo "Complete offline replay. No model inference or TEST access."
