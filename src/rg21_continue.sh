#!/usr/bin/env bash
# Run inside the pre-existing private Linux DiWaM environment.
# After inherited workers exit, finish remaining page jobs and export into a separate private copy.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=src OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_THREAD_LIMIT=1
: "${RG_PRIVATE:?Private V2 data directory required}"
while true; do
  alive=0
  for pid in "$@"; do
    if [[ -r /proc/$pid/cmdline ]] && tr '\0' ' ' < "/proc/$pid/cmdline" | grep -Eq 'rg21_(score|diag|eval|primary)'; then
      alive=1
    fi
  done
  [[ "$alive" == 0 ]] && break
  sleep 60
done
dest="$(mktemp -d "$RG_PRIVATE/lean/next.XXXXXXXX")"
git archive HEAD | tar -x -C "$dest"
export DIWAM_V1="${DIWAM_V1:-$PWD/../diwam_docshr}"
cd "$dest"
bash src/queue_rgdipr.sh
python src/rg21_audit.py --manifest
bash src/advance_v2_replay.sh
printf '%s\n' "$dest" > "$RG_PRIVATE/lean/completed_snapshot.txt"
