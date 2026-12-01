#!/bin/zsh
# TRIM_DESIGN.md: S and V on the firmware as built, then T. 4 workers, resumable. Argument: cache folder.
H=${0:A:h}; cd $H
FF_LIB=$H/lib/libfcsil_rearC.dylib ./run_ff.sh 4 trimS.csv $1
FF_LIB=$H/lib/libfcsil_trim.dylib ./run_ff.sh 4 trimT.csv $1
touch $1/done
