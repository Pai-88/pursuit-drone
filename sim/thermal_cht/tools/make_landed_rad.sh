#!/bin/bash
# tools/make_landed_rad.sh: landed transients with fvDOM radiation on the frozen air of runs/L_T25 (radiation off) at its last time.
# runs/L_rad_base holds the boundary conditions (make_landed_case.py steady --rad 1) with that flow; it is not solved itself.
set -eu
cd "$(dirname "$0")/.."
python3 tools/make_landed_case.py steady mesh_landed runs/L_rad_base runs/L_T25 --room 25 --iters 1 --rad 1
b=runs/L_rad_base; t=$(ls runs/L_T25 | grep -E '^[0-9]+$' | sort -n | tail -1)
openfoam -c "cd $b && mapFields ../L_T25 -mapMethod mapNearest -sourceTime $t -sourceRegion fluid -targetRegion fluid > log.mapFluidT 2>&1"
cp runs/L_T25/$t/fluid/{U,p,p_rgh,phi,rho} $b/0/fluid/
sed -i '' 's/solverFreq 10;/solverFreq 5;/' $b/constant/fluid/radiationProperties
for d in $b/system/*/; do r=$(basename $d); [ -f $d/topoSetDict ] && openfoam -c "cd $b && topoSet -region $r > log.topoSet.$r 2>&1"; done
cp -R $b/0 $b/1
python3 tools/make_landed_case.py transient $b runs/Lt_T25_rad runs/B1_T25 --end 300 --dt 1
python3 tools/make_landed_case.py transient $b runs/Lt_T30_rad runs/B1_T30 --end 300 --dt 1 --room 30
