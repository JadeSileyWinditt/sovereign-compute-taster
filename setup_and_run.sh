#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
PY=$(command -v python3 || command -v python)
if [ -z "$PY" ]; then
  echo "python3 or python is required" >&2
  exit 1
fi
export PY
echo "=== Sovereign Compute Taster ==="
echo "--- Demo ---"
"$PY" runner.py
echo ""
echo "--- Chaos ---"
bash chaos_tests/run_all_chaos.sh
echo ""
echo "=== Done ==="
echo "Full dual-ledger and production source available under license."
echo "Contact: jadeavsileywinditt@gmail.com"
