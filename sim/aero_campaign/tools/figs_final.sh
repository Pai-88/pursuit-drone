#!/bin/zsh
# ParaView figures of the solved 3D cases, written to figs_stage/ (checked at full size, then copied to docs/record/fig/).
#   tools/figs_final.sh hover | ground120 | fwd10
cd "${0:A:h}/.."
PV=/Applications/ParaView-6.2.1.app/Contents/bin/pvbatch
OUT=$PWD/figs_stage
mkdir -p $OUT
v() { $PV tools/pv_vehicle_figs.py $OUT "$@" 2>&1 | grep -E "PV_VEH|Error|Traceback"; }
c() { $PV tools/pv_charts3d.py $OUT "$@" 2>&1 | grep -E "PV_C3|Error|Traceback"; }
case "$1" in
  hover)
    for f in hover_diag hover_centre hover_plan surface_p film; do v $f v_hover_m1; done
    c hover_rotors
    c hover_download
    ;;
  ground120)
    v ground_diag v_ground_h120_m1
    v film v_ground_h120_m1
    ;;
  fwd10)
    v fwd_centre v_fwd_V10_p10_m1
    v film v_fwd_V10_p10_m1
    ;;
esac
