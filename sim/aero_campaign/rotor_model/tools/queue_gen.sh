#!/bin/zsh
# As queue2.sh, but each case is (re)generated from specs/<case>.json with tools/gen3d.py just before it runs, so a
# case can copy the mesh of a case run earlier in the same queue (mesh_from).
cd "${0:A:h}/.."
until mkdir cases/.queue.lock 2>/dev/null; do sleep 20; done
trap 'rmdir cases/.queue.lock' EXIT
free=0
while [ $free -lt 3 ]; do
  if pgrep -f "tools/run_case.sh cases/" > /dev/null; then free=0; else free=$((free + 1)); fi
  sleep 5
done
for c in "$@"; do
  python3 ../tools/gen3d.py specs/$c.json > cases/$c.genlog 2>&1 || { echo "$(date +%H:%M) FAIL gen $c"; continue; }
  tools/run_case.sh cases/$c all > cases/$c.runlog 2>&1; echo "$(date +%H:%M) $(tail -1 cases/$c.runlog)"
done
