#!/bin/bash
# tools/mesh_resume.sh <meshcase>: the steps of tools/mesh.sh after a parallel snappyHexMesh that printed End but whose MPI
# launcher returned an error. Checks End in the log, runs reconstructParMesh, then the same column subset, zones, split
# and checks as mesh.sh. processor folders are kept.
set -u
here=$(cd "$(dirname "$0")" && pwd)
cd "$1" || exit 1
grep -q "^End" log.snappyHexMesh || { echo "FAIL: no End in log.snappyHexMesh"; exit 1; }
t0=$(date +%s)
openfoam -c "reconstructParMesh -constant -mergeTol 1e-6 > log.reconstructParMesh 2>&1"
grep -q "^End" log.reconstructParMesh || { echo "FAIL reconstructParMesh"; exit 1; }
openfoam -c "topoSet -constant -dict system/topoSetDict.columns > log.topoSet.columns 2>&1 && \
  subsetMesh keep -patches '(col1 col2 col3 col4)' -overwrite > log.subsetMesh 2>&1" || { echo "FAIL column subset"; exit 1; }
openfoam -c "checkMesh -constant > log.checkMesh.whole 2>&1; topoSet -constant > log.topoSet 2>&1" || { echo "FAIL topoSet"; exit 1; }
openfoam -c "splitMeshRegions -cellZonesOnly -overwrite > log.splitMeshRegions 2>&1" || { echo "FAIL split"; exit 1; }
python3 "$here/regions.py" . > log.regions 2>&1 || { echo "FAIL regions"; exit 1; }
openfoam -c "checkMesh -allRegions -constant > log.checkMesh 2>&1"
echo "mesh resume done in $(( $(date +%s) - t0 )) s"
grep -E "Failed|Mesh OK|cells:" log.checkMesh
