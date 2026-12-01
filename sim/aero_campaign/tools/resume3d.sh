#!/bin/zsh
# Continue a 3D case from its last reconstructed time on a different number of ranks.
#   tools/resume3d.sh <case> <ranks>
# Claims the ranks through tools/gate.py, decomposes the latest time, runs simpleFoam to the endTime of the case's
# controlDict, reconstructs the final time and prints SOLVED or FAIL as run3d_v3.sh does. The solver log continues in
# log.simpleFoam.resN (post3d.py reads every log.simpleFoam*).
c="${1:A}"
np="$2"
TOOLS="${0:A:h}"
cd "$c" || { echo "FAIL $c (no folder)"; exit 1; }
trap 'python3 "$TOOLS/gate.py" release --holder $$ > /dev/null 2>&1' EXIT
sed -i '' "s/^numberOfSubdomains *[0-9]*;/numberOfSubdomains $np;/" system/decomposeParDict
python3 "$TOOLS/gate.py" acquire --case "$c" --np $np --kind 3d --holder $$ > /dev/null
g=$?
[ $g -ne 0 ] && { echo "FAIL $c gate ($g)"; exit 1; }
n=1
while [ -e log.simpleFoam.res$n ]; do n=$((n + 1)); done
rm -rf processor*
openfoam -c "decomposePar -force -latestTime > log.decomposePar.res$n 2>&1 && \
  mpirun --oversubscribe -np $np simpleFoam -parallel > log.simpleFoam.res$n 2>&1 && \
  reconstructPar -latestTime > log.reconstructPar.res$n 2>&1"
rc=$?
last=$(ls -d [0-9]* 2>/dev/null | grep -v '^0$' | sort -g | tail -1)
if [ $rc -eq 0 ] && [ -n "$last" ]; then rm -rf processor*; echo "SOLVED $c $last"; else echo "FAIL $c solve rc=$rc (processors kept)"; fi
