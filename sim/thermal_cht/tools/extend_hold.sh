#!/bin/bash
# tools/extend_hold.sh <runcase> <endTime> [np]: tools/extend.sh with tools/stop_hold.py (0.5 K over 100 iterations, held 100).
set -u
here=$(cd "$(dirname "$0")" && pwd); c=$1
"$here/extend.sh" "$c" "$2" "${3:-2}" > "$c/log.extend" 2>&1 & ep=$!
sleep 20
python3 "$here/stop_hold.py" "$c" 0.5 100 100 > "$c/log.stop_hold" 2>&1 & sp=$!
wait $ep; kill $sp 2>/dev/null
echo "$c extension ended $(date +%H:%M)"
