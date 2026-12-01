#!/bin/zsh
# PURSUIT-1 frame: drop to failure and fatigue of the arms (gmsh, CalculiX, MATLAB). Everything large goes to work/.
#
#   ./run_all.sh          the whole study: about 1 h 30 on two threads (the direct dynamic check alone is about 1 h)
#   ./run_all.sh post     re-read the solver output, rebuild the JSON and the figures
#
# CalculiX and MATLAB stay on two threads (OMP_NUM_THREADS=2, maxNumCompThreads(2)). The mesh setting is the one of
# sim/fe (0.3 to 1.2 mm, 366k nodes): the bundled SPOOLES stops on finer meshes of this frame.
set -e
cd "$(dirname "$0")"
export OMP_NUM_THREADS=2
MATLAB=${MATLAB:-/Applications/MATLAB_R2026a.app/bin/matlab}
mkdir -p work
[ -f work/.gitignore ] || printf '*\n!.gitignore\n' > work/.gitignore

if [ "$1" != "post" ]; then
  python3 mesh.py
  python3 static_cases.py                    # saddle-held unit cases (stiffness against sim/fe) and the hover load
  python3 ir_cases.py                        # inertia-relief unit cases: the springs of the energy method
  python3 modal_cases.py                     # held modes of each attitude, free-free modes to 4.7 kHz
  python3 modal_store.py M_flat M_g1t10 M_corner M_nose M_free
  python3 drop_dynamic.py M_flat M_g1t10 M_corner M_nose
  python3 dynamic_flat.py                    # CalculiX direct time integration of the flat drop (check)
fi
if [ "$1" = "post" ] && [ -f work/T_flat.frd ]; then
  python3 dynamic_flat.py post               # before prep_ladder, which reads drop_T_flat.json
fi
python3 drop_energy.py
python3 fatigue.py
python3 prep_ladder.py
python3 prep_drop_field.py M_corner 0.464 across "Corner first"
"$MATLAB" -batch "maxNumCompThreads(2); run_figs"
