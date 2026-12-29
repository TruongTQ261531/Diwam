#!/bin/bash
# Run from the repository using the DiWaM Python environment.
set -euo pipefail
cd "$(dirname "$0")/.."
export DIWAM_V1="${DIWAM_V1:-$(realpath ../diwam_docshr)}"
export RG_PRIVATE="${RG_PRIVATE:-$DIWAM_V1/private/v2}"
export PYTHONPATH=src OMP_THREAD_LIMIT=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
umask 077
mkdir -p "$RG_PRIVATE" advance_v2/{logs,locks,metrics,paper_assets/{figures,tables}}
exec 9>"$RG_PRIVATE/queue.lock"
flock -n 9 || { echo 'The same protected queue is already running'; exit 2; }
msg(){ echo "$(date -u +%FT%TZ) $*"; }
msg "Step 0. Base checks and protected readers"
python src/rg_step0.py
python src/rg_models.py
python src/rg_external.py
python src/rg_unit.py
msg "Step 1. Author-owned sources, DocHighlight TRAIN and leakage checks"
if ! test -s advance_v2/locks/synthetic.json; then python src/rg_synth.py; fi
for key in PP Tess; do
    if ! test -s "advance_v2/metrics/clean_$key.csv"; then python src/rg_read.py "$key"; fi
done
if ! test -s advance_v2/locks/readers.json; then python src/rg_gate.py readers; fi
if ! test -s advance_v2/logs/verified.csv || test "$(wc -l <advance_v2/logs/verified.csv)" -ne 1702; then
    python -u src/rg_fetch.py
fi
if ! test -s advance_v2/locks/split_lock_v2.json; then python -u src/rg_split.py; fi
if python src/rg_gate.py gate1; then
    msg "Step 2. Matched CPU development, ablations, reader diagnostics and calibration"
    if python -u src/rg_stage.py 2; then
        msg "Step 3. Eligibility check for three seeds"
        python -u src/rg_stage.py 3
    else
        msg "Partial screen. No promotion. See private trace and queue ledger."
    fi
else
    msg "Development gate held. No fit or calibration."
fi
msg "Step 4. Check single-shot prerequisites. Never bypass an incomplete freeze."
python src/rg_stage.py 4
msg "Step 5. Recompute and audit current evidence"
python src/rg_progress.py
python src/rg_fit_audit.py
python src/rg_stats.py
python src/rg_fig.py
python src/rg_report.py
python src/rg_package.py
