#!/bin/zsh
# starts the 4.5 m/s case once the Mac is on AC power
cd /Users/paing/Documents/pursuit_drone/sim/aero_campaign
n=quatrefoil_r3_gm_fwd_V45_p25
while ! pmset -g batt | grep -q "AC Power"; do sleep 20; done
echo "AC power seen at $(date)"
tools/run3d_v3.sh $PWD/$n all > $n.runlog 2>&1 &
python3 tools/converge_stop.py $n --tol 0.01 --min-its 600 > $n.stoplog 2>&1
wait
cat $n.runlog
