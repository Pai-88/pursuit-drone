# Rev B, walking first: plan, 30 November 2026

Owner decision, 30 November: make the slow walk work before any faster goal. Simulation evidence only; nothing is built.
Sources: `sim/simulink/ff/RESULTS_ff.md`, `RESULTS_range.md`, `sim/simulink/mc/RESULTS_mc.md`, `sim/motor_op/RESULTS.md`.

## 1 What the simulations say (sim)

| Finding | Evidence |
|---|---|
| Follow at 1.0 m/s, new law, rear sensor | 24 of 40 pass the 90 % mark; 0 of 60 with the stock law and no rear sensor |
| A rear sensor changes more than any law | Without it the shield removes backward lean and a tail draft of 0.15 m/s lands the aircraft |
| The front cap is the front sensor's guaranteed range on dark clothing, 0.9 to 1.9 m | cap 1.4 m/s; a guaranteed 3 m removes it |
| Two vision rules then stop forward lean at a walk start: crouch onset and posture | act 10 to 17 % and 12 to 15 % of walking time at 1.5 m/s |
| 143 ms vision delay or more: no take-off | cause untraced |

## 2 What the board must change

Carrier release e has no pad for XIAO D0 or D2 (DEPLOY_CORE section 2, PCB_SPEC section 6), so a VL53L1X rear sensor cannot
be connected: it shares address 0x29 with the front sensor and needs its XSHUT line. **Update, 30 November:** a rear VL53L1X (Pololu 3415) can be hand-wired to XIAO D0 and the I2C test pads of release e, so no board
change is needed. The owner accepts 37 hand joints and a 95 to 110 mm lead. Open: tail redraw, three firmware defects (study section 5).

| Option | Needs | Open |
|---|---|---|
| R1 rear VL53L1X, release f | one XIAO pin to XSHUT, 4 wire pads, gates rerun, JLC asked again | spare pin: D0 or D2, check the XIAO map |
| R2 rear ToF with an address other than 0x29 on the existing I2C pads | 4 wires only | which part, its mass, dark-cloth range; 130 g limit leaves 1.6 g |
| R3 no rear sensor, calmer rules: let the aircraft lean back at low speed when the rear is unsensed | firmware safety change, owner approval, not recommended | none |

## 3 Order of work, cheapest first

1. Trace the 143 ms take-off fault (code read and SIL).
2. Crouch and posture rules: tell a walker starting from a person crouching, in simulation, with a person model that crouches
   and falls. Pass: no loss of the existing MIS-04 cases, forward hold on a crouch, and the walk start not held back.
3. Rear sensor choice: R1 against R2 on mass, range on dark clothing, firmware cost, board change.
4. If R1: carrier release f, then JLC again. If R2: no board change and release e can be ordered.
5. Thrust stand (cad/stand_r1) and the Matrix checks before motors.
6. Then the walk follow pass mark is judged in SIL with the chosen sensor, the rules and the vffT law, on fresh seeds.

## 4 Not claimed

No number here comes from hardware. Braking, the person model and the plant are estimates.
