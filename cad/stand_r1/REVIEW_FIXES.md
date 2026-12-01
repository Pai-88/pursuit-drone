# Stand r1: review fixes, 30 November 2026

Verdict on each finding after checking the files, then the change. Nothing printed, bought or committed.

| # | Finding | Check | Verdict | Change |
|---|---|---|---|---|
| 1 | Shield slot blind | `build.py`: 3.2 x 18 mm pocket, closed at y -8 and 10 of a 24 mm block | Confirmed | Slot 3.6 wide, full depth, 20 deep kept; S4 split (coupon A) and S5 (four feet), re-sliced. Added: base offset to 30 mm toward the scale, the old foot was 55 each way and would reach the scale |
| 2, 3 | Bleed against the limit | 4.20 / 2.2 = 1.91 A against the 0.5 A limit (calc) | Confirmed | Limit = motor + V/2.2, 60 mV on shunt 1 is the 6 A stop, 3 A first session, 25 W on ceramic, bleed plus after switch and fuse, minus on the supply side of shunt 1, sink limit 2.5 A stated, keyboard-only steps, scope trigger 4.3 V, polarity meter check. Also: the fuse now carries the bleed, 7.7 A, so 7.5 A became 10 A (not in the review) |
| 4 | Emergency stop | Old order depended on USB | Confirmed | 10 A switch first; USB pull, Configurator kill and switch tests, props off. Added: after a power cut the flight board may still hold throttle over USB, so never re-close with the slider up. U screen, open top, wall 1 m, nobody else, C before A |
| 5 | Screw protrusion | Pod 1.6, screw 3.0: 1.4 nominal (calc), no margin if the pod prints thin | Confirmed | 1.00 to 1.40 by depth rod per screw, hand tight, 10 Mohm phase to screw and bell every swap |
| 6 | Tether | Old holes at z 34, r 40 | Confirmed | 4 mm hole per fin, r 61, z 126 (130 would meet the boss cone at 133), 3 to 5 mm slack, foot clamp for hard bursts, S1 re-sliced |
| 7 | Cables | USB lead not listed | Confirmed | Listed, routed, 100 mm loops, 20 and 50 g in-situ span at every swap |
| 8 | Label, FAIL | Coupon C has no cap, plate or inboard wall (CAD) | Partly disagree | Label and necessary-not-sufficient taken. FAIL is final only when the 31.0 g row fails too; a 32.1-only FAIL goes to the owner's written allowance (blank means zero, so then it is final) |
| 9 | 50 Hz | Vertical only; rocking 13 Hz (calc at 154 g) | Confirmed | Both stated (63 vertical at 154 g). 10 s spread and 9-for-6 pad repeat. Hover row not skipped, +20 g re-run. Disagree on purpose only: +20 g on the stand does not move a hub mode, so it is a bias check |
| 10 | Swap | Spoke gap and throat clear the bell; motor and prop leave through the throat with the motor unplugged (CAD, plug size not checked) | Confirmed | Sequence, dry run, prop stays on, three removals (est). Soldered-lead case written |
| 11 | Gap order, pins, trim | None stated | Confirmed | Pins, screws, motor, prop, gap; trim first |
| 12 | Scale, S1, handling | 8 coins | Confirmed | 4 coins with cords, slide not lift, S1 capped at 60 mm/s above z 90 (slicer height slowdown). Cost: 2 h 15 to 3 h 14 min |
