# LTspice check of the electrical circuits, PURSUIT-1

The five ngspice circuits of `electrical.md`, drawn in KiCad and run again in LTspice (26.0.2, macOS, batch mode).
Each sheet is the circuit as simulated: the elements, values, models and node names of `sim/electrical/qN_*.cir`.
kicad-cli exports the sheet's SPICE netlist, and LTspice runs that netlist unchanged, with analysis cards added.
Both programs solve the same design values; neither result is a measurement.

Files
- Sheets: `sim/electrical/kicad/qN_*.kicad_sch` (A4, sheets 1 to 5, rev A), written by `gen_circuits.py`;
  `docs/record/fig/sch_q1.pdf` to `sch_q5.pdf`, with SVG copies.
- Netlists: `sim/electrical/kicad/netlists/qN_*.cir` (`kicad-cli sch export netlist --format spice`).
- LTspice decks and results: `sim/electrical/ltspice/` (`run_lt.py`, `qN_*.net`, `out/`; every compared number in
  `out/compare.csv`).
- Charts: `docs/record/fig/lt_q1.pdf` to `lt_q5.pdf`, with PNG copies (`sim/electrical/plots/lt_all.m`).

Run in this order: `python3 sim/electrical/kicad/gen_circuits.py`, `python3 sim/electrical/ltspice/run_lt.py`,
then `matlab -batch "run('sim/electrical/plots/lt_all.m')"`.

Checks on the sheets: the electrical rule check reports 0 errors and 0 warnings on all five, and every exported
netlist matches its ngspice file element for element (nodes, values, models).

## Agreement

535 numbers compared. The two causes of difference, ngspice's iteration tolerance and the time step, were each
checked with a tighter setting (sheets 1, 3 and 4); `run_lt.py` repeats those checks.

| Sheet | Compared | Largest difference | Cause |
|-------|----------|--------------------|-------|
| 1 | 75 voltages | 0.03 mV | ngspice stops its iteration at RELTOL 1e-3; at 1e-6 the gap is 1 uV |
| 2 | 160 times, 2 others | 0.004 ns (0.05 %) | time step |
| 3 | 115 voltages | 0.12 mV | ngspice stops its iteration at RELTOL 1e-3; at 1e-6 the gap is 5 uV |
| 4 | 36 times, 26 currents, 39 voltages | 0.23 ns (1.6 %) at 2 pF; 0.001 mA | both decks use the 2 ns step of the ngspice file; at 0.02 ns the gap is 0.006 ns |
| 5 | 82 numbers | 0.006 mV; 5 us in 87.8 ms | rounding of the ngspice output and time step |

The corner tables in `electrical.md` come from ngspice `op` runs printed to five or six digits. They sit up to
0.19 mV (sheet 1) and 0.09 mV (sheet 3) from ngspice's own DC sweeps, so LTspice was compared with the sweeps.

## 1. Status light option: supply and DATA level

Question: does the strip supply (5 V pad less one 1N4001) stay above 3.70 V, and does the DATA high level clear
0.7 x VDD?

| Case | LTspice | ngspice |
|------|---------|---------|
| VDD, pad 4.75 V, 0 C, 60 mA (lower diode model) | 3.9603 V | 3.9603 V |
| VDD, pad 4.75 V, 0 C, 0.36 A | 3.8920 V | 3.8920 V |
| VDD, pad 5.00 V, 25 C, 30 mA | 4.2711 V | 4.2711 V |
| VDD, pad 5.20 V, 50 C, 5 mA (higher diode model) | 4.5958 V | 4.5958 V |
| DATA high, 3.3 V rail at 3.300 V | 3.2881 V | 3.2881 V |
| DATA high, rail at 3.234 V (-2 %) | 3.2223 V | 3.2223 V |

Verdict: the same as `electrical.md`. The supply stays 0.19 V above 3.70 V at full white. DATA high clears
0.7 x VDD by 0.30 V nominally and by 5 mV at the upper corner with the rail at -2 %; on datasheet limits
(output high 2.64 V) it is not met anywhere. Chart: `lt_q1`.

## 2. Status light option: DATA edge

Question: rise and fall time at the DATA input of LED 1, and the skew they add to the WS2812-2020 bit timing.

| Case | LTspice | ngspice |
|------|---------|---------|
| 15 pF at DATA: rise, 10 to 90 % | 15.40 ns | 15.40 ns |
| 15 pF at DATA: fall | 15.40 ns | 15.40 ns |
| Skew, thresholds at VDD 4.271 V | 10.28 ns | 10.28 ns |
| Skew, VDD 4.596 V, rail at 3.234 V | 39.53 ns | 39.53 ns |
| Capacitance for 80 ns of skew: VDD 4.271 V; 4.596 V; 4.596 V and rail -2 % | 147, 70, 35 pF | 147, 70, 35 pF |
| Strip unpowered, DATA high: current into the input clamp | 5.50 mA | 5.50 mA |

Verdict: the same. T0H at the LED is 290 ns nominally and 260 ns at the worst corner, against 220 to 380 ns;
T1L is 335 and 365 ns, against 220 to 420 ns. Chart: `lt_q2`.

## 3. XIAO supply through the series Schottky

Question: the regulator input (VIN) behind the XIAO's own Schottky, against 3.3 V + I x 0.36 Ohm = 3.426 V at
350 mA.

| Pad 4.75 V, 350 mA, 0 C | 5V pin, LTspice / ngspice | VIN, LTspice / ngspice | Margin |
|--------------------------|---------------------------|------------------------|--------|
| 1N5817, library model | 4.3499 / 4.3499 V | 3.8587 / 3.8587 V | +0.433 V |
| 1N5817 at maximum VF | 4.3225 / 4.3225 V | 3.8313 / 3.8313 V | +0.405 V |
| B5819W at maximum VF | 4.2082 / 4.2082 V | 3.7171 / 3.7171 V | +0.291 V |

The pad voltage at zero margin is 4.317, 4.345 and 4.459 V in both programs. Through the 350 mA burst VIN falls
to 3.717 V, and to 3.612 V with 0.3 Ohm at the pad, in both. Verdict: the same; every option keeps VIN above its
minimum. Chart: `lt_q3`.

## 4. UART links with 1 kOhm in series

Question: edge time behind the 1 kOhm against the bit time, and the current into a board that is not powered.

| Case | LTspice | ngspice |
|------|---------|---------|
| Edge, 7 pF at the pin and 5 pF of wire, 2 ns step | 27.14 ns | 27.18 ns |
| Same, 0.02 ns step | 27.13 ns | 27.13 ns |
| Pin capacitance for a 217 ns edge (460800 baud) | 91 pF | 91 pF |
| Pin capacitance for an 868 ns edge (115200 baud) | 377 pF | 377 pF |
| Current into the unpowered board, rail load 10 Ohm, 1 kOhm fitted | 2.489 mA | 2.489 mA |
| Same, no resistor | 48.01 mA | 48.01 mA |
| Unpowered rail with a 1 kOhm load | 1.291 V | 1.291 V |

The one difference above 0.1 % is at the smallest capacitances: 0.23 ns at 2 pF. Both decks use the 2 ns maximum
step of the ngspice file on a 16 ns edge. At 0.02 ns the two programs agree within 0.006 ns (15.83 ns at 2 pF).
Verdict: the same; the edge is 1.3 % of a bit at 460800 baud, and the 1 kOhm holds the injected current to half
the 5 mA criterion. Chart: `lt_q4`.

## 5. Battery path, cell to the battery pads

Question: voltage at the board and loss in each element at 7, 8.4 and 24 A, the open-circuit voltage at which a
7 A hover first reads 3.30 V and 3.15 V, and a 0.5 s step from 7 A to 24 A.

| 3.7 V open circuit | LTspice | ngspice |
|--------------------|---------|---------|
| Board at 7 A | 3.5108 V | 3.5108 V |
| Board at 8.4 A | 3.4729 V | 3.4729 V |
| Board at 24 A | 3.0512 V | 3.0512 V |
| Total loss at 24 A | 15.57 W | 15.57 W |
| Step: board at 0.102 s, 2 ms after the step starts | 3.2030 V | 3.2030 V |
| Step: board at the end of 0.5 s | 3.0638 V | 3.0638 V |
| Step: board under 3.15 V after | 87.80 ms | 87.80 ms |

A 7 A hover reads 3.30 V at 3.4892 V open circuit and 3.15 V at 3.3392 V; at 24 A the same readings come at
3.9488 and 3.7988 V. Both programs give these to the last digit shown. Verdict: the same. Sheet 5 and both runs
use the 20 AWG, 2 x 50 mm lead of the netlist (3.331 mOhm); the 18 AWG lead now used is 2.93 mOhm (addendum to
`electrical.md`), so every board voltage here is about 3 mV per 7 A low. Chart: `lt_q5`.

## What LTspice did not take as written

1. The ngspice files run their analyses from `.control` blocks (`alter`, `foreach`, `let`, `echo`, `wrdata`),
   which LTspice does not have. The decks use `.dc`, `.tran`, `.op`, `.temp`, `.step` and `.meas`, and `run_lt.py`
   reads the `.log` and `.raw` files. The circuits needed no change.
2. LTspice refuses a `.step` with one value and a second `.param` of the same name. Where a run needs a source
   away from its sheet value (V2 = 1 for the sheet 2 edge times; V3 = 1 and V2 = 0.10 A for the sheet 3 burst;
   V3 = 1 for the sheet 5 step), the deck steps that source over both values and the wanted runs are read.
3. KiCad names a net that carries a local label `/name`, while the behavioural sources read nodes by name
   (`V(amp)`). Every node on the sheets carries a global label, which KiCad exports without the slash, so the
   netlists use the node names of the ngspice files.
4. KiCad turns a diode given only a model name into an empty model of its own (`.model D1.D1N4001_DS D`), a
   default diode. The sheets declare each diode as a SPICE element with its model name, and the `.model` lines sit
   on the sheet as directives.
5. LTspice gives every inductor 1 mOhm of series resistance unless told otherwise. On sheets 2 and 4 that adds
   1 mOhm to 21.3 mOhm of wire, against 363 Ohm and 1033 Ohm of driver and series resistor; no number moves.

## Onboard build: circuits 6 to 9 in both programs

The four circuits of the onboard build (`electrical.md`, circuits 6 to 9) are written once, as include files in
`sim/electrical/net/` (`battery_path.inc`, `q6_loads.inc`, `esc_pwm.inc`, `rail_5v.inc`, `i2c_bus.inc`, `models.inc`),
and both programs read those files unchanged: the ngspice decks `sim/electrical/q6_battery_fuse.cir` to
`q9_i2c_bus.cir` run their analyses from `.control` blocks, and the 14 LTspice decks `sim/electrical/ltspice/q6_*.net`
to `q9_*.net` from analysis cards. `sim/electrical/run_onboard.sh` runs all 18 and then
`sim/electrical/plots/lt_onboard_all.m`, which draws `docs/record/fig/lt_q6` to `lt_q9` from both programs' raw files
(lines LTspice, circles ngspice) and writes every compared number to `sim/electrical/out/onboard_compare.csv`
(669 numbers). Last full run 22 Nov 2026: all 18 decks clean, with `q8_sweep` repeated on its own (item 8 below).

| Circuit | Compared | Largest difference | Cause |
|---------|----------|--------------------|-------|
| 6 battery path | 366 points of pads against current; thresholds; burst; short times | 7e-6 mV; 2.4e-9 V; 8e-9 V; 6e-8 s | rounding |
| 7 bulk capacitor, impedance | 64 cases at 24, 48, 96 kHz and the peak | 6e-9 Ohm | rounding |
| 7 bulk capacitor, 14 throttle steps | rms in the 470 uF and the lead; 5 V, MaixCAM, XIAO lowest | 0.016 A; 0.5 mV | time step |
| 7, peaks of the 30 ns switching spikes | peak to peak, lowest and highest pad voltage | 0.35 V hover, 1.0 V burst (case 12) | where the steps fall on a 30 ns edge at a 50 ns maximum step |
| 8 5 V rail | 54 corners x 5 voltages; sweep; transients | 0.14 mV; 1 uV and 4.5 uA; 0.2 mV | ngspice reads its corners after a 3 ms settle (below) |
| 9 I2C | rise times; lowest voltages | 0.2 ns; 3 mV | time step |

The spike peaks of circuit 7 are the one quantity the programs do not settle: they sample a 30 ns edge with steps of
up to 50 ns. `electrical.md` quotes them from ngspice and draws its conclusions from the rms currents and the minima
of the in-phase cases, which both programs give alike.

Added 22 Nov 2026: `q7_polymer.net`, `q7_polydrift.net` and `q9_revc.net` (the fixes in
`docs/review/POWER_FIXES_2026-11-22.md`), so `run_onboard.sh` now runs 4 ngspice and 17 LTspice decks and compares 763
numbers. Polymer bank, 7 cases: rms within 0.08 A, 5 V pad within 1.4 mV, pads after a 1 us average within 6 mV; the
unaveraged 30 ns spike peaks differ by up to 0.5 V, as above. I2C revision C, 16 cases: rise within 0.1 ns, lowest voltage
within 0.6 mV. The two polymer decks set `gminsteps=0` (LTspice reached the operating point by source stepping after its
Gmin stepping failed; the results did not move). The KiCad sheets and LTspice schematics still match their decks.

### What LTspice and ngspice did not take as written (onboard circuits)

1. LTspice gives every inductor 1 mOhm of series resistance unless told otherwise, and ngspice refuses an `Rser` on an
   inductor. Each deck sets `ltrser` (1 mOhm in LTspice, 0 in ngspice) and the include files take it off the wire
   resistor beside each inductor, so both programs solve the same circuit.
2. LTspice refuses a second `.param` of a name, so a value a deck steps is defined only in the deck, never in an
   include file.
3. LTspice allows three nested `.step` lists. `q8_dc.net` folds set point and diode model into one index through
   `table()`.
4. A constant-power load fed straight from the pad voltage is a negative resistance across the lead inductance and
   oscillates in both programs. The hover load divides its power by the pad voltage through a 0.1 s low-pass (the
   flight controller cannot change the throttle faster); faster than that the motors draw a fixed current.
5. Circuit 7 switches four motors at 96 kHz with 30 ns edges. Pulse sources with breakpoints at every edge stopped
   ngspice (time step too small); the carriers are triangle functions of time in behavioural sources instead.
   Trapezoidal integration rang point to point on the edges at a 50 ns step, so both programs use Gear integration,
   and ngspice needs `reltol` 0.003 (0.001 by default) to finish the cases without the 470 uF; LTspice uses the same.
6. ngspice keeps the `.nodeset` guesses of the 5 V regulator in the operating point it reports, which put 4 mV on the
   XIAO's VIN. Its corners are read after a 3 ms transient from that point; LTspice reads its operating point
   directly. They then agree within 0.14 mV.
7. ngspice options set in a `.control` block are lost at each `reset`; the decks carry them on `.options` lines.
8. One LTspice run (`q8_sweep`) stopped part way in the full run, leaving a log with no closing time line and an empty
   raw file, and reporting nothing. It ran cleanly when repeated. `run_onboard.sh` now reports any LTspice run whose
   log lacks its elapsed time or whose raw file is empty.

## Onboard build: the four circuits as LTspice schematics

`sim/electrical/ltspice/asc/` holds each onboard circuit as an LTspice schematic, with a plot-settings file of the
same base name, so that LTspice opens the run with the panes of the matching chart:

| Schematic | Mirrors | Analysis | Panes (`.plt`) |
|-----------|---------|----------|----------------|
| `q6_battery_fuse.asc` | `q6_burst.net` | 24 A for 0.5 s from the 3.30 V hover point, fuse 1 uOhm and 2.5 mOhm | V(pad), I(Vilead), 0 to 1 s |
| `q7_bulk_cap.asc` | `q7_tran.net`, cases 1 to 3 | throttle step: no 470 uF; 470 uF, clocks in phase; a quarter period apart | V(pad), I(Vibk), V(v5), 0 to 12 ms |
| `q8_rail_5v.asc` | `q8_tran.net` | Wi-Fi burst and MaixCAM step, six set-point and loop cases | V(v5), V(mx), V(xvin), 0 to 14 ms |
| `q9_i2c_bus.asc` | `q9_edges.net` | SCL edges, seven pull-up cases | V(sclf), V(sclm), 4.95 to 5.75 us |
| `q6_short.asc` | `q6_short.net` | a 1 and a 20 mOhm short at the pads, 4.1 and 3.4 V open circuit | I(Vilead), V(i2t), 0 to 0.2 s |
| `q9_drive.asc` | `q9_drive.net` | the falling SCL edge for drive strengths 0 to 3 | V(sclf), V(sclm), 3.698 to 3.728 us |

Each sheet draws its circuit part for part with the deck's element names and values; the 5 V rail on sheet 7 comes
in by `.include` because sheet 8 draws it. The sheets are built by `build_asc.py` (with `asc_tools.py`) through the
schematic operations of ltspice-mcp 0.5.0 on spicelib's AscEditor, pointed at the LTspice symbol library: every part,
wire and net label goes in through `add_component`, `connect` and `add_net_label`, with their pin, crossing and
net-short checks; parts sit on the 16-unit grid and every wire is horizontal or vertical. `build_asc.py --check`
netlists each sheet with `LTspice -netlist` and compares it with its deck element by element and node by node,
values at every step and every analysis and `.meas` card; `--run` runs the sheet in LTspice and compares its `.meas`
with the deck's log. Results, 22 Nov 2026 (`sim/electrical/out/asc_check.txt`):

| Sheet | Netlist against its deck | `.meas` against the deck run |
|-------|--------------------------|------------------------------|
| 6 | 31 elements, 23 nodes: the same | identical |
| 7 | the same (cases 1 to 3 of the deck's 1 to 5) | within 1e-4 relative on rms, minima and maxima; spike peak to peak within 6e-4; the 0.7 mV 5 V ripple within 3 uV |
| 8 | the same, plus LTspice's own `standard.dio` line for the diode symbols (unused) | identical (6e-12) |
| 9 | the same | within 2e-7 relative |
| 6, short | the same | within 2e-7 relative |
| 9, drive | the same | identical (3e-12) |

The small differences on sheet 7 come from the order in which LTspice meets the elements, which moves its time steps
on a switching waveform. The `.raw` and `.log` of each sheet's run sit beside it. LTspice plot panes carry no title;
each pane is named by its trace.

## Onboard build: KiCad sheets 6 to 9

`sim/electrical/kicad/gen_onboard.py` draws circuits 6 to 9 as KiCad 10 sheets on A4, "Sheet 6 of 9" to "Sheet 9 of 9":
`q6_battery_fuse.kicad_sch`, `q7_bulk_cap.kicad_sch`, `q8_rail_5v.kicad_sch` and `q9_i2c_bus.kicad_sch`, exported to
`docs/record/fig/sch_q6.pdf` to `sch_q9.pdf` with PNG copies at 200 dpi. The parts sit in named blocks packed edge to
edge in rows with one 2.54 mm gutter. Each sheet is the circuit of its ngspice deck with the deck's element and node
names (every net carries a global label), its `.param` defaults (ngspice values: `ltrser` 0, so each wire carries its
full resistance) and its `.model` and coupling cards; sheet 7 takes the 5 V rail by `.include`, as its deck does. The
run is gated: the layout checks of `gen_circuits.py`, every caption and wire inside its block, the electrical rule
check with no error or warning, and the exported netlist equal to the deck element for element and node for node,
values evaluated with each side's `.param` defaults and behavioural expressions as text. Result, 22 Nov 2026: 0 ERC
violations on all four; 31, 69 (with the included rail), 42 and 40 elements, every one matching. Two points the
generator handles: a raw SPICE source (a `PWL` or `PULSE` with parameters in it, or `DC 0 AC 1`) loses the library
symbol's model-type field, or KiCad writes the source as a broken model line; and the switch of sheet 6 has input-type
control pins, so a PWR_FLAG on its control net tells the rule check the net is driven. Long behavioural expressions are in each sheet's notes; the netlist carries them in full.
