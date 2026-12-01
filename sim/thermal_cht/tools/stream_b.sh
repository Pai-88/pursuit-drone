#!/bin/bash
# Stream B of the study, 2 ranks: the larger-box meshes and their 25 C runs, one after the other.
set -u
cd "$(dirname "$0")/.." || exit 1
until grep -q "mesh done\|FAIL" mesh_b1/mesh_run.log; do sleep 20; done
grep -q "mesh done" mesh_b1/mesh_run.log || { echo "mesh_b1 failed"; exit 1; }
python3 tools/map_parent.py mesh_b1 parent_trim 673 > mesh_b1/log.map_parent 2>&1 || { echo "map b1 failed"; exit 1; }
python3 tools/make_case.py mesh_b1 runs/B1_T25 --room 25 --iters 800 --write 100 --rad 0 --np 2 --warm smoke_T25b 300 > log.make_B1 2>&1 || { echo "case b1 failed"; exit 1; }
tools/run_until.sh runs/B1_T25 2
python3 tools/make_mesh_case.py mesh_b2 --np 2 --grow 0.040 > log.make_mesh_b2 2>&1 && tools/mesh.sh mesh_b2 2 > mesh_b2/mesh_run.log 2>&1 || { echo "mesh_b2 failed"; exit 1; }
python3 tools/map_parent.py mesh_b2 parent_trim 673 > mesh_b2/log.map_parent 2>&1 || { echo "map b2 failed"; exit 1; }
python3 tools/make_case.py mesh_b2 runs/B2_T25 --room 25 --iters 800 --write 100 --rad 0 --np 2 --warm runs/B1_T25 latest > log.make_B2 2>&1 || { echo "case b2 failed"; exit 1; }
tools/run_until.sh runs/B2_T25 2
echo "stream B finished"
