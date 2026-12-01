#!/bin/zsh
# One worker: the draws lost to latency at 140 ms (stock-equal library), then the 29 Nov rear library and vision rule on the same draws.
H=${0:A:h}; CR=$1; cd $H; export FF_REAR=1
FF_LIB=$H/lib/libfcsil_ff.dylib ./run_ff.sh 1 lat140.csv $CR > $CR/a.out 2>&1
FF_LIB=$H/lib/libfcsil_ff.dylib ./run_ff.sh 1 rearold.csv $CR > $CR/b.out 2>&1
