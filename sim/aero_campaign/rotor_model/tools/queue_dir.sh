#!/bin/zsh
# direction test: the three cases one after the other (serial)
cd "${0:A:h}/.."
for c in dir_ccw dir_cw_stock dir_cw_mirror; do tools/run_case.sh cases/$c all > cases/$c.runlog 2>&1; tail -1 cases/$c.runlog; done
