# PURSUIT-1 carrier board, rev F (release f)

**Design release, not manufactured.** Nothing here has been ordered, uploaded, built, powered or measured. Tags: (spec) (calc) (sim) (est).

Release e was stopped on 1 December 2026 before payment. Its record is `RELEASE_e.md` and `../carrier/release_20261129e`.

## Why f exists

| Release e | Release f |
|---|---|
| Slots H1 to H4 at the corners. The Matrix's holes are at front, rear, left and right of its arrow (BetaFPV photos), so the arrow-to-nose build could not be bolted | No fork, no slots. The Matrix stands on its own body posts, arrow at 225 deg (carrier axes), 0.83 mm beside the board (photo, +/-0.3 est) |
| Underside plugs of the Matrix over the rails | Nothing under the Matrix |
| BAT pads at Y 16.3, BAT+ left | Tongue: BAT+ (3.3, 12.2), BAT- (-0.9, 12.2). Leads 4.8 and 7.3 mm in plan, 5.7 and 7.9 mm with a 3 mm step (calc), not crossing, 2.20 mm apart |
| X1, X2 modelled 17.78 mm long. Maker drawing 18.28 +/-0.3, so 0.06 mm nominal to C3, C4 | 0.26 mm with both at their largest (calc) |
| Tie holes 1.2 mm, JLC adds its own tooling holes | 1.152 mm with 0.148 mm mask expansion. JLC's acceptance is not given |
| 30.0 x 71.8 mm | 30.0 x 46.8 mm |

Unchanged: every net, part, part code and rotation. Positions moved: C1 to C4, X1, X2, Q10, WP1 to WP6, the SDA lane, TP12, TP13.

## Design checks

| Check | Result |
|---|---|
| Gates | 21 of 21 (`checks/GATES.md`). DRC 0 errors, 0 unconnected, 0 parity for JLCPCB and Aisler; 143 silk notes |
| New rows | Matrix holes against the photo, outline beside the board, both lead lengths, leads not crossing |
| Planted faults | All caught, release e's own board and an exchanged BAT pair included (`checks/planted_faults.md`) |
| Battery copper, 35 um | 1.74 mOhm two packs (release e 1.61), 2.51 with one fuse open (2.89) (calc). Capacitor pad 105 C after 37.2 s at 24 A, 10.8 s with one fuse open (calc) |
| Independent review | 0 blockers. Its board fixes are in this release |
| Circuits (sim), `sim/electrical/carrier_f/RESULTS_rev_f.md` | At the 7.5 nH lead rule: MaixCAM pin 46 mV over 4.40 V, flow pin 90 mV over 4.5 V as a 1 us average and 4 mV over on the instant, UART 0.40 V or more. No limit fails because of the longer 5 V link |
| Still fail, with release e's causes | 15 nH lead (flow braking, 85 C); MaixCAM with 4.7 uF input and no 22 uF; a 10 uF regulator output even with the 22 uF (99 mV under); pad minimum at 15 nH, 24 A locked (135 mV under); 5 V rail corner 5.716 V. One new: 2 mV under at a 15 nH lead with three worst cases together |
| Circuits not run | 12 ngspice corners stalled; c8, c9 and the random draws not rerun; several variants in ngspice only |
| Stock | live, `checks/preorder_check.txt` |

## Not proven

- The Matrix outline, hole position, part heights and which face its lead leaves are read from photos or unknown. **Measure the real one before paying for this board.**
- JLC has not answered for this outline.
- Body r6 (`cad/concepts2/quatrefoil_r6/README.md`): motor leads of 50 mm (spec) do not reach one socket and are marginal on two, the ELRS element is 13.4 mm from the Matrix against a 15 mm rule, Matrix height has 0.5 mm of margin (est).
- `align_board_yaw` 225 and `motor_output_reordering` 3,2,1,0 are in the CLI file, read from Betaflight 2026.6.2's source with a host test. To confirm props off.
- 5 V link, Matrix pad to WP7: about 22 to 24 mm straight.

Order settings: `fab.md` first block.
