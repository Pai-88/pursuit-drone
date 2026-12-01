#!/bin/zsh
# Mesh one 3D case in serial (blockMesh, features, snappyHexMesh, checkMesh, zones), for when the ranks are taken.
#   tools/mesh_serial.sh <case> <runlog>      appends "MESHED <case> <cells>" or "FAIL <case> mesh" to <runlog>
c="${1:A}"; log="${2:A}"
cd "$c" || exit 1
openfoam -c "blockMesh > log.blockMesh 2>&1 && surfaceFeatureExtract > log.surfaceFeatureExtract 2>&1 && \
  snappyHexMesh -overwrite > log.snappyHexMesh 2>&1 && checkMesh -constant > log.checkMesh 2>&1; topoSet > log.topoSet 2>&1" \
  && echo "MESHED $c $(grep -m1 'cells:' log.checkMesh | awk '{print $2}')" >> "$log" || echo "FAIL $c mesh" >> "$log"
