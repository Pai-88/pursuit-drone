#!/bin/zsh
# Run the named rotor_model cases one after the other, after every other rotor_model run has finished (serial: one
# OpenFOAM process at a time). A lock folder keeps two queues of this script from interleaving.
cd "${0:A:h}/.."
until mkdir cases/.queue.lock 2>/dev/null; do sleep 20; done
trap 'rmdir cases/.queue.lock' EXIT
free=0
while [ $free -lt 3 ]; do
  if pgrep -f "tools/run_case.sh cases/" > /dev/null; then free=0; else free=$((free + 1)); fi
  sleep 5
done
for c in "$@"; do tools/run_case.sh cases/$c all > cases/$c.runlog 2>&1; echo "$(date +%H:%M) $(tail -1 cases/$c.runlog)"; done
