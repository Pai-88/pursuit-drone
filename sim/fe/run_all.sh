#!/bin/zsh
# PURSUIT-1 frame FE study: meshes, CalculiX runs, post-processing, results.json and the pictures, in one go.
# About 45 minutes on four threads. Everything large lands in work/ (ignored by git).
#
#   ./run_all.sh            the whole study
#   ./run_all.sh post       only re-read the solver output, rebuild results.json and the pictures
#
# FE_BIN       folder holding gmsh and ccx (default: the FreeCAD bundle)
# MATLAB       MATLAB launcher (default: R2026a)
# FE_LEGACY_DIR  optional: scratch folder of the earlier frame run, to re-read its result files as a check
#
# Meshes (mesh_frame.py): main 0.3 to 1.2 mm (the v3.3d size, 0.3 to 1.15, stops the bundled SPOOLES on v3.4);
# coarse 0.5 to 1.8 mm.
set -e
cd "$(dirname "$0")"
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-4}
MATLAB=${MATLAB:-/Applications/MATLAB_R2026a.app/bin/matlab}
mkdir -p work ../../docs/record/fig
[ -f work/.gitignore ] || printf '*\n!.gitignore\n' > work/.gitignore

if [ "$1" != "post" ]; then
  python3 mesh_frame.py main
  python3 mesh_frame.py coarse
  python3 frame_cases.py main
  python3 frame_cases.py coarse thrust thrust1 thrust_so landing landing4 squeeze squeeze_so \
          modal_bare modal_mass modal_mass_slip legacy_thrust legacy_foot legacy_impact legacy_modal
  python3 tab_case.py
  python3 tab_case.py coarse
fi
python3 post_frame.py main
python3 post_frame.py coarse
python3 collect.py
"$MATLAB" -batch "plot_fe"
