# Realistic rear sensor study: design, written before any run of it (30 Nov 2026, 20:35)

Library: the current companion sources unpatched (`build_lib_rear.sh`), vision as on disk (rear clear 0.80 m). Laws cur and vffT, nothing tuned.
Rear states: none; ideal (the parent's tof_rear.m, no dropout, no extra delay); real (`tof_rear_ff.m`, g(10) = 1).
Real, all (est): the cone the code assumes, 27 deg (`rear_fov_deg`; not 45), 66 ms frames, pose 35 ms old, nothing reported past 0.80 m, noise 15 mm, run bias
U +/- 20 mm, no return 3 % of frames, untrusted status 1 %, false short return 0.2 %, silent bursts 0.02 per s of 120 to 300 ms (the code: silent 100 ms).
Draws 401 to 440 (tuning used 301 to 313, earlier reports 1 to 116), condition ff2: as ff with latency U 45 to 140 ms so every aircraft can take off.
Courses: a, b10, b15 in an empty room; w15, w30 (tail draft, standing person) and q (s13, person walks at the aircraft at 1.6 m/s) each with
E no wall, A wall 1.0 m and B 1.5 m behind the start point; z (s14 wall charge, rear state cannot matter, law cur only).
In q_A and q_B the person stops 0.3 m from the wall; s13 as recorded has the wall at 1.5 m and stops him there.
Reported: passes with 95 % Wilson, under 2.0 m, landings, share of the ideal gain kept = (real - none) / (ideal - none), tail contact with
the wall, share of time the code calls the rear not clear with more than 0.85 m behind (false block) and clear with under 0.75 m (false clear).
Old: the 29 Nov library and vision rule (no return never clear: 1.0 m asked) with the ideal rear on a and b10, vffT, same draws.
