#!/bin/zsh
# Post-processing chain of the pipeline test (current CAD export, short runs): every 3D post step and figure, written
# to sim/aero_campaign/pipetest_figs/ (never to docs/record: these are not results).
#   tools/pipetest_post.sh
cd "${0:A:h}/.."
PV=/Applications/ParaView-6.2.1.app/Contents/bin/pvbatch
OUT=$PWD/pipetest_figs
mkdir -p $OUT
for c in pipetest_hover_m1:100 pipetest_fwd_V26_p10:50 smoke_ground:20 smoke_wall:20 smoke_dw:20; do
  n=${c%%:*}
  [ -d $n ] && ls -d $n/[1-9]* > /dev/null 2>&1 && AERO_WINDOW=${c##*:} python3 tools/post3d.py $n
done
[ -d pipetest_hover_m1 ] && $PV tools/pv_plane_power.py pipetest_hover_m1 2>/dev/null | grep PLANE_POWER
python3 tools/analysis3d.py --pipetest > $OUT/analysis.txt 2>&1
for f in hover_diag hover_centre hover_plan surface_p; do
  $PV tools/pv_vehicle_figs.py $OUT $f pipetest_hover_m1 2>/dev/null | grep -E "PV_VEH|Error"
done
[ -d pipetest_fwd_V26_p10 ] && $PV tools/pv_vehicle_figs.py $OUT fwd_centre pipetest_fwd_V26_p10 2>/dev/null | grep -E "PV_VEH|Error"
[ -d smoke_ground ] && $PV tools/pv_vehicle_figs.py $OUT ground_diag smoke_ground 2>/dev/null | grep -E "PV_VEH|Error"
[ -d smoke_wall ] && $PV tools/pv_vehicle_figs.py $OUT wall_side smoke_wall 2>/dev/null | grep -E "PV_VEH|Error"
[ -d smoke_dw ] && $PV tools/pv_vehicle_figs.py $OUT dw_centre smoke_dw 2>/dev/null | grep -E "PV_VEH|Error"
$PV tools/pv_charts3d.py $OUT hover_rotors pipetest_hover_m1 iso_guard_none 2>/dev/null | grep -E "PV_C3|Error"
$PV tools/pv_charts3d.py $OUT hover_download pipetest_hover_m1 2>/dev/null | grep -E "PV_C3|Error"
ls $OUT
