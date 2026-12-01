#!/bin/sh
# PURSUIT-1 carrier board: schematic, ERC, netlist, footprints, the fully routed board, test pads and filled pours.
set -e
cd "$(dirname "$0")"
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
python3 -B gen_sch.py
"$K" sym upgrade --force carrier.kicad_sym > /dev/null 2>&1
"$K" sch upgrade --force carrier.kicad_sch > /dev/null 2>&1
python3 -B gen_lib.py
"$K" fp upgrade --force carrier.pretty > /dev/null 2>&1
"$K" sch erc --severity-all --format json -o erc.json carrier.kicad_sch > /dev/null 2>&1
"$K" sch export netlist -o carrier.net carrier.kicad_sch > /dev/null 2>&1
"$KPY" -B gen_pcb.py > /dev/null 2>&1
"$KPY" -B add_tp.py > /dev/null 2>&1
"$K" pcb drc --refill-zones --save-board --severity-all --schematic-parity --format json -o "${TMPDIR:-/tmp}/carrier_build_drc.json" \
    carrier.kicad_pcb > /dev/null 2>&1
echo "built carrier.kicad_pcb"
