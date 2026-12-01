#!/bin/bash
# Continue a finished run: tools/extend.sh <runcase> <endTime> [np]
# The decomposed case restarts from its last written time; log.solver is kept as log.solver.<last iteration>.
set -u
here=$(cd "$(dirname "$0")" && pwd); cd "$1" || exit 1; it=$2; np=${3:-2}
last=$(grep -E "^Time =" log.solver | tail -1 | sed 's/.*= //')
[ -f log.solver ] && mv log.solver "log.solver.$last"
sed -i '' -e "s/stopAt [a-zA-Z]*;/stopAt endTime;/" -e "s/endTime [0-9]*;/endTime $it;/" system/controlDict
t0=$(date +%s)
openfoam -c "mpirun --oversubscribe -np $np chtMultiRegionSimpleFoam -parallel > log.solver 2>&1"
openfoam -c "reconstructPar -allRegions -latestTime > log.reconstructPar 2>&1"
echo "solver wall time of the continuation $(( $(date +%s) - t0 )) s" | tee -a log.walltime
python3 "$here/balance.py" . > log.balance 2>&1
tail -3 log.balance
