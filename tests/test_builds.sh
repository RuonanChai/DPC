#!/bin/bash
# Rebuild every renderer module used in the paper from the vendored frozen Spark build and compare SHA-256 with the recorded values.
# usage: repro/verify_builds.sh <workdir created by scripts/make_workdir.py>
set -euo pipefail; W=$(cd "$1" && pwd); cd "$W/fork"; O="$W/build"; mkdir -p "$O"
AC_CORE=ac4_core.js python3 build_ac41.py dls-v5-ac4.1 "$O/spark.dls-v5-ac41.module.js" >/dev/null
AC_CORE=ac4_core.js python3 build_ac4.py dls-v5-ac4 "$O/spark.dls-v5-ac4.module.js" >/dev/null  # preceding build (batches main, abl, smoke2)
python3 build_odopt.py "$O/spark.od-opt.module.js" >/dev/null
python3 build_rank.py native rank-native-1 "$O/spark.rank-native.module.js" >/dev/null
python3 build_rank.py rac4 dls-v5-rac4rank-1 "$O/spark.rank-rac4.module.js" >/dev/null
python3 build_sgss.py native sgss-native-2dep "$O/spark.sgss-dep-native.module.js" >/dev/null
python3 build_sgss.py rac4 dls-v5-rac4sgss-2dep "$O/spark.sgss-dep-rac4.module.js" >/dev/null
fail=0
while read -r h f _; do
  p="$O/$f"; [ "$f" = "vendor/spark/dist/spark.module.js" ] && p="$W/$f"
  got=$(sha256sum "$p" | cut -c1-64); if [ "$got" = "$h" ]; then echo "OK   $f"; else echo "FAIL $f $got"; fail=1; fi
done < "$W/repro/MODULE_SHA256.txt"
exit $fail
