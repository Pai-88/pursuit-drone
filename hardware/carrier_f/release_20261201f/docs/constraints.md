# Board constraints: PURSUIT-1 carrier, rev F

Source: `docs/review/PCB_SPEC_2026-11-22.md` (FORK-1, revised 23 November 2026). Electrical source: wiring sheet rev D (29 November 2026, as `check_nets.py` reads it). Release e: `RELEASE.md`.
Design release, not manufactured. Tags: (spec), (calc), (sim), (est).

## Form factor

- 2-layer plate, 30.0 x 46.8 mm (release f). The Matrix 1S 4IN1 stands beside it on its own four body posts, 0.83 mm from the outline (photo, +/-0.3 est), arrow at 225 deg in carrier axes.
- Origin at the centre of the Matrix hole pattern. +X is the nose, +Y runs to the tail (KiCad's Y sense).
- Matrix pattern: a 25.5 mm square on its corner relative to its arrow (BetaFPV photos). No slots in this board. Holes in `design.py` MATRIX.
- Tail posts at H5 (-10.7, 48.2) and H6 (10.7, 48.2) must be used: on the Matrix screws alone the tail's first mode is
  near 70 Hz (calc). A 3.0 mm post (M1.4 with two 0.8 mm walls) clears the XIAO by 0.30 mm and the nearest pad by 0.16 mm:
  J6 pin 1 at H5 and J3 pin 4 at H6 (calc, `check_mech.py`). The 0.68 mm given here before was to the X socket pads only. The post sits on the frame and not on a pad.
- The tail is +/-12.0 to Y 46 and +/-12.5 from Y 46.8 to Y 56.8. The true minimum from the outline to a duct wall is 1.22 mm with the
  gate's placement (ducts at (+/-40.31, +/-40.31), wall 27.09) and 1.13 mm with the r3 body's (carrier dy 2.0, ducts at (+/-40.31, 42.31) and
  (+/-40.31, -38.31), wall 27.05), measured on the exact Edge.Cuts segments and arcs, all tail side included (calc). The old figure, 1.48 mm, was
  from outline corner points only. The gate needs 0.78 mm. H5 and H6 keep a 1.0 mm web to the board edge (calc).
- The ground pours stop 1.0 mm short of the Y 56.8 edge on both layers (set for a V-score line in the panel study; kept on the bare board).
- No copper within 0.3 mm of the tongue end (Y 10.0), VBAT and PACK 1.0 mm from every edge (checked on the real copper shapes).

## Power

| Net | Load |
|---|---|
| PACK1, PACK2 | 4.35 A each in hover, 12 A each at the 24 A limit with two packs (calc) |
| VBAT | About 8.7 A hover, 24 A at the one current limit, 6 A per motor (est until the motor test) |
| 5V_IN | About 0.8 A from the Matrix regulator (est) |
| 3V3 | From the XIAO, 0.30 A with the range sensor (est) |

- A 20 A fuse per pack (JFC2410-2200TS). There is no active part in the flight power path.
- The MaixCAM feed is an ideal diode (Q10, Q11, Q12, R10 680 ohm, R11 3.3k, behind the F4 site) on 5V_IN only: feed copper 10 mOhm or less and 0.5 mm or wider from WP7 to J6 pin 2
  (`check_feed.py`, 7.40 mOhm, calc, F4's bridge included).
- **One-pack flight is prohibited in rev F.** The Betaflight CLI holds only `motor_output_limit = 70`, about 24 A (est).
- Bulk bank 4 x 330 uF 6.3 V polymer (1320 uF), APXF6R3ARA331MF61G (C133476, back in stock on 29 November), at the BAT+ and BAT- pads.
- Ground returns from the carrier to the Matrix through the factory BAT- lead. There is no separate ground link. **The BAT pair is 10 mm or shorter and laid together: hard rule**,
  for the flow pin, the MaixCAM pin and the UART margin (`bringup.md` section 0).
- Peak bus at a full 4.35 V cell, braking at 24 A (sim, upper case): capacitors 4.69 V with two packs, 4.90 V with one fuse open. Matrix
  pads 5.05 V as a 1 us average, 5.92 to 6.25 V on the 30 ns edge. The Matrix input limit is not published.
- Battery limits as in the firmware: throttle cap 3.30 V, committed landing 3.15 V, loaded volts. The regulator's real stop voltage
  is found on the bench (`bringup.md` section 8) and the thresholds must be set from it before flight.

## Thermal

- The Matrix runs near 83 C in a 25 C room (sim). It has no board under it in release f.
- The capacitor bank is rated at 105 C and has no 85 C step (spec).
- From the routed copper, still air, no prop wash, 25 C room, Matrix heat left out, in-phase ripple heat included (calc,
  `copper_results.md`): hover 55 C at the hottest point; a 10 s two-pack burst at 24 A 78 C on 35 um and 63 C on 70 um. The F.Cu ground
  fill beside the BAT- pad (release e) is in these numbers.
- A capacitor pad reaches 105 C after about 36 s of held two-pack burst at 24 A on 35 um, and not within 60 s on 70 um (calc).

## Noise-sensitive nets

- SCL and SDA: 400 kHz, soldered range lead 80 mm or less (76.7 mm routed through the r2 frame, calc). The range module must have 3.0 to 3.6 V IOVDD, or a level shifter.
- XIAO_RX_FC carries C5, 220 pF, fitted with R1 1 kOhm on the XIAO's FC receive line (release e).
- FC_TX, FC_RX (115200), CAM_TX, CAM_RX (460800): 1 kOhm series resistors at the XIAO.

## Mechanical

| Zone | Y range | Height above the top face |
|---|---|---|
| Tongue | -6.4 to 6.4, Y 10.0 to 13.3 | BAT+ and BAT- only, top copper VBAT, bottom copper ground |
| Power zone | 15 to 31.4 | **6.1 mm**, the largest capacitor |
| XIAO zone | 29.6 to 51.9 | 16.0 mm (est) |
| Plug row | 50.6 to 56.8 | 2.9 mm, leads leave toward +Y |
| Below the board | everywhere | 1.5 mm for trimmed wire ends and probes |

- All placed parts on the top side.
- Largest capacitor: 6.8 mm plate and can. C1 to C3 clears by 0.20 mm, C3 to the X1 socket body at its longest (18.58 mm, maker drawing) by 0.26 mm (calc).
- VBAT and PACK copper 1.0 mm from every edge and hole, except the fuse pads named in the waivers in `fab.md`.
- Other copper 0.3 mm from the edge and 0.5 mm from non-plated holes.
- The ELRS antenna hole of the turned Matrix is at about (-7.5, -15.9), away from this board. The 15 mm rule against packs and leads is a body matter (r6 README).

## Plugs

Three 4-pin sockets at X -8, 0 and 8 leave 1.0 mm between 7.0 mm plugs. Every plug has pin 1 on GND and pin 2 on its supply.
The range sensor is soldered to wire pads and has no plug. `gates.sh` walks every lead into every socket, including a MaixCAM
powered from its own USB. That case can join its live 5 V to the carrier rail through FLOW, or through FC with JP2 closed, with
no diode between them. It is recorded in `checks/plug_walk.md` as a stated risk, not hidden by the gate.

## Portability

The artwork must pass both JLCPCB's and Aisler's published 2-layer rules, so the stricter value of each applies:

| Rule | JLCPCB | Aisler 35 um | Aisler 70 um | Used here |
|---|---|---|---|---|
| Track and space | 0.127 | 0.125 | 0.175 | 0.200 |
| Via drill and ring | 0.3, 0.13 | 0.25, 0.10 | 0.25, 0.175 | 0.3, 0.20 (0.70 pad) |
| PTH ring | 0.15 | 0.30 | 0.30 | 0.35 on the range pads, 0.45 or more elsewhere |
| Copper to edge | 0.3 | 0.3 | 0.3 | 0.3 |
| NPTH to copper | | 0.25 | 0.25 | 0.5 |
| Silk text, line | 1.0, 0.15 | 0.8, 0.15 | 0.8, 0.15 | 1.0, 0.15 |
