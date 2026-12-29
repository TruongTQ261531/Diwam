#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
export RG_PRIVATE=/nonexistent/diwam-replay DIWAM_V1=/nonexistent/diwam-v1
export MPLCONFIGDIR="$(mktemp -d)"
trap 'rm -rf "$MPLCONFIGDIR"' EXIT
sha256sum --strict --quiet -c SHA256SUMS
python src/rg_unit.py
python src/rg_stats.py
python src/rg_fig.py
python src/rg_report.py
python src/rg_audit.py
sha256sum --strict --quiet -c SHA256SUMS
echo "Replayed and matched $(wc -l <SHA256SUMS) research files. No TEST access or model inference."
