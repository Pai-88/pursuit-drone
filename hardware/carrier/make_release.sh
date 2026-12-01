#!/bin/sh
# PURSUIT-1 carrier board: builds a design release folder from the finished board.
#   make_release.sh <folder name>
# Design release, not manufactured. This script writes local files only and never touches an earlier release.
set -eu
cd "$(dirname "$0")"
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
SPY=/Library/Frameworks/Python.framework/Versions/3.14/bin/python3
REL=${1:?give the release folder name}
LAYERS=F.Cu,B.Cu,F.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts
SIM=../../sim/electrical/carrier
case "$REL" in release_20261123|release_20261123b|release_20261123c|release_20261123d) echo "refusing to overwrite an earlier release"; exit 2;; esac
[ -d "$REL" ] && rm -rf "$REL"

# the shared release script writes release_<date> in its working folder, so it runs on a scratch copy
WORK=$(mktemp -d "${TMPDIR:-/tmp}/carrier_release.XXXXXX")
cp carrier.kicad_pcb carrier.kicad_pro carrier.kicad_sch carrier.kicad_sym carrier.kicad_wks carrier.kicad_dru \
    sym-lib-table fp-lib-table "$WORK/"
cp -R carrier.pretty "$WORK/"
( cd "$WORK" && "$HOME/hw/scripts/build_release.sh" carrier > /dev/null )
mkdir -p "$REL/schematic" "$REL/layout" "$REL/renders" "$REL/bom" "$REL/jlc/gerbers" "$REL/aisler/gerbers" \
    "$REL/aisler/kicad" "$REL/kicad" "$REL/sim" "$REL/docs"
OUT=$(ls -d "$WORK"/release_*)
cp "$OUT/bom.csv" "$REL/bom/kicad_bom.csv"
cp "$OUT/cpl.csv" "$REL/bom/kicad_positions.csv"
[ -f "$OUT/board.step" ] && cp "$OUT/board.step" "$REL/layout/carrier.step"
rm -rf "$WORK"

# the order is the bare board: no panel goes into the release (panel/ is an optional study, see panel/build_panel.sh)
for maker in jlc aisler; do
    "$K" pcb export gerbers --use-drill-file-origin --layers "$LAYERS" -o "$REL/$maker/gerbers/" carrier.kicad_pcb > /dev/null
    "$K" pcb export drill --drill-origin plot --excellon-separate-th --excellon-units mm \
        --excellon-zeros-format decimal -o "$REL/$maker/gerbers/" carrier.kicad_pcb > /dev/null
    ( cd "$REL/$maker" && zip -qr "carrier_${maker}_gerbers.zip" gerbers )
done

"$SPY" -B export_fab.py "$REL/bom/kicad_positions.csv" "$REL"

# editable sources
cp carrier.kicad_pcb carrier.kicad_pro carrier.kicad_sch carrier.kicad_sym carrier.kicad_wks carrier.kicad_dru \
    sym-lib-table fp-lib-table "$REL/kicad/"
cp -R carrier.pretty "$REL/kicad/"
cp carrier.kicad_pro carrier.kicad_sch carrier.kicad_sym carrier.kicad_wks sym-lib-table fp-lib-table "$REL/aisler/kicad/"
cp -R carrier.pretty "$REL/aisler/kicad/"
cp aisler/AISLER_2L_70um.kicad_dru "$REL/aisler/kicad/carrier.kicad_dru"
AISLOG=$(mktemp "${TMPDIR:-/tmp}/carrier_aisler.XXXXXX")
if ! "$KPY" -B aisler_board.py carrier.kicad_pcb "$REL/aisler/kicad/carrier.kicad_pcb" \
    carrier.kicad_sch "$REL/aisler/kicad/carrier.kicad_sch" > "$AISLOG" 2>&1; then
    tail -3 "$AISLOG"; rm -f "$AISLOG"; echo "the Aisler copy failed"; exit 3
fi
grep 'Aisler copy' "$AISLOG"; rm -f "$AISLOG"

# drawings
"$K" sch export pdf -o "$REL/schematic/carrier_schematic.pdf" carrier.kicad_sch > /dev/null
"$K" pcb export pdf --mode-single --layers F.Cu,F.Silkscreen,Edge.Cuts --include-border-title \
    -o "$REL/layout/carrier_top.pdf" carrier.kicad_pcb > /dev/null
"$K" pcb export pdf --mode-single --layers B.Cu,B.Silkscreen,Edge.Cuts --include-border-title --mirror \
    -o "$REL/layout/carrier_bottom.pdf" carrier.kicad_pcb > /dev/null

render() { # file, side, extra arguments
    f=$1; side=$2; shift 2
    "$K" pcb render --side "$side" --quality high --background opaque --width 2000 --height 2000 "$@" \
        -o "$REL/renders/$f" carrier.kicad_pcb > /dev/null 2>&1
}
render carrier_top.png top --zoom 0.9
render carrier_bottom.png bottom --zoom 0.9
render carrier_iso_top.png top --perspective --rotate '-40,0,-35' --zoom 0.85
render carrier_iso_bottom.png bottom --perspective --rotate '-40,0,35' --zoom 0.85

# checks, simulation logs and papers
set +e
./gates.sh "$REL/checks" > /dev/null
gate=$?
"$KPY" -B prove_checks.py "$REL/checks/planted_faults.md" > "$REL/checks/planted_faults.log" 2>&1
proof=$?
[ "$proof" -eq 0 ] || gate=1
set -e
cp "$SIM"/out/c[6-9]*.log "$SIM"/out/lt_c[6-9]*.log "$SIM"/RESULTS.md "$SIM"/RESULTS_rev_e.md "$SIM"/RESULTS_rev_e_fit.md "$SIM"/RESULTS_rev_e_sens.md "$REL/sim/"
cp "$SIM"/out/rev_e_c1[123]_*.log "$SIM"/out/lt_rev_e_c1[123]_*.log "$REL/sim/"
cp "$SIM"/net/carrier_path.inc "$SIM"/net/carrier_path_d.inc "$SIM"/net/rev_e_rail_fit.inc "$SIM"/net/rev_e_feed_fit.inc "$SIM"/net/rev_e_rail_bounce.inc "$SIM"/net/rev_e_feed_bounce.inc "$SIM"/net/rev_e_models.inc "$REL/sim/"
cp "$SIM"/out/rev_e_raw_results_nxp.txt "$SIM"/out/rev_e_raw_results_old_model.txt "$REL/sim/"
cp constraints.md fab.md bringup.md copper_results.md tp_positions.txt "$REL/docs/"
cp RELEASE.md "$REL/README.md"
# reports carry the folder they ran in: keep only paths relative to the project
find "$REL/sim" "$REL/checks" -type f \( -name '*.log' -o -name '*.json' -o -name '*.md' \) -print0 |
    xargs -0 env LC_ALL=C sed -i '' -e "s|$(cd ../.. && pwd)/||g" -e 's|Z:\\Users\\[^\\]*\\Documents\\pursuit_drone\\||g' \
        -e 's|/private/tmp/[^" ]*/||g' -e 's|/var/folders/[^" ]*/||g'
md5 -q carrier.kicad_pcb > "$REL/board.md5"
echo "$REL gates exit $gate"
exit $gate
