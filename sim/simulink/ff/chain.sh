#!/bin/zsh
# S2..S5 and the wall check after S1, in order, at 4 workers, each resumable.
H=${0:A:h}; CR=$1; cd $H; export FF_LIB=$H/lib/libfcsil_rg.dylib
for st in 2 5 6 3 4; do
  python3 mk_range.py $st; nice -n 5 ./run_ff.sh 4 rs$st.csv $CR > $CR/run$st.out 2>&1
done
for w in 0 1 2 3; do ( cd $CR/w$w && exec nice -n 5 /Applications/MATLAB_R2026a.app/bin/matlab -batch "addpath('$H'); wall($w,4)" ) > $CR/wall$w.log 2>&1 & done
wait
