#!/bin/zsh
# Continue solved rotor_model cases from their last time to a new end time (serial, same lock as queue_gen.sh).
#   tools/continue_cases.sh CASE:ENDTIME [CASE:ENDTIME ...]     (log appended to log.simpleFoam)
cd "${0:A:h}/.."
until mkdir cases/.queue.lock 2>/dev/null; do sleep 20; done
trap 'rmdir cases/.queue.lock' EXIT
free=0
while [ $free -lt 3 ]; do
  if pgrep -f "tools/run_case.sh cases/" > /dev/null; then free=0; else free=$((free + 1)); fi
  sleep 5
done
for ce in "$@"; do
  c=${ce%%:*}; e=${ce##*:}
  sed -i '' "s/endTime [0-9]*;/endTime $e;/" cases/$c/system/controlDict
  python3 -c "import json; p='specs/$c.json'; s=json.load(open(p)); s['iters']=$e; json.dump(s, open(p, 'w'), indent=1)"
  (cd cases/$c && openfoam -c "simpleFoam >> log.simpleFoam 2>&1") && echo "$(date +%H:%M) CONTINUED $c $e" || echo "FAIL continue $c"
done
