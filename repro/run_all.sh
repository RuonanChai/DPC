#!/bin/bash
# usage: repro/run_all.sh <new workdir>
set -uo pipefail; D=$(cd "$(dirname "$0")/.." && pwd); W="$1"
python3 "$D/repro/localize.py" "$W" || exit 1
echo "== module builds";  "$W/repro/verify_builds.sh" "$W"; a=$?
echo "== statistics";     "${PYTHON_STATS:-python3}" "$W/repro/recompute_numbers.py" "$W"; b=$?
echo "== figures";        "$W/repro/regenerate_figures.sh" "$W"; c=$?
[ $a -eq 0 ] && [ $b -eq 0 ] && [ $c -eq 0 ] && echo "ALL CHECKS PASSED" || { echo "SOME CHECKS FAILED"; exit 1; }
