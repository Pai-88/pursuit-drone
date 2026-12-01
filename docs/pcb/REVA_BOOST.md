# Flying the rev A board with an off-the-shelf booster (plan, 2026-10-03)

> Archived PCB airframe, not the current aircraft. Files: [archive/pcb_airframe](../../archive/pcb_airframe).

**Why.** JLCPCB refused rev D on 2026-10-02 ("drone-related sensitive information", stricter
regulatory oversight). Rev A's one fatal flaw was power, not logic: the XIAO is fed straight from
the pack through J4, so its 3V3 buck browns out near 3.5 V while the motors pull the pack below that.
Rev D fixed it with an on-board boost into the XIAO's 5V pin. This plan does the same with a module.

**Status: a plan checked on paper only.** Nothing here has been wired or measured.

## What rev A already has (from the rev A netlist, git 84a9c17)
- U1 pin 8 (XIAO 5V = USB VBUS) is **unconnected** on the board. Free to feed.
- J4 = two wires from board VBAT/GND to the XIAO's BAT pads. This is the brownout path.
- J1 (JST-PH) and J5 (pigtail pads) both connect the pack to VBAT. No reverse protection.

## Parts
| part | why | where | price |
|---|---|---|---|
| Pololu U3V40F5, 5 V step-up | ~2.5 A out at 3.0 V in, ~3 A at 3.6 V; 1.3-5 V input (2.7 V to start); 15.2 x 15.2 mm, 1.5 g | The Pi Hut (POL-4012), 10 in stock 2026-10-03 | GBP 9.60 |
| 1N5819 Schottky (1 A, 40 V) | drops 5.0 V to about 4.6 V so USB always wins, and stops USB back-feeding the module (what D5 + the 4.6 V setpoint do on rev D) | Pi Hut diode pack (10 x 1N5819 inside) | a few GBP |
| XT30 male pigtail + GNB 660 pack | already in the HobbyRC cart | | |

The smaller Pololu U3V16F5 (0.4 g) only gives ~0.5 A at 3.0 V in, about 2.5 W, against a XIAO that
needs ~2 W on a Wi-Fi burst: too little margin late in the pack. Not chosen.

## Wiring
1. **If the J4 wires are fitted, remove them** (both ends). With 5 V on VBUS, the XIAO's charger
   would otherwise charge the pack from a booster that the pack itself is running.
2. Booster VIN -> J4 pad 1 (VBAT), booster GND -> J4 pad 2 (GND). Short, 24-26 AWG is plenty
   (under 1 A).
3. Booster VOUT -> 1N5819 anode; cathode (the band) -> U1 pad 8, the XIAO 5V pin.
4. Leave EN unconnected (internal pull-up = always on). Unplug the pack after every flight:
   the module draws under 2 mA idle, which flattens a pack in weeks.
5. Pack: XT30 male pigtail soldered to the **J5** pads (red to VBAT). Rev A has NO reverse
   protection and neither does the module: meter the pigtail before the first plug-in
   (BRINGUP section 6 reversal gate still applies).

## Checks, in order
- [ ] Before fitting anything: pack on, XIAO **removed** (or USB unplugged and J4 cut), meter the
      booster's VOUT: 5.0 V +/- 0.2, and the cathode side of the diode: 4.5 to 4.8 V.
- [ ] XIAO fitted, USB unplugged, pack on: it boots on the pack alone. This never worked on rev A.
- [ ] USB and pack both connected: serial works, no heat in the module or the diode.
- [ ] BRINGUP 8a pack gate with the GNB pack (TP1 sag at 29 % duty <= 0.32 V), and the XIAO keeps
      running through the whole four-motor ramp.

## Firmware
Flash the default image (`pio run -e xiao`, rev D battery limits). The rev A limits existed only to
protect a brain fed from the pack; with the booster that is no longer true. The boot banner will say
"board rev D": that is about the battery limits, which is correct for this wiring.

## Weight and printed parts (checked 2026-10-03)
The rev A board in git (84a9c17) has exactly the outline JLCPCB built in August (Edge.Cuts identical
to the 2026-08-04 gerbers, 309 points). pursuit_printed was rebuilt against it in a scratch copy, with
AUW_BASE 68 g (66 g rev A including an 18 g pack, + 1.5 g module + 0.5 g diode and wires) and
`conn_mated_drop=0` (pigtail): **all gates PASS** (props, USB, rangefinder cone, ground, all 45
components, part-to-part).

| configuration | AUW | T:W |
| --- | --- | --- |
| always-fitted printed parts | 72.3 g | 1.41 (target 1.35) |
| with the bumper | 76.6 g | 1.33 (floor 1.30) |

The rev A set is in `pursuit_printed/out_reva/` (the main `out/` stays rev D). Mount the module flat on
top near the J4 pads, close to the centre: 1.5 g there does not move the CG measurably.
