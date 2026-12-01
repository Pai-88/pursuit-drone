#!/bin/sh
# PURSUIT-1 carrier board: every release check, each written to a file and read from its own exit code.
#   gates.sh <output folder>
# Writes GATES.md there. Exit 0 only if every check passes.
set -u
cd "$(dirname "$0")" || exit 2
OUT=${1:-checks}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
SPY=/Library/Frameworks/Python.framework/Versions/3.14/bin/python3
BOARD=carrier.kicad_pcb
TMP=$(mktemp -d "${TMPDIR:-/tmp}/carrier_gates.XXXXXX")
fail=0
ROWS="$OUT/.rows"
: > "$ROWS"

row() { # name, exit code, evidence
    if [ "$2" -eq 0 ]; then s=PASS; else s=FAIL; fail=1; fi
    printf '| %s | %s | %s |\n' "$1" "$s" "$3" >> "$ROWS"
}

count() { # report key: errors in a DRC or ERC json
    python3 -B - "$1" <<'E'
import json, sys
d = json.load(open(sys.argv[1]))
if "sheets" in d:
    v = [x for s in d["sheets"] for x in s["violations"]]
    print(sum(x["severity"] == "error" for x in v), sum(x["severity"] == "warning" for x in v), 0, 0)
else:
    v = d["violations"]
    print(sum(x["severity"] == "error" for x in v), sum(x["severity"] == "warning" for x in v),
          len(d["unconnected_items"]), len(d["schematic_parity"]))
E
}

# ---- ERC
"$K" sch erc --severity-all --format json -o "$OUT/erc.json" carrier.kicad_sch > /dev/null 2>&1
set -- $(count "$OUT/erc.json")
[ "$1" -eq 0 ] && [ "$2" -eq 0 ]; row "ERC" $? "$1 errors, $2 warnings"

# ---- DRC against each maker's rules, on the filled copper, without refilling
drc() { # label, rule file, report
    mkdir -p "$TMP/$1"
    cp "$BOARD" carrier.kicad_pro carrier.kicad_sch carrier.kicad_sym sym-lib-table fp-lib-table "$TMP/$1/"
    cp -R carrier.pretty "$TMP/$1/"
    cp "$2" "$TMP/$1/carrier.kicad_dru"
    "$K" pcb drc --severity-all --schematic-parity --format json -o "$3" "$TMP/$1/$BOARD" > "$TMP/$1/log" 2>&1
}
drc jlc "$HOME/hw/drc/JLCPCB.kicad_dru" "$OUT/drc_jlc.json"
set -- $(count "$OUT/drc_jlc.json")
[ "$1" -eq 0 ] && [ "$3" -eq 0 ] && [ "$4" -eq 0 ]; row "DRC, JLCPCB 2-layer rules" $? "$1 errors, $2 warnings, $3 unconnected, $4 parity"
drc aisler aisler/AISLER_2L_70um.kicad_dru "$OUT/drc_aisler.json"
set -- $(count "$OUT/drc_aisler.json")
[ "$1" -eq 0 ] && [ "$3" -eq 0 ] && [ "$4" -eq 0 ]; row "DRC, Aisler 2-layer 70 um rules" $? "$1 errors, $2 warnings, $3 unconnected, $4 parity"

# the Aisler rule file must be live: a deliberately impossible clearance has to produce violations
mkdir -p "$TMP/live"
cp "$BOARD" carrier.kicad_pro "$TMP/live/"
sed 's/clearance (min 0.175mm)/clearance (min 0.9mm)/' aisler/AISLER_2L_70um.kicad_dru > "$TMP/live/carrier.kicad_dru"
"$K" pcb drc --severity-all --format json -o "$TMP/live.json" "$TMP/live/$BOARD" > /dev/null 2>&1
set -- $(count "$TMP/live.json")
[ "$1" -gt 20 ]; row "Aisler rule file is live" $? "0.9 mm test clearance gives $1 errors"

# ---- net comparison with the wiring sheet
python3 -B check_nets.py > "$OUT/net_compare.log" 2>&1
e=$?; cp net_compare.md "$OUT/"; row "Nets against $(grep -o 'wiring rev [A-Z]*' "$OUT/net_compare.log" | head -1)" $e "$(head -1 "$OUT/net_compare.log")"

# ---- ground and pour continuity
for n in GND /VBAT; do
    f=$(echo "$n" | tr -d '/')
    python3 -B "$HOME/hw/scripts/check_ground.py" "$BOARD" --net "$n" > "$OUT/ground_$f.log" 2>&1
    e=$?; row "Pour continuity, $f" $e "$(grep -E 'reference plane|RESULT' "$OUT/ground_$f.log" | tr '\n' ' ' | cut -c1-90)"
done

# ---- real gap from pads to each pour
for n in GND /VBAT; do
    f=$(echo "$n" | tr -d '/')
    "$KPY" -B "$HOME/hw/scripts/pour_gap.py" "$BOARD" --net "$n" --want 0.2 > "$OUT/pour_gap_$f.log" 2>&1
    e=$?; row "Pad to pour gap, $f, 0.20 mm" $e "$(grep -v -E 'traits|Fontconfig' "$OUT/pour_gap_$f.log" | tail -1 | cut -c1-90)"
done

# ---- ground returns (board-release-gate 2b). The board has no IC, so the script finds no pair by itself (exit 2). Pairs given:
# the bank, C1 to C4 to BAT-, and C5 to the XIAO ground pin. Each is its own row with its own exit code.
ret() { # label, pairs, log
    python3 -B "$HOME/hw/scripts/check_return.py" "$BOARD" --net GND --pairs "$2" > "$OUT/$3" 2>&1
    e=$?; row "$1" $e "$(grep -E 'VERDICT|FAIL' "$OUT/$3" | tr -s ' ' | tr '\n' ' ' | cut -c1-150)"
}
ret "Ground return 2b, C1 to C4 to BAT-" "C1:WP4.1,C2:WP4.1,C3:WP4.1,C4:WP4.1" return.log
ret "Ground return 2b, C5 to the XIAO ground pin" "C5:X1.6" return_c5.log

# ---- vias crowding SMD pads
"$KPY" -B "$HOME/hw/scripts/check_via_pad.py" "$BOARD" > "$OUT/via_pad.log" 2>&1
e=$?; row "Vias clear of SMD pads" $e "$(grep -v -E 'traits|Fontconfig' "$OUT/via_pad.log" | tail -1 | cut -c1-90)"

# ---- silk labels
"$SPY" -B "$HOME/hw/scripts/silk_label_check.py" "$BOARD" > "$OUT/silk.log" 2>&1
e=$?; row "Silk labels by their parts" $e "$(grep -v -E 'traits|Fontconfig' "$OUT/silk.log" | tail -1 | cut -c1-90)"

# ---- raw copper trace: every polygon on each layer, independent of KiCad's connectivity
"$KPY" -B copper_dump.py "$BOARD" "$OUT/copper_items.json" > "$OUT/copper_trace.log" 2>&1
"$SPY" -B copper_trace.py "$OUT/copper_items.json" >> "$OUT/copper_trace.log" 2>&1
e=$?; rm -f "$OUT/copper_items.json"
row "Raw copper trace: shorts, opens, ties" $e "$(grep -E 'components' "$OUT/copper_trace.log" | sed 's/.*nets with pads/nets/' | cut -c1-80); $(grep -c 'tied group' "$OUT/copper_trace.log") tied group"

# ---- MaixCAM feed: 5 V copper resistance and width, from the finished copper
"$KPY" -B copper_extract.py "$BOARD" "$TMP/copper.json" > "$OUT/feed.log" 2>&1
OMP_NUM_THREADS=1 "$SPY" -B check_feed.py "$TMP/copper.json" "$OUT/feed.md" >> "$OUT/feed.log" 2>&1
e=$?; row "MaixCAM feed copper: 10 mOhm, 0.5 mm wide" $e "$(grep RESULT "$OUT/feed.log" | cut -c9-90)"

# ---- range-sensor lead through the frame
"$SPY" -B range_lead.py "$OUT/range_lead.md" > "$OUT/range_lead.log" 2>&1
e=$?; row "Range-sensor lead, 80 mm limit" $e "$(grep RESULT "$OUT/range_lead.log" | cut -c9-80)"

# ---- the board's own limits from constraints.md
mkdir -p "$TMP/own"
cp "$BOARD" carrier.kicad_pro "$TMP/own/"
cp constraints.kicad_dru "$TMP/own/carrier.kicad_dru"
"$K" pcb drc --severity-all --format json -o "$OUT/drc_constraints.json" "$TMP/own/$BOARD" > /dev/null 2>&1
"$KPY" -B check_constraints.py "$BOARD" "$OUT/drc_constraints.json" > "$OUT/constraints.log" 2>&1
e=$?; row "Board limits: fork free, top side only, power copper 1.0 mm" $e "$(grep RESULT "$OUT/constraints.log" | cut -c9-90)"

# ---- every lead in every socket it can enter
python3 -B check_plugs.py "$OUT/plug_walk.md" > "$OUT/plugs.log" 2>&1
e=$?; row "Plug walk: same-size leads in every socket" $e "$(grep RESULT "$OUT/plugs.log" | cut -c9-120)"

# ---- capacitor, post, duct, fiducial and land-pattern checks
"$KPY" -B check_mech.py "$BOARD" "$OUT/mechanical.md" > "$OUT/mech.log" 2>&1
e=$?; row "Mechanical: bank, posts, ducts, fiducials, land patterns" $e "$(grep RESULT "$OUT/mech.log" | cut -c9-90)"

# ---- the board prints no reference designators, so each printed pad name must sit by its own pad
"$KPY" -B check_pad_names.py "$BOARD" > "$OUT/pad_names.log" 2>&1
e=$?; row "Printed pad names by their pads" $e "$(grep RESULT "$OUT/pad_names.log" | cut -c9-90)"

# ---- credit line
"$KPY" -B -c "
import pcbnew, sys
b = pcbnew.LoadBoard('$BOARD')
t = [x.GetText() for x in b.GetDrawings() if isinstance(x, pcbnew.PCB_TEXT)]
sys.exit(0 if 'Designed by Paing' in t else 1)" > /dev/null 2>&1
row "Silk credit reads Designed by Paing" $? "exact text on the board"

{
    echo "# Release checks: PURSUIT-1 carrier, rev A"
    echo
    echo "Design release, not manufactured. These are design checks. None of them tests hardware."
    echo
    echo "| Check | Result | Evidence |"
    echo "|---|---|---|"
    cat "$ROWS"
} > "$OUT/GATES.md"
rm -f "$ROWS"
rm -rf "$TMP"
cat "$OUT/GATES.md"
exit $fail
