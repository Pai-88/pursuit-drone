#!/bin/sh
# PURSUIT-1 electrical margins: run the five netlists in ngspice batch mode, turn the wrdata output
# into CSV, then draw the charts in MATLAB (headless).
#
#   sim/electrical/run_all.sh              netlists, CSV and charts
#   sim/electrical/run_all.sh --no-plots   netlists and CSV only
#
# Output: sim/electrical/out/*.csv and *.log; docs/record/fig/sim_el_*.pdf and *.png.
# Design calculation only: nothing here is a measurement.
set -u
cd "$(dirname "$0")" || exit 1

NGSPICE=${NGSPICE:-/opt/homebrew/bin/ngspice}
MATLAB=${MATLAB:-/Applications/MATLAB_R2026a.app/bin/matlab}
NETLISTS="q1_led_supply q2_led_data_edge q3_xiao_supply q4_uart_links q5_battery_path"

mkdir -p out
status=0

for n in $NETLISTS; do
    if "$NGSPICE" -b "$n.cir" > "out/$n.log" 2>&1; then
        if grep -Eiq 'error|warning|fail|singular|no such|not available|timestep too small' "out/$n.log"; then
            echo "$n: ran, but out/$n.log has messages"
            grep -Ei 'error|warning|fail|singular|no such|not available|timestep too small' "out/$n.log" | head -5
            status=1
        else
            echo "$n: clean"
        fi
    else
        echo "$n: ngspice returned an error, see out/$n.log"
        status=1
    fi
done

# wrdata writes blank-separated columns under a header line: rename to .csv and put commas in.
for d in out/*.dat; do
    [ -f "$d" ] || continue
    c="${d%.dat}.csv"
    mv "$d" "$c"
    awk '{ $1 = $1; gsub(/ /, ","); print }' "$c" > "$c.tmp" && mv "$c.tmp" "$c"
done

echo
echo "headline lines from the logs:"
for n in $NETLISTS; do
    grep '^result: ' "out/$n.log" | sed 's/^result: /  /'
done

if [ "${1:-}" != "--no-plots" ]; then
    echo
    "$MATLAB" -batch "run('plots/plot_all.m')" || status=1
fi

exit $status
