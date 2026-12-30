#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ "$*" = "--dry-run --smoke-cpu" ]]; then
  exec python src/run_local_rtx3050.py "$@"
fi
if [[ $# != 0 ]]; then echo "Unsupported arguments" >&2; exit 2; fi
command -v powershell.exe >/dev/null || { echo "Full execution requires Windows 11 with Git Bash." >&2; exit 2; }
exec powershell.exe -NoProfile -ExecutionPolicy Bypass -File ./run_local_rtx3050.ps1
