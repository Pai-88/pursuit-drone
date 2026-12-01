# Draft trim with no rear sensor: design and marks, frozen 1 December 2026 before any run

Question: how much of the no-rear follow failure is the missing sensor, and how much is that nothing may lean against a tail draft?
Study only, on a copy of the firmware. `firmware/` and `vision/` are not changed. Flying any of it is an owner decision (SAF-18, CB-02, AA-08).

| Variant | Vision `no_blind_reverse` | Shield |
|---|---|---|
| S | on (as shipped) | as shipped (`libfcsil_rearC.dylib`) |
| V | off | as shipped: nose-up at most 10 deg per m/s of measured forward speed, so the ground speed limit to the rear stays 0 |
| T | off | V plus a bounded trim (below) (`libfcsil_trim.dylib`) |

Trim I (deg), only in FOLLOW, flow valid, rear absent: while the command is nose-up by 0.1 deg or more, dI/dt = 3.0 x forward speed
(deg per m/s per s); backward speed unwinds it at twice that rate; otherwise it decays with 1 s. 0 to 2.5 deg. Zero under any other
condition. It is added to the nose-up allowance and is dropped while the measured backward speed is over 0.05 m/s. Gains chosen on paper (est), not tuned on a run.

Law vffT (REAR_DESIGN.md) and cur, no rear sensor. Draws k = 501 to 540, condition ff2, never used before.

| Course | Why |
|---|---|
| w15, w30, w15_B, w30_B | stand at 3 m, tail draft, empty room and a wall 1.5 m behind |
| a, b10 | MIS-01 walk courses |
| q_E, q_B | a person walks at it at 1.6 m/s, empty room and a wall 1.5 m behind |

Marks, all must hold for T to be worth putting to the owner, on both laws:

1. w15 and w30: keep-out landings in 4 of 40 or fewer.
2. Wall behind: tail contact 0 of 40 on w15_B, w30_B and q_B, or no more than S has.
3. Fastest backward ground speed: 95th percentile 0.15 m/s or less on w15, w30, a and b10.
4. q: the person reaches the aircraft in no more draws than S.
5. a, b10: more passes than S, and no more draws under 2.0 m.

Not covered: flow velocity bias is checked apart at -0.05 and -0.10 m/s (the aircraft believes it stands while it backs up) on the nominal w30_B if marks 1 to 5 hold.
