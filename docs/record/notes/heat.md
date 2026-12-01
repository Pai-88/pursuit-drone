# Heat: every source, every scenario, PURSUIT-1

Thermal study of the 110.2 g aircraft as built (frame v3.4, four GTS V3 1003 18000KV on Gemfan 2015 props in PLA
lip-duct guards, BetaFPV Matrix 1S 5IN1 II solder-free version with each motor lead soldered to the back of its socket
pin, XIAO ESP32-S3, C04 camera, 3901-L0X, Molicel P30B under the PLA canopy). Simulation only: nothing here is
measured, and most of the motor and board coefficients are estimates. Results are therefore bands, and section 8 lists
the bench measurements that would replace them. Date 2026-11-22.
Tags: (spec) data sheet, vendor page or CAD value; (calc) derived by the formula given; (est) engineering estimate;
(sim) result of a simulation in this repository. Source keys in brackets are listed in section 11.

Charts (MATLAB, house style, `docs/record/fig/`): `heat_network`, `heat_scenarios`, `heat_locked`, `heat_pod_field`,
`heat_arm`, `heat_tornado`, `heat_montecarlo`, `heat_limits` (vector PDF and 300 dpi PNG; the 3D field PDF holds the
300 dpi picture). Code: `sim/heat/` (`run_all.m`, about 1 min with the stored Monte Carlo, 8 min without). Every number
below is in a table of `sim/heat/out/`.

## 1. Answer in one table

Hottest normal case per limit, nominal inputs; Monte Carlo of the hover and powered soak at 25 C room (2400 draws);
stacks at 35 C room.

| Limit | Hottest normal case | Peak, C | Margin | Monte Carlo 5 / 50 / 95 %, 25 C | Share over | All inputs hot / root sum square, 35 C |
|---|---|---|---|---|---|---|
| PLA motor seat 55 C (creep onset) | hover 35 C | 50.2 | 4.8 K under | 35 / 39 / 45 C | under 0.1 % | 110 / 59 |
| PLA motor seat 60 C (Tg) | hover 35 C | 50.2 | 9.8 K under | as above | 0 % | 110 / 59 |
| Magnets 80 C (N grade) / 120 C (H) | hover 35 C | 44.2 | 36 / 76 K under | 31 / 34 / 37 C | 0 % | 74 / 50 |
| Winding 155 C (class F) | ten 24 A bursts | 54.1 | 101 K under | 36 / 41 / 49 C | 0 % | 128 / 64 |
| ESC MOSFET junction 150 C | ten 24 A bursts | 125.0 | 25 K under | 79 / 99 / 128 C | 0.5 % | 357 / 143 |
| VTX 80 C | hover 35 C | 105.4 | **25 K over** | 84 / 102 / 125 C | 98.6 % | 289 / 141 |
| Flight board MCU 85 C | hover 35 C | 93.6 | **8.6 K over** | 72 / 88 / 111 C | 60 % | 267 / 126 |
| ESP32-S3R8 65 C (ambient rating) | hover 35 C | 59.1 | 5.9 K under | 44 / 49 / 55 C | 0 % | 84 / 68 |
| Cell 60 C | hover 35 C | 59.5 | 0.5 K under | 46 / 51 / 57 C | 0.7 % | 92 / 69 |
| PLA canopy and saddles 54 C | hover 35 C | 55.5 | **1.5 K over** | 42 / 47 / 52 C | 1.2 % | 97 / 64 |
| PLA camera cradle 55 C | hover 35 C | 51.9 | 3.1 K under | 36 / 41 / 49 C | 0.2 % | 68 / 62 |

The motor mount is safe in normal flight; the VTX is not, and the flight board passes its limit in a warm room. A
jammed rotor is the case that can destroy the mount (section 5). Hottest room that keeps each limit in a nominal hover
followed by 30 min powered on the floor (sim, linear between the runs at 0, 20, 25 and 35 C, `out/hottest_room.csv`):
PLA seat 39.6 C for 55 C and 44.3 C for 60 C, ESP32-S3 41.3 C, camera cradle 38.3 C, cell 35.5 C, canopy and saddle
PLA 33.5 C, board MCU 26.7 C, VTX 10.3 C.

Repeated 24 A bursts (2 s in every 10 s for 5 min, 25 C room) are a stress case kept out of the table: MOSFETs 159 C,
VTX 126 C, board 119 C, cell 60.2 C and canopy 54.2 C over their limits, while the winding (61 C) and the seat (49 C)
stay inside theirs.

## 2. Model

### 2.1 Network (`ht_build.m`, `ht_rhs.m`, `ht_src.m`, `ht_seg.m`)

Nodes, one motor group of ten repeated four times (or one jammed plus three for the locked rotor), with every link to a
shared node carrying the multiplicity:

| Part | Nodes |
|---|---|
| Motor | winding copper W, stator steel S, base and bearing tube B, rotor (bell, magnets, shaft) R, air inside the bell Ai |
| Mount | PLA seat layer Pt (0.4 mm under the base), PLA under the base Pb (1.2 mm), pod annulus to r 8 mm with the arm roots Pr |
| Wiring | motor leads L (three 5 cm leads), ESC stage F (three dual MOSFETs) |
| Board | flight board PCB, VTX, 5 V regulator BEC |
| Companion and sensors | ESP32-S3 under its shield Xd, XIAO board Xp, camera Cam, PLA cradle cheeks Ck, flow sensor Fs |
| Cell (reused) | the 27 nodes of `sim/thermal/th_network.m` at its nominal bound: cell, 22 canopy strips, domes, bay air, saddles, frame plate |

The cell network is called, not copied: its board boundary (room + 30 K in `sim/thermal`) becomes the PCB node here,
its room boundary the room. Its three board links were sized for the 30 mm placeholder outline of `params.json`; they
are scaled to the 25.5 mm board [BG] (area for the bay and plate faces, width for the cell strip), and the bay-air
link is cut to the 73 % of the board under the cell, the rest being an open-air link of its own. 45 states (55 with
two motor groups) plus charge drawn and two energy books; ode15s with a sparsity pattern, one call per segment, relative
tolerance 1e-5.

Heat sources:
- Motor: copper loss I_m^2 R_w(T) with R rising 0.393 %/K, in the winding; lead loss I_m^2 R_lead(T) in the lead node;
  no-load loss P_nl(n) = 0.70 W x (n / n_hover)^1.8 split 60 % stator iron, 25 % rotor (magnet eddy current, windage),
  15 % bearings (half to rotor, half to base).
- ESC: conduction I_m^2 x 2 R_ds(on)(T_j), R_ds(on) rising 0.4 %/K; switching V I f t_sw + 2 V_body I t_dead f + 2 Qg Vg f
  at 96 kHz [BG]; ESC MCU 0.033 W.
- Motor connection: each lead is soldered to the back of its JST-1.25 socket pin [BD], so the mated contact is not in
  the current path; the pin and its two solder joints, I_m^2 x 2 R_c with R_c rising like copper with the board
  temperature, heat the board.
- Board: VTX DC draw less 25 mW radiated; flight controller, receiver, OSD and 3.3 V regulator; 5 V regulator loss
  P_5V (1 / eta - 1) on the VTX, companion, camera, flow sensor and status light; board copper I_cell^2 R_pcb;
  battery pigtail as two copper fins with their own Joule heat.
- Companion: chip power into Xd; input diode (0.39 V [EL]) and SGM6029 loss (eta 0.94 [SG]) into Xp.
- Cell: I^2 (kR R(Q) + R_con) with R(Q) and the open-circuit voltage from the digitised P30B curves
  (`sim/thermal/p30b_polarisation.m`); status light half into the cell, half into the ridge strips (as `sim/thermal`).
- Current: the cell supplies the summed electrical power, V_board = Voc(Q) - I (kR R(Q) + 9.63 mOhm) [EL]; a flight
  ends when V_board falls to 3.15 V [DC].

Motor operating point (`ht_motor_cal.m`): the documented 5.80 W per motor drive at hover (23.2 W for four [DC], vendor
g/W with the lip-duct saving) is split with E = n / Kv at the hover speed: P_e = E I + I^2 R_loop + P_sw gives
I = 3.33 A through the winding, mechanical power 4.71 W, shaft power 4.01 W, implied figure of merit 0.51 against the
BEMT's 0.50 [AS] (calc). At other air densities the shaft power and speed scale as (rho_ref / rho)^0.5 (momentum theory
at fixed thrust). Idle (DShot idle 5.5 %): 3590 rpm, 0.16 A per winding (calc). Burst: 24 A at the cell [DC], 70 %
duty [BF], so 8.3 A per winding, speed 1.41 x hover (est). Locked rotor: I = d V_b / R_loop(T), no back EMF, driven
90 % of the time (Bluejay restart cycle [BJ]).

Hover at 25 C, mid-flight (t = 9 min, `out/heat_budget.csv`): the cell gives 7.39 A at 3.62 V on the board (6.6 A at
take-off, 8.5 A at landing: constant power on a falling voltage), and each motor drive takes 5.93 W, a little over the
5.80 W calibration because its copper and MOSFETs are warm. Per motor: winding 0.57 W, stator iron 0.42, rotor 0.23,
base 0.05 (motor 1.27 W), leads 0.23, ESC stage 0.42, socket pins and joints 0.03. Flight board 3.50 W: four ESC stages
1.66, VTX 0.73, flight controller and receiver 0.55, 5 V regulator 0.28, socket pins 0.11, board copper 0.11, battery
pigtail 0.06. Cell 1.45 W, companion 0.45, camera 0.55, flow sensor 0.20.

### 2.2 Temperature-dependent properties and correlations (`ht_air.m`, `ht_conv.m`, `ht_hcv.m`, `ht_cp.m`)

Air: k, viscosity (Sutherland), density (ideal gas), cp and Pr at each link's film temperature, every call. Specific
heats: PLA 1250 J/(kg K) at 25 C plus 5 J/(kg K) per K and a 500 J/(kg K) step through Tg at 60 C [PL2]; copper,
aluminium and steel linear in T. Radiation as eps sigma A (Ti^4 - Tj^4).

| Surface | Correlation | Speed (sim, scaled CFD) |
|---|---|---|
| Bell outside | rotating cylinder Nu = 0.133 Re_w^(2/3) Pr^(1/3) [HT] at the speed relative to the swirl, cube-summed with an axial flat-plate term and natural convection | axial 10.3 m/s, swirl 4.4 m/s [CF] |
| Rotor-stator gap, 0.25 mm | Taylor-Couette, Becker and Kaye [HT] | rotor speed |
| Inside the bell | 160 W/(m2 K) at hover (flat plate at half the bell surface speed), through-flow 6e-5 m3/s (downwash dynamic pressure through about 17 mm2), both scaled with speed (calc, est) | |
| Spokes and keel | cylinder in cross flow (Churchill and Bernstein) on 1.2 mm | 12 to 19 m/s at r 8 to 19 mm, 2 to 4 m/s near the wall [CF] |
| Pod top and rim, exposed base ring, pod underside | flat plate at 0.6 x, 0.5 x and 0.3 x the flow round the pod rim (est) | 12.0 m/s round the rim [CF] |
| Board, VTX, companion, flow sensor, camera | flat plate or cylinder at 1.0, 1.5 and 2.0 m/s (est) with natural convection | |
| Everything at rest | natural convection, Churchill and Chu, Lloyd and Moran [HT], at the actual temperature difference | |
| On the floor | still-air gap to the floor, k / 1.5 mm (XIAO) and k / 1.4 mm (flow sensor) [DC] | |

CFD speeds: lip-duct OpenFOAM field `sim/duct_cfd/fig_record/data/lip/cells.csv` at 24.25 gf, scaled by
sqrt(27.55 / 24.25) = 1.066 to the hover thrust (momentum theory; disk induced velocity 7.5 m/s, calc).

### 2.3 One-dimensional fin model of the arm (`ht_fin1d.m`)

The seat edge held at the base's rise; the pod annulus (r 4.8 to 8 mm, 1.6 mm) as a radial fin with both faces cooled;
at the rim the three teardrop spokes (4.0 mm2, 9.5 mm perimeter) and the keel (6.6 mm2, 13.4 mm) as straight fins to the
guard throat at 26.55 mm with h(r) from the CFD; the pod under the seat as a series path; finite differences.

### 2.4 3D CalculiX model of the pod and arm (`pod3d.py`)

`frame_only.step` intersected in gmsh with a box round motor 1 (x and y 10 to 72 mm): pod, three spokes, keel, fillets,
the lip-duct guard, web, a corner of the core plate with a standoff and the rib. Straight-sided C3D10 from gmsh tets:
main mesh 0.22 to 0.9 mm (124,477 nodes, 62,663 elements, 4.69 g of PLA), coarse 0.4 to 1.6 mm (55,483 nodes).
CalculiX 2.23 `*HEAT TRANSFER`, steady (hover films, rest films) and transient (seat stepped by 1 K at t = 0, 600 s),
two threads. The seat (pod top under the base, r 4.8 mm, and the two locating pins, 66.5 mm2 in the mesh) is held at
+1 K; every other face carries the same film coefficients as the network and the fin model (`ht_pod_bc.m`); the cut faces
are adiabatic. Linear: any temperature is room + (seat - room) x the solution.

### 2.5 Sensitivity, stacks, Monte Carlo (`run_all.m`, `ht_mc.m`)

32 uncertain inputs (table in section 3, marked U) each from low to high with the rest nominal (tornado), on the flight
to the landing threshold and 30 min powered soak at 25 C, and on the bench at steady state. Stacks at 35 C: every input
at the side that heated the node in the tornado (arithmetic), and the nominal 35 C peak plus the root sum square of the
one-at-a-time rises. Monte Carlo: 2400 draws, each input triangular (low, nominal, high), independent, seed 20261122;
both cases per draw; no draw failed. The canopy limit takes the hotter of the canopy strips and the saddles at every
step: in time, draw by draw and in each stack.

### 2.6 Checks (`out/checks.csv`)

| Check | Result |
|---|---|
| Energy: heat made = heat stored + heat to the room, every run | closes to 2.4e-7 of the heat made at worst |
| Steady hover by Newton against 4 h of transient (charge held) | 1.5e-7 K largest difference over 45 nodes |
| Solver tolerance 1e-5 against 1e-8, flight and soak | 0.003 K largest peak change |
| Vendor point: 10.8 A for 3 s from 25 C, vendor reads 70 C on GF2015 (63 to 82 C over eight props) [M1] | winding 55.7 C, stator 44.7 C, bell 28.0 C; 68.4 C with all 68 mOhm in the winding |
| Hand bound for that point, winding and stator adiabatic: (I^2 R_w + iron) t / C | 33.8 K, against 30.7 K (winding) simulated |
| 3D coarse against main mesh, hover mount conductance | 5.2 % |
| Mount conductance in hover: network / 1D fin / 3D | 5.64 / 10.54 / 7.48 mW/K |
| Network calibrated to 3D in hover (radial PLA links x 1.86), then compared at rest | 3.73 against 2.98 mW/K (+25 %) |
| Effect of that calibration on the seat peak | -0.71 K (the calibrated network is the one used) |

## 3. Inputs

U: swept in the tornado and the Monte Carlo (low / nominal / high).

| Input | Value | Tag | Source |
|---|---|---|---|
| All-up mass; hover thrust per motor | 110.2 g; 27.55 g | (spec), (calc) | [DC] |
| U Hover power per motor drive, ESC included | 4.64 / 5.80 / 6.96 W | (calc) | 23.2 W / 4 [DC], +-20 % (BEMT accuracy) [AS] |
| U Hover rotor speed | 21,500 / 25,500 / 31,000 rpm | (calc), (est) | vendor table through the motor law 22,500; BEMT 26,800 at 24.25 gf scaled, 28,600 [AS] |
| Kv; configuration; stator | 18000 rpm/V; 9N12P; 10 x 3 mm | (spec) | [M1] |
| U Motor resistance lead to lead, 20 C | 46 / 68 / 75 mOhm | (spec) | 68 [M1]; 75 [M2]; 46 [M3] |
| U Share of it in the 5 cm leads | 0 / 0.3 / 0.5 | (est) | 30 AWG would be about 0.5 |
| Copper temperature coefficient | 0.393 %/K | (spec) | |
| U No-load loss at hover speed | 0.35 / 0.70 / 1.20 W | (calc) | 1.3 A at 5 V, about 6.3 W at 88,000 rpm [M1], scaled by speed^1.3 to ^2.3 |
| U Iron share of the no-load loss | 0.4 / 0.6 / 0.8 | (est) | rotor 0.25, bearings 0.15 nominal |
| Motor masses: copper (U 0.30 / 0.45 / 0.60 g), insulation 0.05, stator 0.75, base 0.45, bell 0.55, magnets 0.55, shaft and races 0.28 g | 3.45 g total | (est) | total and dimensions [M1] |
| U Winding to stator; U stator to base; U bearings | 0.15 / 0.35 / 0.80; 0.10 / 0.25 / 0.60; 0.01 / 0.02 / 0.05 W/K | (est) | |
| U Inside-bell convection and through-flow, multiplier | 0.4 / 1 / 2 | (est) | 160 W/(m2 K), 6e-5 m3/s at hover (calc) |
| U Bell outer convection, multiplier | 0.7 / 1 / 1.4 | (est) | correlation scatter [HT] |
| Air gap; bell outer area; emissivity of the bell | 0.25 mm; 354 mm2; 0.8 | (est), (calc) | |
| U Base to PLA contact | 300 / 800 / 3000 W/(m2 K) | (est) | dry metal joints about 1000 [CT] |
| Seat area; screws base to pod underside | 55 mm2; 0.008 W/K | (calc), (est) | base footprint r 4.8 mm less the bore and holes [CAD] |
| U PLA conductivity | 0.13 / 0.16 / 0.20 W/(m K) | (spec) | 0.13 [PL1]; printed 0.18 to 0.20 [PL2] |
| PLA density; emissivity; cp | 1240 kg/m3; 0.92; section 2.2 | (spec) | [BP], [PL3], [PL2] |
| U Pod and arm convection, multiplier | 0.6 / 1 / 1.5 | (est) | CFD speed and wake turbulence |
| Pod, spokes, keel geometry | pod 16 x 1.6 mm, spokes 1.2 x 4.0 mm, keel 1.2 mm x 4 to 7 mm, throat 26.55 mm | (spec) | `params.json`, `frame.py` [CAD] |
| U MOSFET on-resistance per conducting FET, 25 C | 6 / 12 / 25 mOhm | (est) | part not published ("12 MOS tubes") [BG] |
| U MOSFET stage to board; VTX to board | 10 / 20 / 40; 10 / 20 / 35 K/W | (est) | |
| U Switching loss, multiplier | 0.5 / 1 / 2.5 | (est) | 96 kHz [BG]; t_sw 25 ns, dead time 30 ns |
| U Socket pin and its two solder joints, per motor phase | 0.5 / 1 / 2 mOhm | (est) | lead soldered to the back of the JST-1.25 socket pin; the mated contact, rated about 1 A, is bypassed [BD] |
| U VTX DC draw at 25 mW | 0.50 / 0.75 / 1.20 W | (est) | BetaFPV Air VTX 150 mA at 25 mW [BG]; sibling board measured 22 to 59 mW out [OL] |
| U Flight controller, receiver, OSD, 3.3 V regulator | 0.35 / 0.55 / 0.90 W | (est) | STM32G473 about 29 mA at 170 MHz [ST]; ESP8285 15 to 73 mA, SX1280 8 mA [E8] |
| U 5 V regulator efficiency | 0.80 / 0.88 / 0.92 | (est) | boost from one cell [BG] |
| U Board copper | 1 / 2 / 5 mOhm | (est) | |
| U Board convection, multiplier | 0.5 / 1 / 2 | (est) | 1.0 m/s round the board, below the rotor inlets |
| Board size, mass | 25.5 x 25.5 mm, 4.1 g | (spec) | [BG] |
| Standoffs; pigtail | 0.003 W/K; 2 x 18 AWG, 70 mm, 2.93 mOhm | (calc), (spec) | [EL] |
| U Companion draw at its 5 V pin | 0.30 / 0.45 / 0.65 W | (est) | Wi-Fi active about 100 mA [XW], 160 MHz [DC], TX 340 mA peak [E3] |
| U Companion mount to the plate | 0.003 / 0.010 / 0.030 W/K | (est) | foam tape |
| U Camera draw | 0.35 / 0.55 / 0.80 W | (est) | RunCam Nano 3, 110 mA at 5 V [RC]; C04 not published |
| Flow sensor; status light | 0.20 W; 0.12 W flying, 0.05 W on the ground | (spec), (est) | 40 mA at 5 V [EL]; [TH] |
| U Convection under the plate and at the nose, multiplier | 0.5 / 1 / 2 | (est) | 1.5 and 2.0 m/s |
| U Cell resistance multiplier; U canopy outside convection; U bay air exchange | 0.85 / 1 / 1.5; 30 / 18 / 8 W/(m2 K); 100 / 20 / 0 cm3/s | (est) | [TH] |
| Cell path outside the cell; landing threshold | 9.63 mOhm; 3.15 V | (calc), (spec) | [EL], [DC] |
| Output limit; idle; burst current | 70 %; 5.5 %; 24 A | (spec) | [BF], Betaflight default, [DC] (vendor table interpolated) |

Limits: PLA heat deflection 54 C at 1.8 MPa, 57 C at 0.45 MPa, Vicat 57 C, Tg 60 C [BP], used as a 55 to 60 C band
for the motor seat and 54 C for the canopy as in `sim/thermal`; printed PLA creeps several times faster at 40 C than at
25 C and ruptures in about 25 min at 60 C under 10 MPa [CR]. NdFeB N 80 C, H 120 C [SM], grade unknown. Magnet wire
class F 155 C, H 180 C [MW], class unknown (the same maker claims a 260 C class on a larger motor [M1]). MOSFET junction
150 C (est). VTX 80 C (operating range of the sibling board [OL]). STM32G473CEU6 85 C ambient (suffix 6) [ST]. The
XIAO's chip is an ESP32-S3R8 [XW], rated -40 to 65 C ambient, 85 C only with PSRAM ECC enabled [E3]: the 85 C of the
brief is the wrong limit for this part. The chip-under-shield node is compared with the ambient rating, which is
conservative. Cell 60 C, can 80 C [TH].

## 3b. Pod and arm: network, 1D fin and 3D

| Hover (rest) | Network | Network calibrated | 1D fin | 3D main (coarse) |
|---|---|---|---|---|
| Seat to room through the PLA, mW/K | 5.64 (2.99) | 7.48 (3.73) | 10.54 (3.49) | 7.48 (2.98); 7.87 (3.05) |
| Pod rim rise over the seat's rise | 0.066 (0.40) | 0.105 (0.51) | 0.025 (0.35) | 0.026 (0.38) |

(sim) The PLA is a heat barrier. In hover the heat that enters a spoke is gone within 0.45 mm (fin parameter, calc); the
four arms carry 1.5 % of the mount's heat, the pod faces the rest. 1D and 3D agree along the spokes over four decades
(`heat_arm`); the 1D model overstates the total by 40 % because it holds the whole seat edge at the seat temperature.
At steady hover (`out/heat_budget.csv`) the mount takes 0.13 W of a motor's 1.27 W (0.08 W through the contact, 0.05 W
through the screws); the bell's outer convection takes 0.55 W, the air drawn through the bell 0.40 W, the prop 0.03 W
and radiation 0.01 W, and the stator-to-rotor gap carries 0.22 W inside. So the PLA under the base runs within 1 K of
the base, and the seat temperature is set by the motor.

## 4. Results per scenario

Scenarios (`ht_scenarios.m`, `heat_scenarios`, `heat_locked`): flights hold hover thrust from a full cell to 3.15 V at
the board (17.6 to 19.2 min) and then sit 30 min on the floor, disarmed, with the avionics and the VTX on. Peaks in C,
nominal inputs; times from the start (`out/scenario_summary.csv`, `out/timeseries_*.csv`), jammed-rotor times from the
crash.

| Scenario | Hottest node, peak | Its limit, margin | Other limits passed, and when |
|---|---|---|---|
| Bench, props off, still air, 60 min, 25 C | VTX 82.9 | 80 C, 2.9 K over | VTX 70 C at 2.0 min, 80 C at 5.1 min |
| Armed idle on the floor, 2 + 10 min, 25 C | VTX 76.3 | 80 C, 3.7 K under | none |
| Hover at 0 C (19.2 min), then on the floor | VTX 69.4 | 80 C, 10.6 K under | none |
| Hover at 20 C (18.3 min), then on the floor | VTX 90.0 | 80 C, 10.0 K over | VTX at 2.2 min; board 78.0, 7.0 K under 85 C |
| Hover at 25 C (18.1 min), then on the floor | VTX 95.2 | 80 C, 15.2 K over | VTX at 1.6 min; board 83.2, 1.8 K under 85 C |
| Hover at 35 C (17.6 min), then on the floor | VTX 105.4 | 80 C, 25.4 K over | VTX at 0.9 min; board 85 C (93.6) at 2.2 min; saddle PLA 54 C (55.5) at 16.6 min; cell 59.5, 0.5 K under 60 C |
| Ten 24 A bursts, one every 2 min, 25 C | MOSFET 125.0 | 150 C, 25.0 K under | VTX (98.7) at 1.6 min; board (89.3) at 4.1 min |
| Repeated 24 A bursts, 2 s in every 10 s for 5 min, 25 C | MOSFET 159.4 | 150 C, 9.4 K over | as in hover, then board (118.5) at 8.1 min, cell 60 C (60.2) at 12.9 min, canopy 54 C (54.2) at 16.3 min; VTX 125.5 |
| Jammed rotor, ESC start limit working (10 % drive) | VTX 94.0, from the flight | 80 C, 14.0 K over | PLA seat 55 C 1.8 min and 60 C 3.1 min after the crash (peak 64.9); winding 69 |
| Jammed rotor, limit ignored, 70 % for the 2.3 s recovery, then 30 % | MOSFET 278 | 150 C, 128 K over | section 5 (seat 193, winding 220) |
| Jammed rotor, limit ignored, 70 % throughout | winding 583 | 155 C, 428 K over | section 5 (seat 491) |
| The same, pilot disarms 5 s after the crash | leads 313 | 150 C, 163 K over | MOSFET 301, winding 142, seat 88.8; section 5 |
| Vendor full-throttle point, 10.8 A for 3 s from 25 C | MOSFET 106.5 | 150 C, 43.5 K under | none (winding 55.7) |

Other peaks, hover at 25 C: winding 42.8, stator 42.1, base 40.7, PLA seat 39.7, magnets 33.9, leads 35.7, MOSFET 91.5,
ESP32-S3 49.6 (on the floor afterwards), XIAO board 45.1, camera 48.2, cradle 42.6, flow sensor 38.7, cell 49.1 at
landing, canopy 45.0, saddle 45.3, bay air 38.3, plate 42.7. The motor and seat peak at landing and cool on the floor
(the motor stops making heat when the rotors stop, and the seat follows the base down); the board drops from 83 to
70 C, the VTX from 95 to 83 C, and the companion rises from 44 to 49 C because the floor gap insulates it less than the
downwash cooled it.

Board and VTX as built against the remaining board changes (sim, `out/design_changes.csv`; hottest room for each limit
interpolated between the three rooms):

| Room | As built: board / VTX | Board convection doubled (about four times the air speed over it) | VTX at the low end of its draw (0.45 W) | Both |
|---|---|---|---|---|
| 20 C | 78.0 / **90.0** | 63.4 / 75.1 | 72.4 / 78.8 | 59.3 / 65.3 |
| 25 C | 83.2 / **95.2** | 68.6 / **80.2** | 77.7 / **84.0** | 64.5 / 70.5 |
| 35 C | **93.6** / **105.4** | 79.0 / **90.5** | **88.1** / **94.4** | 74.9 / **80.8** |
| Hottest room, board 85 / VTX 80 | 26.7 / 10.3 C | 40.8 / 24.8 C | 32.0 / 21.1 C | 44.7 / 34.2 C |
| Bench, props off, steady, 25 C | 70.0 / **83.0** | 62.2 / 74.5 (a fan) | 61.8 / 69.2 | 55.4 / 62.4 |

Pit mode on the bench (PA off, 0.25 W left, est): board 56.8, VTX 60.9. An insulating washer (0.5 mm glass epoxy) under
each motor lowers the seat by 1.4 K and changes nothing else.

## 5. Jammed rotor: what stops it, and when

What the configuration does after a crash that jams one prop (`betaflight_matrix1s.txt`, `firmware/src/companion`):
1. The companion: tipped past 30 deg the range is no height, so it sinks 1.5 s at the hover estimate less 0.06, then
   ramps throttle to zero in 0.8 s, then sits GROUNDED at zero throttle. It cannot disarm: ARM is the pilot's switch,
   by design [DC].
2. Betaflight 2026.6.2: switch arming, no auto disarm (that needs stick arming), runaway takeoff prevention only before
   the first takeoff of a battery, crash_recovery left at its default OFF, failsafe DROP only on radio loss [BF]. With
   AIRMODE off and the PID active at minimum throttle, a tipped aircraft still drives motors above idle, up to the 70 %
   output limit.
3. The ESC (Bluejay 0.19, "A_X_5_96KHz_V0.19" [BG]): a stalled motor is restarted after 100 ms, every time; it gives up
   (beep, wait for arming) only after four starts in a row that never ran, so a rotor forced through its open-loop
   start keeps being driven [BJ]. The startup power limit (25/255 of full by default) caps the drive; the 0.21.0 notes
   say earlier builds ignored that setting, "where the motors can get stuck and power is high", and that its temperature
   protection never worked [BJ].

So only the pilot's disarm switch stops a jammed motor. Times from the crash (sim, `out/locked_rotor.csv`):

| Drive of the jammed motor | MOSFETs 150 C | Leads 150 C | PLA seat 55 / 60 C | Magnets 80 / 120 C | Winding 155 / 180 C |
|---|---|---|---|---|---|
| Start limit working, 10 % | not reached (90) | not reached (52) | 1.8 / 3.1 min (64.9 at 15 min) | not reached (57) | not reached (69) |
| Limit ignored: 70 % for the 2.3 s recovery, then 30 % | 0.4 s | 1.3 s | 2.8 / 3.5 s | 38 / 78 s | 44 / 66 s |
| Limit ignored, 70 % throughout | 0.4 s | 1.3 s | 2.8 / 3.3 s | 18 / 28 s | 6.3 / 8.9 s |

With no mated contact in the loop (the soldered socket pins add about 2 mOhm per motor), a jammed motor draws about
3.3 A with the limit working, and with the limit ignored at 70 % about 23 A at first (the ESC is rated 18 A peak [BG]),
falling to about 14 A after 10 s and 10 A after 2 min as its copper and MOSFETs heat (calc, from the cell current of
the run). Disarm timing, limit ignored (`out/locked_disarm.csv`): disarming the moment the
2.3 s recovery ends still gives a seat peak of 64.6 C, winding 108 C, leads 209 C and MOSFETs 279 C; disarming at
4.3 s gives a seat of 83 C, at 5 s 89 C, at 7.3 s 108 C. The seat keeps rising for some seconds after the disarm while
the winding's heat soaks into the base, and the recovery's own 2.3 s at 70 % already takes the MOSFETs past 150 C (at
0.4 s).

## 6. Sensitivity and Monte Carlo

One at a time (`out/tornado.csv`, `heat_tornado`), largest swings:
- PLA seat (39.7 C nominal): no-load loss 35.9 to 45.2; air through the bell 43.5 to 36.1; hover speed 43.3 to 37.4;
  lead share 42.9 to 37.7; hover power 37.3 to 42.5. The mount's own inputs move it little: the base contact 2.4 K (a
  better contact puts the seat surface nearer the base), the PLA conductivity 1.0 K, the pod and arm convection 0.6 K.
- Board in flight (83.2 C): R_ds(on) 72.7 to 106.0; board convection 98.0 to 68.6; hover power 73.5 to 94.8; hover
  speed 90.1 to 76.7; VTX draw 78.6 to 91.4; the socket pins over their range 82.4 to 84.9.
- VTX on the bench (83.0 C): VTX draw 71.5 to 103.4; board convection 90.1 to 74.5; VTX to board 76.9 to 91.8.
- Cell (49.1 C): hover power 43.7 to 54.7; cell resistance 47.0 to 56.0; canopy convection 52.2 to 46.8.

Monte Carlo rank correlations (`out/mc_rank_correlation.csv`) agree: seat with the no-load loss (+0.57) and the bell's
through-flow (-0.42); board with its convection (-0.57), R_ds(on) (+0.56) and hover power (+0.41); bench VTX with its
draw (+0.77); cell with hover power (+0.69) and cell resistance (+0.54).

## 7. Findings

1. Motor mount creep is not the problem in normal flight. The PLA seat reaches 40 C at a 25 C room and 50 C at 35 C
   (sim); the Monte Carlo puts the 95th percentile at 45 C and 2 draws in 2400 over 55 C (25 C room). Hottest room for
   55 C in hover: 40 C. The mount carries only 7.5 mW/K (3D), a tenth of the motor's heat; the seat is set by how well
   the motor cools itself, chiefly the air drawn through the bell. An insulating washer under each motor lowers the
   seat by only 1.4 K; pods in PETG or ASA are worth it only for flying above a 40 C room.
2. A jammed rotor can ruin the mount, the leads and the ESC, and nothing on the aircraft stops it. Even if Bluejay's
   start limit holds (10 % drive), the seat passes 55 C 1.8 min and 60 C 3.1 min after the crash armed on the floor.
   If it does not (0.19 notes), the ESC MOSFETs pass 150 C in 0.4 s, the motor leads 150 C in 1.3 s, the seat 60 C in
   3.3 s and the winding 155 C in 6.3 s at 70 %. Even an instant disarm after the companion's 2.3 s recovery leaves the
   seat at 64.6 C, past Tg, and the leads at 209 C. Changes, cheapest first: flash Bluejay 0.21 or later (start limit
   honoured, working temperature protection) and set its startup power and temperature protection; make "disarm at
   once after any crash" a flying rule; replace a motor's pod and inspect its ESC, leads and socket joints after any
   jammed-prop event; test `crash_recovery = DISARM` on the tether before relying on it.
3. As built, the VTX runs over its limit in flight in any room above 10 C, and the board MCU passes 85 C above a
   27 C room. With the motor leads soldered to the socket pins, the board makes 3.50 W in hover (four ESC stages 1.66,
   VTX 0.73, flight controller 0.55, 5 V regulator 0.28, socket pins 0.11, copper 0.11, pigtail 0.06), with about
   0.06 W/K to its surroundings: board 78, 83 and 94 C and VTX 90, 95 and 105 C at a 20, 25 and 35 C room; over the
   limit in 60 % (board) and 98.6 % (VTX) of the Monte Carlo draws at 25 C. Still needed: more air over the board in
   flight. Doubling the board's convection (about four times the air speed over it) holds the board to a 41 C room and
   the VTX to a 25 C room (VTX 80.2 C at 25 C); it needs the board out from under the cell or ducted. A VTX at the
   low end of its draw is not a setting (it already sits on its lowest power entry); if the bench test H1 finds it,
   it adds about 11 K of margin, and with the airflow change the VTX then holds 80 C to a 34 C room.
4. On the bench (props off, 25 C) the VTX passes 70 C after 2.0 min and 80 C after 5.1 min: it transmits at its lowest
   power entry (25 mW) whenever the board is powered, so `vtx_low_power_disarm` cannot help, and the motor wiring makes
   no difference there. Still needed: pit mode on the bench (PA off, if this VTX offers it) holds it near 61 C;
   otherwise keep bench sessions with the VTX on under about 3 min, or use a fan. In 80 % of the Monte Carlo draws the
   bench VTX settles over 80 C. On the floor after a flight, powered, it settles at 83 C too.
5. The cell and canopy limits are tighter than `sim/thermal` found, because the board under the cell is about 58 K over
   room rather than the 30 K assumed there. Cell 49 C at 25 C (46 C there), 59.5 C at 35 C, 0.5 K under its limit;
   saddle PLA 55.5 C at 35 C against 54 C, passed after 16.6 min of hover. Hottest room for the cell limit: 35.5 C;
   for the canopy and saddle PLA: 33.5 C. At 25 C, 0.7 % of the Monte Carlo draws take the cell over 60 C and 1.2 % the
   canopy or saddles over 54 C.
6. The companion's ESP32-S3R8 is rated 65 C ambient, not 85 C (85 C only with PSRAM ECC on). Its chip runs 50 C at 25 C
   (flight and bench), 59 C at 35 C: 6 K under the right limit, and the hottest room is 41 C. On the floor it runs
   warmer than in flight, 1.5 mm above the floor under the plate.
7. Motors: winding 43 C and magnets 34 C at 25 C; ten 24 A bursts add 11 K to the winding; class F and N-grade magnets
   keep wide margins in all normal cases. The vendor's full-throttle reading (70 C after 3 s) is matched only with all
   68 mOhm in the winding (68 C, against 56 C nominal), so the windings may run hotter than the nominal here.
8. ESC MOSFETs: 92 C in hover at 25 C; each 2 s burst at 24 A lifts them by about 30 K; ten bursts in a flight reach
   125 C, 25 K under 150 C. Bursts every 10 s for 5 min reach 159 C, and that schedule also takes the cell to 60.2 C
   and the canopy to 54.2 C at a 25 C room. The 24 A at the 70 % output limit is the vendor table interpolated [DC],
   and the limit itself is provisional until the current step in MOTOR_TEST.md; the burst heat goes with the square of
   that current.
9. Camera and cradle: the camera runs 23 K over room on the bench; its PLA cradle reaches 43 C at 25 C and 52 C at 35 C,
   3 K under 55 C.
10. The worst-case arithmetic stack (all 32 inputs hot at 35 C) puts the seat at 110 C and the board at 267 C: no such
    combination is physical, and the root sum square stack (seat 59 C, board 126 C) and the Monte Carlo are the useful
    bounds. Even the root sum square seat stays under 60 C at a 35 C room.

## 8. What a bench measurement would settle

| Test | Sensors | Settles | Pass line (sim basis) |
|---|---|---|---|
| H1 Board and VTX on the bench: props off, 25 mW, 15 min, then pit mode or VTX off 15 min | thermocouples on the VTX shield and on the board beside an ESC stage; room 0.5 m away | VTX draw, VTX-to-board and board convection (the three largest bench inputs) | VTX under 80 C at 25 mW: model 83 C (74 to 103 C, 5 to 95 %; 80 % of draws over) |
| H2 Tethered hover to the landing threshold | as H1, plus one on the motor base and one on the PLA beside it, cell current logged | board heat in flight, motor base rise | VTX under 80 C: model 95 C at 25 C, so expect a fail; board under 85 C: model 83 C, marginal; seat rise under 20 K: model 15 K (P95 20 K) |
| H3 Output-limit current step (MOTOR_TEST.md) | clamp meter on the cell lead | the 24 A burst current | the MOSFET burst rise scales with its square |
| H4 Four-wire resistance of each motor at its socket joint and at the leads' root; no-load current against eRPM (props off, blackbox) | milliohm meter, bench supply | lead share of the 68 mOhm and the socket joints; no-load loss against speed (the two largest motor inputs) | |
| H5 Motor cool-down after H2 | IR or thermocouple on bell and base for 5 min | the motor's internal conductances | |
| H6 Companion | `temp_c` telemetry on the bench and in H2 | companion draw and mount | chip under 60 C at 25 C: model 50 C |
| H7 ESC firmware | ESC configurator readout before flashing | whether the start limit is in force | Bluejay 0.21 or later |
| TH-1 (`thermal.md`) | can thermocouple, with the board temperature now logged too | cell model with the real board | |

Never test a jammed rotor on purpose: section 5 gives the MOSFETs 0.4 s.

## 9. Limits of the model

1. The board is one node plus the VTX, regulator and four ESC lumps; its part numbers and draws are estimated, and the
   air round the core is not simulated (no CFD of the body).
2. Motor internals (contacts, inside-bell flow, iron loss split) are estimates; the one temperature datum, the vendor's
   3 s full-throttle reading, is matched within 14 K.
3. Hover is held at constant thrust; manoeuvres appear only as the burst cases.
4. The reused cell network keeps its own estimates; three of its inputs are sampled here.
5. The jammed-rotor drive depends on ESC firmware behaviour that could not be read from the board itself.
6. Creep is judged by temperature against heat-deflection and glass-transition values; no creep model, no stress.
7. No sun, no conduction through the props, no humidity effect on PLA.

## 10. Files

`sim/heat/`: `run_all.m` (everything), `ht_params.m` (inputs, ranges, sources), `ht_build.m`, `ht_rhs.m`, `ht_src.m`,
`ht_seg.m`, `ht_hcv.m`, `ht_sim.m`, `ht_steady.m`, `ht_motor_cal.m`, `ht_psw.m`, `ht_scenarios.m`, `ht_keys.m`,
`ht_air.m`, `ht_conv.m`, `ht_cp.m`, `ht_cpratio.m`, `ht_energy.m`, `ht_cfd_flow.m`, `ht_pod_bc.m`, `ht_fin1d.m`,
`ht_mount_net.m`, `ht_mc.m`, `ht_limits_table.m`, `ht_prc.m`, `ht_spearman.m`, `ht_set.m`, `ht_fig_*.m`, `ht_export.m`,
`pod3d.py` (gmsh and CalculiX, two threads; `work/` holds the meshes and solver files, not in git, and is rebuilt when
missing).
Outputs in `sim/heat/out/`: `scenarios.csv`, `scenario_summary.csv`, `limits.csv`, `locked_rotor.csv`,
`locked_disarm.csv`, `heat_budget.csv`, `hottest_room.csv`, `checks.csv`, `mount_check.csv`, `pod3d_summary.json`,
`tornado.csv`, `worst_stack.csv`, `design_changes.csv`, `mc_summary.csv`, `mc_samples.csv`, `mc_rank_correlation.csv`,
`mc.mat` (the stored Monte Carlo), `inputs.csv`, `timeseries_<scenario>.csv` (every 10 s; every sample below 200 s).
Run: `/Applications/MATLAB_R2026a.app/bin/matlab -batch "run('sim/heat/run_all.m')"` from the repository root; set
`RERUN_3D = true` or `RERUN_MC = true` first to redo those parts.

## 11. Sources

All read 2026-11-21 or 2026-11-22.

| Key | What | Where |
|---|---|---|
| [M1] | GTS V3 1003 18000KV user manual (Rotorama): 68 mOhm, 1.3 A idle at 5 V, 14.6 A, 54 W, 3.45 g, 13.5 x 9.2 mm, 9N12P, 10 x 3 stator; GF2015 at 3.7 V: 50 % 3.0 A 50 g 11.1 W, 100 % 10.8 A 107 g 40.0 W; motor 70 C after 3 s at full throttle (63 to 82 C over eight props) | https://www.rotorama.com/assets/docs/92756d74646b7c4a469ca8a16b9daf55/47664-1/rcinpower-gts-v3-1003-18000kv-manual-en.pdf |
| [M2] | listing, 75 mOhm | https://www.hobbyrc.co.uk/rcinpower-gts-v3-1003-18000kv-motor |
| [M3] | listing, 46 mOhm (one block repeated for every KV) | https://wrekd.com/products/rcinpower-gts-v3-1003-brushless-fpv-drone-motor-teal-blue |
| [BG] | Matrix 1S 5IN1 II listing: STM32G473CEU6, 12 A / 18 A ESC, firmware A_X_5_96KHz_V0.19 (Bluejay, BB51), "12 MOS tubes", 5 V 3 A BEC, VTX 25 to 400 mW, 25.5 x 25.5 mm, 4.1 g; BetaFPV Air VTX 150 mA at 25 mW (search summary; BetaFPV pages refused the requests) | https://uk.banggood.com/en/BETAFPV-Matrix-1S-5IN1-II-Brushless-Flight-Controller-12A-ESC-Built-in-ELRS-RX-5_8G-400mW-VTX-for-Air65-Air75-Meteor65-Pro-Meteor75-Pro-RC-FPV-Racing-Drones-p-2048257.html |
| [BD] | `docs/BUILD.md` section 4, step 1: solder-free board bought, each motor lead soldered to the back of its JST-1.25 socket pin, the contact (rated about 1 A) bypassed, 50 mm leads | |
| [OL] | review of the sibling Air 5in1: "25 mW" measured 22 to 59 mW; VTX operating -10 to 80 C | https://oscarliang.com/betafpv-air-5in1-f4-1s-5a-fc/ |
| [BJ] | Bluejay 0.19.2 source (stall restart after 100 ms, four failed starts, startup power 25/255, temperature protection default 140 C) and 0.21.0 release notes | https://github.com/bird-sanctuary/bluejay/blob/v0.19.2/Bluejay.asm ; https://github.com/bird-sanctuary/bluejay/releases/tag/v0.21.0 |
| [BF] | `docs/deploy/betaflight_matrix1s.txt`; Betaflight core.c and pid.c (runaway takeoff prevention, crash_recovery, auto disarm) | https://github.com/betaflight/betaflight |
| [DC] | `docs/deploy/DEPLOY_CORE.md` | |
| [AS] | `docs/deploy/AERO_STUDY_2026-11-18.md` | |
| [CF] | `docs/record/notes/cfd.md`, `sim/duct_cfd/fig_record/data/lip/` | |
| [EL] | `docs/record/notes/electrical.md` | |
| [TH] | `docs/record/notes/thermal.md`, `sim/thermal/` | |
| [CAD] | `cad/frame_b/params.json`, `frame.py`, `out/checks.json`, `out/frame_only.step` | |
| [E3] | ESP32-S3 series and module data sheets: R8 parts -40 to 65 C ambient, 85 C with PSRAM ECC; Wi-Fi TX 340 mA at 21 dBm | https://documentation.espressif.com/esp32-s3_datasheet_en.pdf ; https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf |
| [XW] | Seeed XIAO ESP32-S3 wiki: ESP32-S3R8, Wi-Fi active about 100 mA, board -20 to 65 C | https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/ |
| [SG] | SGM6029 data sheet: 93 to 96 % at 3.3 V out, 0.1 to 0.35 A | https://www.sg-micro.com/rect/assets/3323f5dc-718f-4b81-b820-398ddb702989/SGM6029.pdf |
| [RC] | RunCam Nano 3 review: 110 mA at 5 V | https://oscarliang.com/runcam-nano-3 |
| [ST] | STM32G473 run current (secondary summary, data sheet not retrieved); suffix 6 = -40 to 85 C | https://www.st.com/en/microcontrollers-microprocessors/stm32g473ce.html |
| [E8] | ESP8285 data sheet (modem sleep 15 mA, RX 72 to 73 mA); SX1280 RX 8.2 mA | https://documentation.espressif.com/0a-esp8285_datasheet_en.pdf ; https://www.lcsc.com/product-detail/C125969.html |
| [SM] | NdFeB grades: N 80, M 100, H 120, SH 150 C | https://www.stanfordmagnets.com/complete-guide-to-high-temperature-neodymium-magnets.html |
| [MW] | magnet wire classes: polyurethane 155 or 180 C, polyester-imide 180 C, amide-imide 200 C | https://mwswire.com/insulation/ |
| [PL1] | PLA data sheet: 0.13 W/(m K), HDT 49 C | https://bpb-us-e1.wpmucdn.com/sites.harvard.edu/dist/3/176/files/2023/01/PLAMDS.pdf |
| [PL2] | printed PLA 0.182 W/(m K) at 22 C, 0.202 at 50 C; cp step through Tg (Pyda 2004, via summary) | https://pmc.ncbi.nlm.nih.gov/articles/PMC12428860/ |
| [PL3] | emissivity of printed polymers, about 0.92 | https://www.osti.gov/biblio/1341825 |
| [BP] | Bambu PLA Basic TDS: HDT 54 C (1.8 MPa), 57 C (0.45 MPa), Vicat 57 C, Tg 60 C | https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PLA_Basic_Technical_Data_Sheet.pdf |
| [CR] | Dogan 2022, creep of printed PLA at 25, 40, 60 C | https://ojs30.sv-jme.eu/index.php/sv-jme/article/view/191 |
| [HT] | Incropera and DeWitt (flat plate, Churchill and Bernstein, Churchill and Chu, rotating cylinder after Kays and Bjorklund); Becker and Kaye 1962 (rotor-stator gap); Ozerdem 2000 (rotating cylinder, cross-check) | https://gcris.iyte.edu.tr/handle/11147/4538 |
| [CT] | contact conductance of dry bolted joints about 1000 W/(m2 K) | https://dspe.nl/knowledge/thermomechanics/chapter-1-basics/1-2-heat-transfer/thermal-contact-conduction/ |
