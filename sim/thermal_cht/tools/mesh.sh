#!/bin/bash
# PURSUIT-1 canopy CHT: mesh the case written by tools/make_mesh_case.py, split it into regions, check every region.
#   tools/mesh.sh <meshcase> [np]       (np ranks for snappyHexMesh, default 2)
# OpenFOAM v2606 through the `openfoam` wrapper. Logs in <meshcase>/log.*.
set -u
c=$1; np=${2:-2}
here=$(cd "$(dirname "$0")" && pwd)
cd "$c" || exit 1
t0=$(date +%s)
openfoam -c "blockMesh > log.blockMesh 2>&1 && surfaceFeatureExtract > log.surfaceFeatureExtract 2>&1" || { echo "FAIL block/features"; exit 1; }
if [ "$np" -gt 1 ]; then
  sed -i '' "s/^numberOfSubdomains .*/numberOfSubdomains $np;/" system/decomposeParDict
  openfoam -c "decomposePar -force > log.decomposePar 2>&1 && \
    mpirun --oversubscribe -np $np snappyHexMesh -parallel -overwrite > log.snappyHexMesh 2>&1 && \
    reconstructParMesh -constant -mergeTol 1e-6 > log.reconstructParMesh 2>&1" || { echo "FAIL snappy"; exit 1; }
  rm -rf processor*
else
  openfoam -c "snappyHexMesh -overwrite > log.snappyHexMesh 2>&1" || { echo "FAIL snappy"; exit 1; }
fi
openfoam -c "topoSet -constant -dict system/topoSetDict.columns > log.topoSet.columns 2>&1 && \
  subsetMesh keep -patches '(col1 col2 col3 col4)' -overwrite > log.subsetMesh 2>&1" || { echo "FAIL column subset"; exit 1; }
openfoam -c "checkMesh -constant > log.checkMesh.whole 2>&1; topoSet -constant > log.topoSet 2>&1" || { echo "FAIL topoSet"; exit 1; }
openfoam -c "splitMeshRegions -cellZonesOnly -overwrite > log.splitMeshRegions 2>&1" || { echo "FAIL split"; exit 1; }
python3 "$here/regions.py" . > log.regions 2>&1 || { echo "FAIL regions"; exit 1; }
openfoam -c "checkMesh -allRegions -constant > log.checkMesh 2>&1"
echo "mesh done in $(( $(date +%s) - t0 )) s"
grep -E "Failed|Mesh OK|cells:" log.checkMesh
