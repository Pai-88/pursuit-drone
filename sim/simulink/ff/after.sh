#!/bin/zsh
# $1 pid to wait for, $2 cache root
H=${0:A:h}
while kill -0 $1 2>/dev/null; do sleep 5; done
$H/chain2.sh $2
export FF_LIB=$H/lib/libfcsil_rg.dylib FF_CACHE=$2/w0
/Applications/MATLAB_R2026a.app/bin/matlab -batch "run('$H/eqv.m')" > $2/eq.log 2>&1
