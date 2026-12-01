#!/bin/bash
# Sensitivities on the frozen air flow of one run (default runs/B1_T25): all start from its last time, with its phi.
#   tools/frozen_queue.sh [refcase] [meshcase] [np]
# Cases, one after the other, np ranks: base; Matrix 2.4 W and 6.1 W; carrier and Matrix in-plane conductivity
# 10 and 30 W/(m K); lead-pad through-plane layer; fvDOM radiation. Each stops when its peaks settle (0.2 K over 60 its)
# or after 300 iterations.
set -u
cd "$(dirname "$0")/.." || exit 1
ref=${1:-runs/B1_T25}; mesh=${2:-mesh_b1}; np=${3:-2}
t=$(ls "$ref" | grep -E '^[0-9]+$' | grep -v '^0$' | sort -n | tail -1)
ck() { python3 tools/stop_when.py "$1" 0.2 60 > "$1/log.stop_when" 2>&1 & echo $!; }
go() {   # go <case>
  p=$(ck "$1"); tools/run_case.sh "$1" "$np" > "$1/log.run_case" 2>&1; kill "$p" 2>/dev/null
  tail -1 "$1/log.stop_when"; echo "$1 ended at $(date +%H:%M)"
}
F="python3 tools/frozen_case.py $ref"
$F runs/F_base --iters 300 --np $np && go runs/F_base
$F runs/F_esc2p4 --esc 2.4 --iters 300 --np $np && go runs/F_esc2p4
$F runs/F_esc6p1 --esc 6.1 --iters 300 --np $np && go runs/F_esc6p1
echo "frozen queue finished"
