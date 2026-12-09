#!/bin/bash
# Browser-free reproduction: rebuild every renderer module and recompute the paper's statistics from the trial tables.
# usage: PYTHON_STATS=<python with numpy 2.x> scripts/reproduce.sh <new workdir>
set -uo pipefail; D=$(cd "$(dirname "$0")/.." && pwd); W="$1"
python3 "$D/scripts/make_workdir.py" "$W" || exit 1
echo "== module builds";  "$W/repro/verify_builds.sh" "$W"; a=$?
echo "== statistics";     "${PYTHON_STATS:-python3}" "$W/repro/recompute_numbers.py" "$W"; b=$?
[ $a -eq 0 ] && [ $b -eq 0 ] && echo "ALL CHECKS PASSED" || { echo "SOME CHECKS FAILED"; exit 1; }
