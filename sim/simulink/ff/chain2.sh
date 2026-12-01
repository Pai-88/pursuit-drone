#!/bin/zsh
# After chain.sh: S7 to S9.
H=${0:A:h}; CR=$1; cd $H; export FF_LIB=$H/lib/libfcsil_rg.dylib
for st in 7 8 9; do nice -n 5 ./run_ff.sh 4 rs$st.csv $CR > $CR/run$st.out 2>&1; done
