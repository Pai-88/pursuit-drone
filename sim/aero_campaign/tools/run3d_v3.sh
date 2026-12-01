#!/bin/zsh
# Mesh and/or solve one 3D case (gen3d.py layout). Each step logs to <case>/log.<step>.
#   tools/run3d_v3.sh <case> mesh     blockMesh, features, snappyHexMesh (parallel), reconstructed mesh, checkMesh, zones
#   tools/run3d_v3.sh <case> solve    fields (mapped from case.json init_from if set), decompose, simpleFoam (parallel),
#                                     final time reconstructed, processors removed
#   tools/run3d_v3.sh <case> all
# Ranks from system/decomposeParDict, claimed through tools/gate.py before the first heavy step and held until the
# script ends (the CPU budget, tools/max_ranks). OpenFOAM v2606 through the app's `openfoam` wrapper.
c="${1:A}"
what="${2:-all}"
TOOLS="${0:A:h}"
cd "$c" || { echo "FAIL $c (no folder)"; exit 1; }
np=$(sed -n 's/^numberOfSubdomains *\([0-9]*\);.*/\1/p' system/decomposeParDict)
gated=0
budget() {
  [ $gated -eq 1 ] && return 0
  python3 "$TOOLS/gate.py" acquire --case "$c" --np $np --kind 3d --holder $$ > /dev/null
  g=$?
  [ $g -eq 3 ] && { echo "FAIL $c held by another job"; exit 1; }
  [ $g -ne 0 ] && { echo "FAIL $c gate"; exit 1; }
  gated=1
}
trap 'python3 "$TOOLS/gate.py" release --holder $$ > /dev/null 2>&1' EXIT
if [ "$what" = mesh ] || [ "$what" = all ]; then
  if [ -d constant/polyMesh ] && [ -f log.checkMesh ] && grep -q mesh_from case.json; then
    echo "MESH COPIED $c"
  else
    budget
    openfoam -c "blockMesh > log.blockMesh 2>&1 && surfaceFeatureExtract > log.surfaceFeatureExtract 2>&1 && \
      decomposePar -force > log.decomposePar.mesh 2>&1 && \
      mpirun --oversubscribe -np $np snappyHexMesh -parallel -overwrite > log.snappyHexMesh 2>&1 && \
      reconstructParMesh -constant > log.reconstructParMesh 2>&1" || { echo "FAIL $c mesh"; exit 1; }
    rm -rf processor*
    openfoam -c "checkMesh -constant > log.checkMesh 2>&1; topoSet > log.topoSet 2>&1" || { echo "FAIL $c zones"; exit 1; }
    echo "MESHED $c $(grep -m1 'cells:' log.checkMesh | awk '{print $2}')"
  fi
fi
if [ "$what" = solve ] || [ "$what" = all ]; then
  budget
  rm -rf 0 && cp -r 0.orig 0
  src=$(python3 -c "import json; print(json.load(open('case.json')).get('init_from') or '')")
  same=$(python3 -c "import json; print('yes' if json.load(open('case.json')).get('mesh_from') else 'no')")
  if [ -n "$src" ]; then
    if [ "$same" = yes ]; then
      openfoam -c "mapFields $src -consistent -sourceTime latestTime > log.mapFields 2>&1" || { echo "FAIL $c map"; exit 1; }
    else
      printf 'FoamFile { version 2.0; format ascii; class dictionary; object mapFieldsDict; }\npatchMap ();\ncuttingPatches ();\n' > system/mapFieldsDict
      openfoam -c "mapFields $src -sourceTime latestTime > log.mapFields 2>&1" || { echo "FAIL $c map"; exit 1; }
    fi
    if [ -f system/changeDictionaryDict ]; then      # freestream faces back to the freestream (gen3d.py)
      openfoam -c "changeDictionary > log.changeDictionary 2>&1" || { echo "FAIL $c boundary reset"; exit 1; }
    fi
  fi
  openfoam -c "decomposePar -force > log.decomposePar 2>&1 && \
    mpirun --oversubscribe -np $np simpleFoam -parallel > log.simpleFoam 2>&1 && \
    reconstructPar -latestTime > log.reconstructPar 2>&1"
  rc=$?
  last=$(ls -d [0-9]* 2>/dev/null | grep -v '^0$' | sort -g | tail -1)
  if [ $rc -eq 0 ] && [ -n "$last" ]; then rm -rf processor*; echo "SOLVED $c $last"; else echo "FAIL $c solve rc=$rc (processors kept)"; fi
fi
