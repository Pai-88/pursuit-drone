#!/bin/zsh
# Run the named rotor_model cases one after the other (serial: one OpenFOAM process at a time). Waits for any
# earlier queue of this folder (tools/queue_*.sh) to finish first.
cd "${0:A:h}/.."
while pgrep -f "tools/run_case.sh cases/|tools/queue_dir.sh" > /dev/null; do sleep 15; done
for c in "$@"; do tools/run_case.sh cases/$c all > cases/$c.runlog 2>&1; echo "$(date +%H:%M) $(tail -1 cases/$c.runlog)"; done
