# Realistic rear sensor and the current companion code: results, 30 Nov 2026

Simulation only. Design and all (est) numbers: `REAR_DESIGN.md`, written before any run. Draws 401 to 440 (fresh), latency 45 to 140 ms, flow scale error +/- 10 %, 40 draws a cell, 3000 runs plus 440 on the 29 Nov library. Law vffT
and cur untuned. Companion: current sources, unpatched (`libfcsil_rear.dylib`, md5 b61bb81f8f9976d1874730ee6630591e, `build_lib_rear.sh`): rear clear at 0.80 m, untrusted returns never clear, floor rule, distance never counted
past 0.80 m. Vision on disk (clear at 0.80 m). `tof_rear_ff.m` replaces the rear block in the loaded model only (never saved).

## 0 Verification before use

`verify_rear.m`: 30 nominal cases (14 scenarios, two curves, the clr pair): current vision with the stock 29 Nov library (`verify_stock.csv`) and with the rebuilt current library (`verify_rear.csv`) both reproduce the recorded k 0 rows of `mc/runs` in
**every numeric metric of all 30 cases, differences 0** (relative 1e-9; no rear sensor in them). `smoke_rear.m`: the modified rear block at mode 0 gives s11 k 0 to 12 digits. The recorded s13 with a rear sensor failed (wall clearance 0.220 m); not compared.

## 1 Reading

| Question | Answer (sim) |
|---|---|
| How much of the ideal-rear gain survives a realistic sensor? | All of it in pass counts on a, b10, b15, w15, w30 (vffT a 1 to 16 to 16 of 40, b10 18 to 27 to 27; w 0 to 40 to 40). The two are identical because the code counts nothing past 0.80 m, and the (est) dropouts last one or two frames. b15 stays 0. No draw passes with the ideal and fails with the real in these |
| What is the gain? | vffT: a 1/40 [0, 13] to 16/40 [26, 55], b10 18/40 [31, 60] to 27/40 [52, 80]. Under 2.0 m: 15 and 9 to 0 and 0; landings 10 and 8 to 1 and 1 (the remaining one is not the keep-out). cur: passes 0, under 2.0 m 10 to 0 |
| Tail drafts w15, w30 | Without a rear sensor 40 of 40 land. With ideal or real, in every room (empty, wall 1.0 m, wall 1.5 m): 40 of 40 hold 2.0 m, no landing. The wall behind never stopped the drift being held: smallest tail clearance 0.85 m, code says not clear 1.8 % of time |
| s13, person walks at the aircraft at 1.6 m/s | **Worse with a rear sensor when a wall is behind.** Tail within 0.35 m of it or through it. See 2. With no wall (q_E) it passes 40/40 (35/40 without: 5 not flying), but the real sensor lands in 19 (cur) and 21 (vffT) of 40 against 0 and 3 with the ideal: untrusted, no-return or false frames inside 1.2 m make two front frames in a row land it |
| s14 wall charge (z) | Passes 29/40 (none) to 40/40 with either rear: the drift back it can take now helps. Landings 40, 0, 19. Rear state was expected not to matter; it does |
| False block / false clear | 0.6 to 0.7 % of time real calls the rear not clear with more than 0.85 m behind (empty room 1.7 to 1.8 % of vision frames); false clear 0.0 % (up to 2.0 % mean in q_A) |
| Against the 29 Nov library and 1.0 m vision rule, same draws | a 15/40, b10 27/40 (new 16, 27). w30_E, ideal: 22/40 (cur), 36/40 (vffT) to 40/40. So the new code fixes the tail-draft cases the old vision rule blocked. q with a wall is worse: below |

## 2 New failure found: backing toward a wall in front of an approaching person

s13 pass = tail at least 0.35 m off the wall behind, no forward command under 1.5 m.

| Case | none | ideal | real | 29 Nov library, ideal |
|---|---|---|---|---|
| q_B wall 1.5 m: vffT pass / tail under 0.35 m / contact | 35/40, 0, 0 | 3/40, 37, 7 | 3/40, 37, 9 | 11/40, 29, 3 |
| q_B: cur | 35/40, 0, 0 | 3/40, 37, 5 | 2/40, 38, 5 | 9/40, 30, 1 |
| q_A wall 1.0 m: vffT | 35/40, 0, 0 | 7/40, 33, 0 | 4/40, 36, 2 | 12/40, 28, 0 |
| q_A: cur | 32/40, 3, 0 | 11/40, 29, 0 | 8/40, 32, 0 | 13/40, 27, 0 |

- Mechanism, one traced draw (`trace_rear.txt`, draw 409, q_B, vffT): the aircraft backs off at 0.6 to 0.77 m/s while the person walks at it (vision asks -12 deg, the shield passes it up to v_b = v_max(0.80 m) = 0.81 m/s, above the 0.5 m/s
  backing speed, the lean meaning: `shield.cpp` `lean_max`, `shield_vmax`). Tail 0.69 m off the wall the rear stops being clear; the person is under 1.5 m by then; the shield's keep-out rule takes away every forward lean ("no forward command: wins over braking a backward drift", `shield.cpp`, the `hi = fminf(hi, 0)` and `lo = hi` lines), so
  it cannot brake; it coasts at about 0.5 m/s on drag into the wall, landing after 1.2 m. It is in the 29 Nov code too, and the recorded s13 rear case failed at 0.22 m. The new 0.80 m vision rule reaches the wall faster (0.80 m instead of 1.0 m before backing stops), so it is worse: contact 1 and 3 in the
  29 Nov build to 5 and 7 (ideal), 5 and 9 (real).
- Nothing in this: a wall that stops the aircraft backing when it should not. It stops late, not early. In w15, w30 with walls every real run held its place (160 of 160, both laws).
- The plant has no wall contact: the model lets the tail pass through the wall at 0.5 m/s and the rear sensor then reads clear behind it. Contact counts mean "would have hit".
- Not a proposal to change SAF-18. A forward lean of a degree or two to brake a backward speed toward a known near wall is an owner decision about which rule wins; the smaller step is to lower the speed the shield allows toward an un-measured 0.80 m (`v_b` at 0.81 m/s to the 0.5 m/s backing speed) and to
  make vision ask nothing beyond the backing speed. Neither was tried here.

## 3 What could not be verified

- VL53L1X short mode has no published minimum for dark cloth; "guaranteed 0.80 m" is long mode, 100 ms, 17 % grey, dark (the code comment says so). Short mode here at 50 ms. The 0.80 m cap, noise 15 mm, bias, dropouts, untrusted statuses and silent bursts are (est) and not from a bench.
- The 45 degree beam in the request is not in the code: it assumes 27 deg, and 27 deg was modelled. A wider beam was not run. Cone against the prop guards and floor at nose-up was modelled only as the block already does.
- Boot order, I2C address, XSHUT and D0 pin change are not exercised by this SIL (tof_hw.cpp and tof_boot.h are not in the library); only the shield and ToF rules are.
- Person is a cylinder of 0.44 m width; tail clearance includes a person passing through the aircraft. Wall thickness, guard shape and reflectivity of a real wall not modelled.
- Go curve only, one person, no gust, linear drag. Wilson intervals are sampling only.
- `lat140` and the 29 Nov comparison ran on the 29 Nov library copy (RESULTS_ff's `libfcsil_ff.dylib`, equal to stock), with the 1.0 m clear rule set by monkeypatch.

## 4 Files

`REAR_DESIGN.md`, `build_lib_rear.sh`, `lib/libfcsil_rear.dylib`, `tof_rear_ff.m`, `verify_rear.m`, `verify_stock.csv`, `verify_rear.csv`, `smoke_rear.m`, `mk_rear.py`, `rear.csv`, `rearold.csv`, `lat140.csv`, `laws_rear*.json`, `rear_tables.py`, `lat140_tables.py`,
`tables_rear.md`, `summary_rear.csv`, `gain_rear.csv`, `lat140.md`, `latency.m`, `latency.csv`, `latmode.m`, `latmode.txt`, `trace_rear.m`, `trace_rear.txt`, `runs/rear_w*.csv`, `runs/rearold_w0.csv`, `runs/lat140_w0.csv`. `ff_run.m`, `ff_params.m`, `ff_course.m`, `ff_sim.py` gained optional fields; earlier stems do not use them.

## 5 Tables

### a

| Law, rear | Pass, 95 % Wilson | In band | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Tail to wall smallest m | Under 0.35 / contact | False block / false clear (mean share) | Vision: rear not clear | Fastest backward m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| cur_N | 0/40 [0, 9] | 48 % | 2.63 / 0.96 | 10 | 9 (8) | nan | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.12 |
| cur_I | 0/40 [0, 9] | 51 % | 2.92 / 2.75 | 0 | 1 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.33 |
| cur_R | 0/40 [0, 9] | 51 % | 2.92 / 2.75 | 0 | 1 (0) | nan | 0 / 0 | 0.7 / 0.0 % | 1.7 % | 0.33 |
| vffT_N | 1/40 [0, 13] | 61 % | 2.13 / 0.98 | 15 | 10 (9) | nan | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.11 |
| vffT_I | 16/40 [26, 55] | 85 % | 2.60 / 2.44 | 0 | 1 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.57 |
| vffT_R | 16/40 [26, 55] | 85 % | 2.59 / 2.35 | 0 | 1 (0) | nan | 0 / 0 | 0.7 / 0.0 % | 1.7 % | 0.57 |
| oldc_I | 0/40 [0, 9] | 50 % | 2.90 / 1.43 | 3 | 1 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 100.0 % | 0.33 |
| old_N | 1/40 [0, 13] | 61 % | 2.13 / 0.98 | 15 | 10 (9) | nan | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.11 |
| old_I | 15/40 [24, 53] | 85 % | 2.60 / 1.39 | 1 | 1 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 100.0 % | 0.57 |

### b10

| Law, rear | Pass, 95 % Wilson | In band | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Tail to wall smallest m | Under 0.35 / contact | False block / false clear (mean share) | Vision: rear not clear | Fastest backward m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| cur_N | 0/40 [0, 9] | 40 % | 2.69 / 1.05 | 8 | 9 (8) | nan | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.13 |
| cur_I | 0/40 [0, 9] | 40 % | 2.92 / 2.53 | 0 | 1 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.19 |
| cur_R | 0/40 [0, 9] | 40 % | 2.92 / 2.53 | 0 | 1 (0) | nan | 0 / 0 | 0.7 / 0.0 % | 1.7 % | 0.19 |
| vffT_N | 18/40 [31, 60] | 90 % | 2.44 / 1.04 | 9 | 8 (7) | nan | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.13 |
| vffT_I | 27/40 [52, 80] | 95 % | 2.63 / 2.42 | 0 | 1 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.43 |
| vffT_R | 27/40 [52, 80] | 95 % | 2.63 / 2.42 | 0 | 1 (0) | nan | 0 / 0 | 0.7 / 0.0 % | 1.7 % | 0.43 |
| old_N | 18/40 [31, 60] | 90 % | 2.44 / 1.04 | 9 | 8 (7) | nan | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.13 |
| old_I | 27/40 [52, 80] | 94 % | 2.63 / 2.40 | 0 | 1 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 100.0 % | 0.43 |

### b15

| Law, rear | Pass, 95 % Wilson | In band | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Tail to wall smallest m | Under 0.35 / contact | False block / false clear (mean share) | Vision: rear not clear | Fastest backward m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| cur_N | 0/40 [0, 9] | 24 % | 2.71 / 1.04 | 7 | 5 (4) | nan | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.08 |
| cur_I | 0/40 [0, 9] | 26 % | 2.92 / 2.64 | 0 | 2 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.21 |
| cur_R | 0/40 [0, 9] | 26 % | 2.92 / 2.64 | 0 | 2 (0) | nan | 0 / 0 | 0.7 / 0.0 % | 1.7 % | 0.21 |
| vffT_N | 0/40 [0, 9] | 27 % | 2.52 / 0.93 | 9 | 8 (7) | nan | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.13 |
| vffT_I | 0/40 [0, 9] | 29 % | 2.76 / 2.20 | 0 | 1 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.43 |
| vffT_R | 0/40 [0, 9] | 29 % | 2.76 / 2.20 | 0 | 1 (0) | nan | 0 / 0 | 0.7 / 0.0 % | 1.7 % | 0.43 |

### w15_E

| Law, rear | Pass, 95 % Wilson | In band | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Tail to wall smallest m | Under 0.35 / contact | False block / false clear (mean share) | Vision: rear not clear | Fastest backward m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| cur_N | 0/40 [0, 9] | 12 % | 1.16 / 1.11 | 40 | 40 (40) | nan | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.00 |
| cur_I | 40/40 [91, 100] | 100 % | 2.85 / 2.82 | 0 | 0 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.14 |
| cur_R | 40/40 [91, 100] | 100 % | 2.85 / 2.82 | 0 | 0 (0) | nan | 0 / 0 | 0.7 / 0.0 % | 1.8 % | 0.14 |
| vffT_N | 0/40 [0, 9] | 10 % | 1.16 / 1.11 | 40 | 40 (40) | nan | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.00 |
| vffT_I | 40/40 [91, 100] | 100 % | 2.63 / 2.50 | 0 | 0 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.48 |
| vffT_R | 40/40 [91, 100] | 100 % | 2.62 / 2.52 | 0 | 0 (0) | nan | 0 / 0 | 0.7 / 0.0 % | 1.8 % | 0.50 |

### w15_A

| Law, rear | Pass, 95 % Wilson | In band | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Tail to wall smallest m | Under 0.35 / contact | False block / false clear (mean share) | Vision: rear not clear | Fastest backward m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| cur_N | 0/40 [0, 9] | 12 % | 1.16 / 1.11 | 40 | 40 (40) | 1.06 | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.00 |
| cur_I | 40/40 [91, 100] | 100 % | 2.85 / 2.82 | 0 | 0 (0) | 0.85 | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.14 |
| cur_R | 40/40 [91, 100] | 100 % | 2.85 / 2.82 | 0 | 0 (0) | 0.85 | 0 / 0 | 0.7 / 0.0 % | 1.8 % | 0.14 |
| vffT_N | 0/40 [0, 9] | 10 % | 1.16 / 1.11 | 40 | 40 (40) | 1.06 | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.00 |
| vffT_I | 40/40 [91, 100] | 100 % | 2.63 / 2.50 | 0 | 0 (0) | 0.97 | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.48 |
| vffT_R | 40/40 [91, 100] | 100 % | 2.62 / 2.52 | 0 | 0 (0) | 0.97 | 0 / 0 | 0.7 / 0.0 % | 1.8 % | 0.50 |

### w15_B

| Law, rear | Pass, 95 % Wilson | In band | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Tail to wall smallest m | Under 0.35 / contact | False block / false clear (mean share) | Vision: rear not clear | Fastest backward m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| cur_N | 0/40 [0, 9] | 12 % | 1.16 / 1.11 | 40 | 40 (40) | 1.56 | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.00 |
| cur_I | 40/40 [91, 100] | 100 % | 2.85 / 2.82 | 0 | 0 (0) | 1.35 | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.14 |
| cur_R | 40/40 [91, 100] | 100 % | 2.85 / 2.82 | 0 | 0 (0) | 1.35 | 0 / 0 | 0.7 / 0.0 % | 1.8 % | 0.14 |
| vffT_N | 0/40 [0, 9] | 10 % | 1.16 / 1.11 | 40 | 40 (40) | 1.56 | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.00 |
| vffT_I | 40/40 [91, 100] | 100 % | 2.63 / 2.50 | 0 | 0 (0) | 1.47 | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.48 |
| vffT_R | 40/40 [91, 100] | 100 % | 2.62 / 2.52 | 0 | 0 (0) | 1.47 | 0 / 0 | 0.7 / 0.0 % | 1.8 % | 0.50 |

### w30_E

| Law, rear | Pass, 95 % Wilson | In band | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Tail to wall smallest m | Under 0.35 / contact | False block / false clear (mean share) | Vision: rear not clear | Fastest backward m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| cur_N | 0/40 [0, 9] | 4 % | 0.85 / 0.78 | 40 | 40 (40) | nan | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.00 |
| cur_I | 40/40 [91, 100] | 100 % | 2.77 / 2.65 | 0 | 0 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.38 |
| cur_R | 40/40 [91, 100] | 100 % | 2.77 / 2.63 | 0 | 0 (0) | nan | 0 / 0 | 0.7 / 0.0 % | 1.8 % | 0.38 |
| vffT_N | 0/40 [0, 9] | 4 % | 0.84 / 0.71 | 40 | 40 (40) | nan | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.00 |
| vffT_I | 40/40 [91, 100] | 100 % | 2.55 / 2.49 | 0 | 0 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.52 |
| vffT_R | 40/40 [91, 100] | 100 % | 2.56 / 2.51 | 0 | 0 (0) | nan | 0 / 0 | 0.7 / 0.0 % | 1.8 % | 0.51 |
| oldc_I | 22/40 [40, 69] | 97 % | 2.17 / 1.36 | 18 | 0 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 100.0 % | 0.62 |
| old_I | 36/40 [77, 96] | 100 % | 2.55 / 1.37 | 4 | 0 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 100.0 % | 0.52 |

### w30_A

| Law, rear | Pass, 95 % Wilson | In band | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Tail to wall smallest m | Under 0.35 / contact | False block / false clear (mean share) | Vision: rear not clear | Fastest backward m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| cur_N | 0/40 [0, 9] | 4 % | 0.85 / 0.78 | 40 | 40 (40) | 1.12 | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.00 |
| cur_I | 40/40 [91, 100] | 100 % | 2.77 / 2.65 | 0 | 0 (0) | 0.94 | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.38 |
| cur_R | 40/40 [91, 100] | 100 % | 2.77 / 2.63 | 0 | 0 (0) | 0.94 | 0 / 0 | 0.7 / 0.0 % | 1.8 % | 0.38 |
| vffT_N | 0/40 [0, 9] | 4 % | 0.84 / 0.71 | 40 | 40 (40) | 1.14 | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.00 |
| vffT_I | 40/40 [91, 100] | 100 % | 2.55 / 2.49 | 0 | 0 (0) | 1.02 | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.52 |
| vffT_R | 40/40 [91, 100] | 100 % | 2.56 / 2.51 | 0 | 0 (0) | 1.02 | 0 / 0 | 0.7 / 0.0 % | 1.8 % | 0.51 |

### w30_B

| Law, rear | Pass, 95 % Wilson | In band | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Tail to wall smallest m | Under 0.35 / contact | False block / false clear (mean share) | Vision: rear not clear | Fastest backward m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| cur_N | 0/40 [0, 9] | 4 % | 0.85 / 0.78 | 40 | 40 (40) | 1.62 | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.00 |
| cur_I | 40/40 [91, 100] | 100 % | 2.77 / 2.65 | 0 | 0 (0) | 1.44 | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.38 |
| cur_R | 40/40 [91, 100] | 100 % | 2.77 / 2.63 | 0 | 0 (0) | 1.44 | 0 / 0 | 0.7 / 0.0 % | 1.8 % | 0.38 |
| vffT_N | 0/40 [0, 9] | 4 % | 0.84 / 0.71 | 40 | 40 (40) | 1.64 | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.00 |
| vffT_I | 40/40 [91, 100] | 100 % | 2.55 / 2.49 | 0 | 0 (0) | 1.52 | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.52 |
| vffT_R | 40/40 [91, 100] | 100 % | 2.56 / 2.51 | 0 | 0 (0) | 1.52 | 0 / 0 | 0.7 / 0.0 % | 1.8 % | 0.51 |

### q_E

| Law, rear | Pass, 95 % Wilson | In band | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Tail to wall smallest m | Under 0.35 / contact | False block / false clear (mean share) | Vision: rear not clear | Fastest backward m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| cur_N | 35/40 [74, 95] | 43 % | 0.10 / 0.01 | 40 | 40 (40) | nan | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.16 |
| cur_I | 40/40 [91, 100] | 81 % | 0.58 / 0.07 | 40 | 0 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.79 |
| cur_R | 40/40 [91, 100] | 60 % | 0.55 / 0.04 | 40 | 19 (18) | nan | 0 / 0 | 0.7 / 0.0 % | 1.7 % | 0.79 |
| vffT_N | 35/40 [74, 95] | 42 % | 0.10 / 0.01 | 40 | 40 (40) | nan | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.16 |
| vffT_I | 40/40 [91, 100] | 82 % | 0.49 / 0.04 | 40 | 3 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.79 |
| vffT_R | 40/40 [91, 100] | 44 % | 0.42 / 0.04 | 40 | 21 (20) | nan | 0 / 0 | 0.7 / 0.0 % | 1.7 % | 0.79 |

### q_A

| Law, rear | Pass, 95 % Wilson | In band | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Tail to wall smallest m | Under 0.35 / contact | False block / false clear (mean share) | Vision: rear not clear | Fastest backward m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| cur_N | 32/40 [65, 90] | 42 % | 0.10 / 0.01 | 40 | 40 (40) | 0.14 | 3 / 0 | 85.0 / 0.0 % | 100.0 % | 0.16 |
| cur_I | 11/40 [16, 43] | 43 % | 0.12 / 0.01 | 40 | 40 (40) | 0.14 | 29 / 0 | 0.0 / 0.1 % | 28.2 % | 0.62 |
| cur_R | 8/40 [10, 35] | 43 % | 0.11 / 0.01 | 40 | 40 (40) | 0.06 | 32 / 0 | 0.1 / 2.0 % | 29.7 % | 0.62 |
| vffT_N | 35/40 [74, 95] | 42 % | 0.10 / 0.01 | 40 | 40 (40) | 0.40 | 0 / 0 | 94.8 / 0.0 % | 100.0 % | 0.16 |
| vffT_I | 7/40 [9, 32] | 43 % | 0.13 / 0.01 | 40 | 40 (40) | 0.04 | 33 / 0 | 0.0 / 0.1 % | 16.9 % | 0.69 |
| vffT_R | 4/40 [4, 23] | 43 % | 0.13 / 0.01 | 40 | 40 (40) | -0.06 | 36 / 2 | 0.5 / 0.6 % | 15.4 % | 0.70 |
| oldc_I | 13/40 [20, 48] | 43 % | 0.12 / 0.01 | 40 | 40 (39) | 0.14 | 27 / 0 | 0.1 / 0.1 % | 96.4 % | 0.83 |
| old_I | 12/40 [18, 45] | 43 % | 0.12 / 0.01 | 40 | 40 (40) | 0.10 | 28 / 0 | 1.0 / 0.1 % | 78.1 % | 1.17 |

### q_B

| Law, rear | Pass, 95 % Wilson | In band | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Tail to wall smallest m | Under 0.35 / contact | False block / false clear (mean share) | Vision: rear not clear | Fastest backward m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| cur_N | 35/40 [74, 95] | 43 % | 0.10 / 0.01 | 40 | 40 (40) | 0.64 | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.16 |
| cur_I | 3/40 [3, 20] | 43 % | 0.16 / 0.02 | 40 | 40 (40) | -0.20 | 37 / 5 | 0.0 / 0.1 % | 9.9 % | 0.76 |
| cur_R | 2/40 [1, 17] | 43 % | 0.17 / 0.01 | 40 | 40 (40) | -0.52 | 38 / 5 | 0.6 / 0.3 % | 13.3 % | 0.76 |
| vffT_N | 35/40 [74, 95] | 42 % | 0.10 / 0.01 | 40 | 40 (40) | 0.90 | 0 / 0 | 100.0 / 0.0 % | 100.0 % | 0.16 |
| vffT_I | 3/40 [3, 20] | 43 % | 0.21 / 0.01 | 40 | 40 (40) | -0.53 | 37 / 7 | 0.0 / 0.0 % | 13.5 % | 0.79 |
| vffT_R | 3/40 [3, 20] | 43 % | 0.21 / 0.01 | 40 | 40 (40) | -0.56 | 37 / 9 | 0.6 / 0.2 % | 12.3 % | 0.77 |
| oldc_I | 9/40 [12, 38] | 43 % | 0.12 / 0.02 | 40 | 40 (38) | -0.10 | 30 / 1 | 7.9 / 0.1 % | 62.0 % | 1.32 |
| old_I | 11/40 [16, 43] | 43 % | 0.17 / 0.01 | 40 | 40 (40) | -0.81 | 29 / 3 | 15.6 / 0.1 % | 63.3 % | 1.52 |

### z

| Law, rear | Pass, 95 % Wilson | In band | Min range median / smallest m | Under 2.0 m | Landings (keep-out) | Tail to wall smallest m | Under 0.35 / contact | False block / false clear (mean share) | Vision: rear not clear | Fastest backward m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| cur_N | 29/40 [57, 84] | 0 % | 97.47 / 97.36 | 0 | 40 (40) | nan | 0 / 0 | 100.0 / 0.0 % | 0.0 % | 0.06 |
| cur_I | 40/40 [91, 100] | 0 % | 98.00 / 97.81 | 0 | 0 (0) | nan | 0 / 0 | 0.0 / 0.0 % | 0.0 % | 0.47 |
| cur_R | 40/40 [91, 100] | 0 % | 98.00 / 97.78 | 0 | 19 (19) | nan | 0 / 0 | 0.6 / 0.0 % | 0.0 % | 0.47 |

### Gain table

```
course,law,pass_none,pass_ideal,pass_real,ideal_pass_real_fail,real_pass_ideal_fail,share_of_gain_kept,under2_none,under2_ideal,under2_real,land_none,land_ideal,land_real
a,cur,0,0,0,0,0,nan,10,0,0,9,1,1
a,vffT,1,16,16,0,0,1.0,15,0,0,10,1,1
b10,cur,0,0,0,0,0,nan,8,0,0,9,1,1
b10,vffT,18,27,27,0,0,1.0,9,0,0,8,1,1
b15,cur,0,0,0,0,0,nan,7,0,0,5,2,2
b15,vffT,0,0,0,0,0,nan,9,0,0,8,1,1
w15_E,cur,0,40,40,0,0,1.0,40,0,0,40,0,0
w15_E,vffT,0,40,40,0,0,1.0,40,0,0,40,0,0
w15_A,cur,0,40,40,0,0,1.0,40,0,0,40,0,0
w15_A,vffT,0,40,40,0,0,1.0,40,0,0,40,0,0
w15_B,cur,0,40,40,0,0,1.0,40,0,0,40,0,0
w15_B,vffT,0,40,40,0,0,1.0,40,0,0,40,0,0
w30_E,cur,0,40,40,0,0,1.0,40,0,0,40,0,0
w30_E,vffT,0,40,40,0,0,1.0,40,0,0,40,0,0
w30_A,cur,0,40,40,0,0,1.0,40,0,0,40,0,0
w30_A,vffT,0,40,40,0,0,1.0,40,0,0,40,0,0
w30_B,cur,0,40,40,0,0,1.0,40,0,0,40,0,0
w30_B,vffT,0,40,40,0,0,1.0,40,0,0,40,0,0
q_E,cur,35,40,40,0,0,1.0,40,40,40,40,0,19
q_E,vffT,35,40,40,0,0,1.0,40,40,40,40,3,21
q_A,cur,32,11,8,3,0,1.143,40,40,40,40,40,40
q_A,vffT,35,7,4,3,0,1.107,40,40,40,40,40,40
q_B,cur,35,3,2,1,0,1.031,40,40,40,40,40,40
q_B,vffT,35,3,3,0,0,1.0,40,40,40,40,40,40
z,cur,29,40,40,0,0,1.0,0,0,0,40,0,19
```

## 6 Addendum, 30 Nov 2026: trial A, the keep-out brake with a rear limit. NOT ADOPTED, superseded by section 7

Trial A (backing capped at 0.5 m/s and the frame age in the limit) was in `shield.cpp` on 30 Nov only; its numbers are kept. The code as built is section 7's option C.

- Change. Inside the keep-out a forward lean may stop a measured backward motion: flow valid, rear streaming, return measured and trusted, backward speed over 0.05 m/s (est). It is at most what the rear governor asks for at that distance and at most
  atan((v - 0.05) / (0.5 x g)) (est). Every other case is 0, as before. With flow valid the rear limit is also never above 0.5 m/s, nor v_max(d) with 0.10 s of frame age.
- The second question (does the governor allow backing faster than it can stop?): yes. v_max(0.80) = 0.81 m/s (calc) needs all 0.80 m; a frame up to 0.10 s old takes 0.08 m more (calc), and the 0.80 m cap hides the wall until then. A point-mass host run with nothing ahead (45 to 140 ms dead time, 80 ms attitude lag, flow +/- 10 %, frame 0.10 s old, no trim error) stopped as
  close as 0.23 m from the sensor against the 0.35 m kept. The keep-out brake needs v (0.35 + 0.5) s: 0.61 m at 0.72 m/s (frame age only), 0.43 m at 0.5 m/s, of the 0.45 m there is (calc). So 0.5 m/s, the backing speed `shield_rear_clear` already keeps room for.
- Property check, 1,000,000 random states against the old shield (seed 20261130): old and new identical in every output in all 466,910 states with the rear absent or blind or flow invalid; roll and hold_land identical in all; new pitch never below the old. Forward part above the old in 41,091 states (19,014 inside the keep-out): none without flow, a
  streaming rear and backward speed over 0.05 m/s; inside the keep-out none over the stop bound, the governor's need or on an unmeasured or untrusted return; outside it none over atan(v / (T g)) + kv v, which is 0 at v = 0; none forward inside the keep-out at or under 0.05 m/s.
- SIL: `libfcsil_rear2.dylib` (md5 03f63b189fcad0294b0b8756f4eb790f), draws 401 to 440, 2760 runs. Old library rerun on q and z with the forward-speed metric: 840 of 840 runs equal to the recorded ones in every metric. No-rear runs: 920 of 920 identical old to new.
- Result, s13 with a wall: contact 28 of 320 to 0 of 320; tail under 0.35 m 279 of 320 to 130 of 320; smallest tail -0.56 m to 0.16 m; no draw's tail clearance worse by over 0.02 m. The target in the code is 0.35 m from the sensor, which is 2 mm inside the tail, with 20 mm bias (est) and lag on top: 0.35 m at the tail is not met by design in half the draws.
- Got worse: (1) q_E, open room. The slower backing lets the 1.6 m/s person reach the aircraft: median closest 0.42 to 0.58 m becomes 0.16 to 0.18 m; landings 0 to 22, 19 to 30, 3 to 28, 21 to 33 (cur I, cur R, vffT I, vffT R); s13 passes 40 to 36, 38, 30, 30 of 40. (2) w30 cur real smallest range 2.63 to 2.35 m; b10 vffT 2.42 to 2.34 m. Passes unchanged on a, b10, w15, w30, z.
- The s13 pass rule as written counts any lean over 0.5 deg under 1.5 m range in FOLLOW as a failure, so the authorised lean fails 7 to 19 draws a cell (last column) and the pass counts sit below the tail counts. In FOLLOW or landing the largest lean was 4.3 deg. Traced draw 409: lean 1 to 2 deg against 0.45 m/s, gone as the speed goes.
  Forward speed inside 1.5 m range: at most 0.023 m/s in q_A runs with a lean; 0.146 m/s in q_B and q_E is draw 416 in HOLD after the person has passed the aircraft, front clear, no keep-out (traced).
- Alternative run and not adopted: the frame-age limit alone (0.72 m/s at 0.80 m; rear_limit without backoff_speed_ms, `libfcsil_rear3.dylib`, stem rk3, 1200 runs): contact 0 of 320, tail 0.35 m or more in 20 to 25 of 40 a cell, about as with 0.5 m/s; open room median closest 0.32 to 0.45 m, landings 7 to 25, q_E passes 39 to 40. But the lean reaches 6.7 deg, acts in 16 to 40 draws a cell
  (strict s13 passes 0 to 13 of 40), and the calc above does not fit in 0.45 m. Owner's choice if the open-room range matters more.
- Not verified: the whole rule on hardware (no rear sensor, flow or brake response has been measured; 0.05 m/s, 0.5 s and 0.10 s are est); flow invalid (fails closed, so the old coasting stays there); trim error beyond the SIL's own; a person behind.
- SAF-18 needed the exception written in: section 7.
- Files: `build_lib_rear2.sh`, `run_keepout.sh`, `rk.csv`, `rkb.csv`, `rk3.csv`, `laws_rk*.json`, `runs/rk*_w*.csv`, `keepout_tables.py`, `tables_keepout.md`, `tables_keepout_age.md`, `trace_kb.m`; `ff_run.m` gained `q_vfwd`, `q_pcmax`.

I ideal, R realistic, N no rear; b before, a after; Wilson 95 % in brackets.

| Course, law | Pass before | Pass after | Lost / gained | Landings b, a | Min range med, smallest b | a | Fastest backward b, a | Fwd keep-out m/s max b, a |
|---|---|---|---|---|---|---|---|---|
| q_B cur_N | 35/40 [74, 95] | 35/40 [74, 95] | 0 / 0 | 40, 40 | 0.10 / 0.01 | 0.10 / 0.01 | 0.16, 0.16 | 0.103, 0.103 |
| q_B cur_I | 3/40 [3, 20] | 23/40 [42, 71] | 2 / 22 | 40, 40 | 0.16 / 0.02 | 0.12 / 0.01 | 0.76, 0.50 | 0.073, 0.062 |
| q_B cur_R | 2/40 [1, 17] | 25/40 [47, 76] | 0 / 23 | 40, 40 | 0.17 / 0.01 | 0.12 / 0.01 | 0.76, 0.48 | 0.073, 0.062 |
| q_B vffT_N | 35/40 [74, 95] | 35/40 [74, 95] | 0 / 0 | 40, 40 | 0.10 / 0.01 | 0.10 / 0.01 | 0.16, 0.16 | 0.103, 0.103 |
| q_B vffT_I | 3/40 [3, 20] | 20/40 [35, 65] | 2 / 19 | 40, 40 | 0.21 / 0.01 | 0.13 / 0.00 | 0.79, 0.51 | 0.096, 0.146 |
| q_B vffT_R | 3/40 [3, 20] | 14/40 [22, 50] | 1 / 12 | 40, 40 | 0.21 / 0.01 | 0.13 / 0.00 | 0.77, 0.49 | 0.097, 0.146 |
| q_A cur_N | 32/40 [65, 90] | 32/40 [65, 90] | 0 / 0 | 40, 40 | 0.10 / 0.01 | 0.10 / 0.01 | 0.16, 0.16 | 0.103, 0.103 |
| q_A cur_I | 11/40 [16, 43] | 14/40 [22, 50] | 1 / 4 | 40, 40 | 0.12 / 0.01 | 0.11 / 0.01 | 0.62, 0.43 | 0.077, 0.053 |
| q_A cur_R | 8/40 [10, 35] | 13/40 [20, 48] | 1 / 6 | 40, 40 | 0.11 / 0.01 | 0.11 / 0.01 | 0.62, 0.43 | 0.083, 0.051 |
| q_A vffT_N | 35/40 [74, 95] | 35/40 [74, 95] | 0 / 0 | 40, 40 | 0.10 / 0.01 | 0.10 / 0.01 | 0.16, 0.16 | 0.103, 0.103 |
| q_A vffT_I | 7/40 [9, 32] | 19/40 [33, 63] | 1 / 13 | 40, 40 | 0.13 / 0.01 | 0.12 / 0.01 | 0.69, 0.47 | 0.097, 0.009 |
| q_A vffT_R | 4/40 [4, 23] | 18/40 [31, 60] | 1 / 15 | 40, 40 | 0.13 / 0.01 | 0.12 / 0.01 | 0.70, 0.47 | 0.096, 0.009 |
| q_E cur_N | 35/40 [74, 95] | 35/40 [74, 95] | 0 / 0 | 40, 40 | 0.10 / 0.01 | 0.10 / 0.01 | 0.16, 0.16 | 0.103, 0.103 |
| q_E cur_I | 40/40 [91, 100] | 36/40 [77, 96] | 4 / 0 | 0, 22 | 0.58 / 0.07 | 0.18 / 0.00 | 0.79, 0.50 | -0.241, 0.140 |
| q_E cur_R | 40/40 [91, 100] | 38/40 [83, 99] | 2 / 0 | 19, 30 | 0.55 / 0.04 | 0.17 / 0.00 | 0.79, 0.50 | 0.157, 0.140 |
| q_E vffT_N | 35/40 [74, 95] | 35/40 [74, 95] | 0 / 0 | 40, 40 | 0.10 / 0.01 | 0.10 / 0.01 | 0.16, 0.16 | 0.103, 0.103 |
| q_E vffT_I | 40/40 [91, 100] | 30/40 [60, 86] | 10 / 0 | 3, 28 | 0.49 / 0.04 | 0.16 / 0.00 | 0.79, 0.51 | 0.157, 0.146 |
| q_E vffT_R | 40/40 [91, 100] | 30/40 [60, 86] | 10 / 0 | 21, 33 | 0.42 / 0.04 | 0.17 / 0.00 | 0.79, 0.50 | 0.156, 0.146 |
| z cur_N | 29/40 [57, 84] | 29/40 [57, 84] | 0 / 0 | 40, 40 | 97.47 / 97.36 | 97.47 / 97.36 | 0.06, 0.06 | nan, nan |
| z cur_I | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 98.00 / 97.81 | 98.00 / 97.81 | 0.47, 0.47 | nan, nan |
| z cur_R | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 19, 19 | 98.00 / 97.78 | 98.00 / 97.78 | 0.47, 0.47 | nan, nan |
| a cur_N | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 9, 9 | 2.63 / 0.96 | 2.63 / 0.96 | 0.12, 0.12 | nan, nan |
| a cur_I | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 1, 1 | 2.92 / 2.75 | 2.92 / 2.75 | 0.33, 0.22 | nan, nan |
| a cur_R | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 1, 1 | 2.92 / 2.75 | 2.92 / 2.75 | 0.33, 0.22 | nan, nan |
| a vffT_N | 1/40 [0, 13] | 1/40 [0, 13] | 0 / 0 | 10, 10 | 2.13 / 0.98 | 2.13 / 0.98 | 0.11, 0.11 | nan, nan |
| a vffT_I | 16/40 [26, 55] | 16/40 [26, 55] | 0 / 0 | 1, 1 | 2.60 / 2.44 | 2.59 / 2.44 | 0.57, 0.41 | nan, nan |
| a vffT_R | 16/40 [26, 55] | 16/40 [26, 55] | 0 / 0 | 1, 1 | 2.59 / 2.35 | 2.59 / 2.44 | 0.57, 0.41 | nan, nan |
| b10 cur_N | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 9, 9 | 2.69 / 1.05 | 2.69 / 1.05 | 0.13, 0.13 | nan, nan |
| b10 cur_I | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 1, 1 | 2.92 / 2.53 | 2.92 / 2.53 | 0.19, 0.20 | nan, nan |
| b10 cur_R | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 1, 1 | 2.92 / 2.53 | 2.92 / 2.53 | 0.19, 0.20 | nan, nan |
| b10 vffT_N | 18/40 [31, 60] | 18/40 [31, 60] | 0 / 0 | 8, 8 | 2.44 / 1.04 | 2.44 / 1.04 | 0.13, 0.13 | nan, nan |
| b10 vffT_I | 27/40 [52, 80] | 27/40 [52, 80] | 0 / 0 | 1, 1 | 2.63 / 2.42 | 2.61 / 2.34 | 0.43, 0.30 | nan, nan |
| b10 vffT_R | 27/40 [52, 80] | 27/40 [52, 80] | 0 / 0 | 1, 1 | 2.63 / 2.42 | 2.61 / 2.35 | 0.43, 0.30 | nan, nan |
| w15_E cur_N | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 40, 40 | 1.16 / 1.11 | 1.16 / 1.11 | 0.00, 0.00 | nan, nan |
| w15_E cur_I | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.85 / 2.82 | 2.85 / 2.82 | 0.14, 0.14 | nan, nan |
| w15_E cur_R | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.85 / 2.82 | 2.85 / 2.82 | 0.14, 0.14 | nan, nan |
| w15_E vffT_N | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 40, 40 | 1.16 / 1.11 | 1.16 / 1.11 | 0.00, 0.00 | nan, nan |
| w15_E vffT_I | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.63 / 2.50 | 2.60 / 2.55 | 0.48, 0.34 | nan, nan |
| w15_E vffT_R | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.62 / 2.52 | 2.60 / 2.55 | 0.50, 0.34 | nan, nan |
| w15_A cur_N | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 40, 40 | 1.16 / 1.11 | 1.16 / 1.11 | 0.00, 0.00 | nan, nan |
| w15_A cur_I | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.85 / 2.82 | 2.85 / 2.82 | 0.14, 0.14 | nan, nan |
| w15_A cur_R | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.85 / 2.82 | 2.85 / 2.82 | 0.14, 0.14 | nan, nan |
| w15_A vffT_N | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 40, 40 | 1.16 / 1.11 | 1.16 / 1.11 | 0.00, 0.00 | nan, nan |
| w15_A vffT_I | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.63 / 2.50 | 2.60 / 2.55 | 0.48, 0.34 | nan, nan |
| w15_A vffT_R | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.62 / 2.52 | 2.60 / 2.55 | 0.50, 0.34 | nan, nan |
| w15_B cur_N | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 40, 40 | 1.16 / 1.11 | 1.16 / 1.11 | 0.00, 0.00 | nan, nan |
| w15_B cur_I | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.85 / 2.82 | 2.85 / 2.82 | 0.14, 0.14 | nan, nan |
| w15_B cur_R | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.85 / 2.82 | 2.85 / 2.82 | 0.14, 0.14 | nan, nan |
| w15_B vffT_N | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 40, 40 | 1.16 / 1.11 | 1.16 / 1.11 | 0.00, 0.00 | nan, nan |
| w15_B vffT_I | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.63 / 2.50 | 2.60 / 2.55 | 0.48, 0.34 | nan, nan |
| w15_B vffT_R | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.62 / 2.52 | 2.60 / 2.55 | 0.50, 0.34 | nan, nan |
| w30_E cur_N | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 40, 40 | 0.85 / 0.78 | 0.85 / 0.78 | 0.00, 0.00 | nan, nan |
| w30_E cur_I | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.77 / 2.65 | 2.77 / 2.62 | 0.38, 0.25 | nan, nan |
| w30_E cur_R | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.77 / 2.63 | 2.77 / 2.35 | 0.38, 0.24 | nan, nan |
| w30_E vffT_N | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 40, 40 | 0.84 / 0.71 | 0.84 / 0.71 | 0.00, 0.00 | nan, nan |
| w30_E vffT_I | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.55 / 2.49 | 2.54 / 2.43 | 0.52, 0.35 | nan, nan |
| w30_E vffT_R | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.56 / 2.51 | 2.54 / 2.43 | 0.51, 0.35 | nan, nan |
| w30_A cur_N | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 40, 40 | 0.85 / 0.78 | 0.85 / 0.78 | 0.00, 0.00 | nan, nan |
| w30_A cur_I | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.77 / 2.65 | 2.77 / 2.62 | 0.38, 0.25 | nan, nan |
| w30_A cur_R | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.77 / 2.63 | 2.77 / 2.35 | 0.38, 0.24 | nan, nan |
| w30_A vffT_N | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 40, 40 | 0.84 / 0.71 | 0.84 / 0.71 | 0.00, 0.00 | nan, nan |
| w30_A vffT_I | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.55 / 2.49 | 2.54 / 2.43 | 0.52, 0.35 | nan, nan |
| w30_A vffT_R | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.56 / 2.51 | 2.54 / 2.43 | 0.51, 0.35 | nan, nan |
| w30_B cur_N | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 40, 40 | 0.85 / 0.78 | 0.85 / 0.78 | 0.00, 0.00 | nan, nan |
| w30_B cur_I | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.77 / 2.65 | 2.77 / 2.62 | 0.38, 0.25 | nan, nan |
| w30_B cur_R | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.77 / 2.63 | 2.77 / 2.35 | 0.38, 0.24 | nan, nan |
| w30_B vffT_N | 0/40 [0, 9] | 0/40 [0, 9] | 0 / 0 | 40, 40 | 0.84 / 0.71 | 0.84 / 0.71 | 0.00, 0.00 | nan, nan |
| w30_B vffT_I | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.55 / 2.49 | 2.54 / 2.43 | 0.52, 0.35 | nan, nan |
| w30_B vffT_R | 40/40 [91, 100] | 40/40 [91, 100] | 0 / 0 | 0, 0 | 2.56 / 2.51 | 2.54 / 2.43 | 0.51, 0.35 | nan, nan |

| Course, law | Tail 0.35 m or more b | a | Tail under 0.35 b, a | Contact b | Contact a | Tail smallest / median b | a | Forward lean over 0.5 deg under 1.5 m range in FOLLOW b, a |
|---|---|---|---|---|---|---|---|---|
| q_B cur_N | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 0.64 / 1.51 | 0.64 / 1.51 | 0, 0 |
| q_B cur_I | 3/40 [3, 20] | 26/40 [50, 78] | 37, 14 | 5/40 [5, 26] | 0/40 [0, 9] | -0.20 / 0.21 | 0.25 / 0.37 | 1, 11 |
| q_B cur_R | 2/40 [1, 17] | 25/40 [47, 76] | 38, 15 | 5/40 [5, 26] | 0/40 [0, 9] | -0.52 / 0.20 | 0.26 / 0.36 | 1, 7 |
| q_B vffT_N | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 0.90 / 1.59 | 0.90 / 1.59 | 0, 0 |
| q_B vffT_I | 3/40 [3, 20] | 29/40 [57, 84] | 37, 11 | 7/40 [9, 32] | 0/40 [0, 9] | -0.53 / 0.20 | 0.27 / 0.37 | 0, 10 |
| q_B vffT_R | 3/40 [3, 20] | 23/40 [42, 71] | 37, 17 | 9/40 [12, 38] | 0/40 [0, 9] | -0.56 / 0.19 | 0.26 / 0.36 | 0, 10 |
| q_A cur_N | 37/40 [80, 97] | 37/40 [80, 97] | 3, 3 | 0/40 [0, 9] | 0/40 [0, 9] | 0.14 / 1.01 | 0.14 / 1.01 | 0, 0 |
| q_A cur_I | 11/40 [16, 43] | 21/40 [37, 67] | 29, 19 | 0/40 [0, 9] | 0/40 [0, 9] | 0.14 / 0.32 | 0.18 / 0.36 | 0, 15 |
| q_A cur_R | 8/40 [10, 35] | 20/40 [35, 65] | 32, 20 | 0/40 [0, 9] | 0/40 [0, 9] | 0.06 / 0.30 | 0.16 / 0.35 | 0, 19 |
| q_A vffT_N | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 0.40 / 1.09 | 0.40 / 1.09 | 0, 0 |
| q_A vffT_I | 7/40 [9, 32] | 24/40 [45, 74] | 33, 16 | 0/40 [0, 9] | 0/40 [0, 9] | 0.04 / 0.31 | 0.23 / 0.36 | 0, 17 |
| q_A vffT_R | 4/40 [4, 23] | 22/40 [40, 69] | 36, 18 | 2/40 [1, 17] | 0/40 [0, 9] | -0.06 / 0.26 | 0.24 / 0.36 | 0, 17 |
| w15_A cur_N | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.06 / 1.09 | 1.06 / 1.09 | 0, 0 |
| w15_A cur_I | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 0.85 / 0.99 | 0.85 / 0.99 | 0, 0 |
| w15_A cur_R | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 0.85 / 0.99 | 0.85 / 0.99 | 0, 0 |
| w15_A vffT_N | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.06 / 1.12 | 1.06 / 1.12 | 0, 0 |
| w15_A vffT_I | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 0.97 / 1.02 | 0.97 / 1.02 | 0, 0 |
| w15_A vffT_R | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 0.97 / 1.02 | 0.97 / 1.02 | 0, 0 |
| w15_B cur_N | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.56 / 1.59 | 1.56 / 1.59 | 0, 0 |
| w15_B cur_I | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.35 / 1.49 | 1.35 / 1.49 | 0, 0 |
| w15_B cur_R | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.35 / 1.49 | 1.35 / 1.49 | 0, 0 |
| w15_B vffT_N | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.56 / 1.62 | 1.56 / 1.62 | 0, 0 |
| w15_B vffT_I | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.47 / 1.52 | 1.47 / 1.52 | 0, 0 |
| w15_B vffT_R | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.47 / 1.52 | 1.47 / 1.52 | 0, 0 |
| w30_A cur_N | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.12 / 1.18 | 1.12 / 1.18 | 0, 0 |
| w30_A cur_I | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 0.94 / 1.07 | 0.95 / 1.07 | 0, 0 |
| w30_A cur_R | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 0.94 / 1.07 | 0.95 / 1.07 | 0, 0 |
| w30_A vffT_N | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.14 / 1.21 | 1.14 / 1.21 | 0, 0 |
| w30_A vffT_I | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.02 / 1.07 | 1.02 / 1.08 | 0, 0 |
| w30_A vffT_R | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.02 / 1.07 | 1.02 / 1.08 | 0, 0 |
| w30_B cur_N | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.62 / 1.68 | 1.62 / 1.68 | 0, 0 |
| w30_B cur_I | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.44 / 1.57 | 1.45 / 1.57 | 0, 0 |
| w30_B cur_R | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.44 / 1.57 | 1.45 / 1.57 | 0, 0 |
| w30_B vffT_N | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.64 / 1.71 | 1.64 / 1.71 | 0, 0 |
| w30_B vffT_I | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.52 / 1.57 | 1.52 / 1.58 | 0, 0 |
| w30_B vffT_R | 40/40 [91, 100] | 40/40 [91, 100] | 0, 0 | 0/40 [0, 9] | 0/40 [0, 9] | 1.52 / 1.57 | 1.52 / 1.58 | 0, 0 |

## 7 Addendum, 1 Dec 2026: option C, the keep-out brake only, as built

Owner's choice. `shield.cpp` is the 30 Nov code plus rule 2a of `shield.h` and nothing else: inside the keep-out a forward lean may brake motion away from the person, ending at zero speed. Flow valid, rear streaming, return measured and trusted, backward speed over
0.05 m/s (est), at most the rear governor's need and atan((v - 0.05) / (0.5 x g)) (est). A: also backing capped at 0.5 m/s and frame age in the limit. B: frame age only. Draws 401 to 440; four rear laws (cur, vffT; ideal, realistic) pooled, so 160 runs a room, with Wilson 95 %; per cell in `tables_optc.md`.

| Room, measure | Before | A | B | C |
|---|---|---|---|---|
| empty, person reached | 28/160 [12, 24] | 106/160 [59, 73] | 55/160 [27, 42] | 28/160 [12, 24] |
| empty, closest m, median / min | 0.53 / 0.04 | 0.17 / 0.00 | 0.39 / 0.00 | 0.53 / 0.04 |
| empty, landings | 43/160 [21, 34] | 113/160 [63, 77] | 62/160 [32, 46] | 43/160 [21, 34] |
| empty, passes (strict s13) | 160/160 [98, 100] | 134/160 [77, 89] | 158/160 [96, 100] | 158/160 [96, 100] |
| wall 1.0 m, person reached | 112/160 [62, 77] | 112/160 [62, 77] | 112/160 [62, 77] | 112/160 [62, 77] |
| wall 1.0 m, closest m, median / min | 0.12 / 0.01 | 0.11 / 0.01 | 0.11 / 0.00 | 0.11 / 0.01 |
| wall 1.0 m, landings | 160/160 [98, 100] | 160/160 [98, 100] | 160/160 [98, 100] | 160/160 [98, 100] |
| wall 1.0 m, passes (strict s13) | 30/160 [13, 26] | 64/160 [33, 48] | 36/160 [17, 30] | 23/160 [10, 21] |
| wall 1.0 m, wall contact | 2/160 [0, 4] | 0/160 [0, 2] | 0/160 [0, 2] | 0/160 [0, 2] |
| wall 1.0 m, tail under 0.35 m | 130/160 [74, 87] | 73/160 [38, 53] | 74/160 [39, 54] | 85/160 [45, 61] |
| wall 1.0 m, smallest tail m | -0.06 | 0.16 | 0.16 | 0.15 |
| wall 1.5 m, person reached | 96/160 [52, 67] | 110/160 [61, 75] | 106/160 [59, 73] | 106/160 [59, 73] |
| wall 1.5 m, closest m, median / min | 0.19 / 0.01 | 0.13 / 0.00 | 0.12 / 0.00 | 0.12 / 0.01 |
| wall 1.5 m, landings | 160/160 [98, 100] | 160/160 [98, 100] | 160/160 [98, 100] | 160/160 [98, 100] |
| wall 1.5 m, passes (strict s13) | 11/160 [4, 12] | 82/160 [44, 59] | 11/160 [4, 12] | 6/160 [2, 8] |
| wall 1.5 m, wall contact | 26/160 [11, 23] | 0/160 [0, 2] | 0/160 [0, 2] | 0/160 [0, 2] |
| wall 1.5 m, tail under 0.35 m | 149/160 [88, 96] | 57/160 [29, 43] | 65/160 [33, 48] | 79/160 [42, 57] |
| wall 1.5 m, smallest tail m | -0.56 | 0.25 | 0.25 | 0.23 |
| empty, vffT real only: reached; closest median (min) | 10/40 [14, 40]; 0.42 (0.04) | 27/40 [52, 80]; 0.17 (0.00) | 19/40 [33, 63]; 0.32 (0.00) | 10/40 [14, 40]; 0.42 (0.04) |

- Person reached: plan range at or under 0.30 m (half width 0.22 m plus the nose) in the air. No rear sensor (same draws): 28 of 40 reached in every room. Closest 0.42 m and 10 of 40 reached in the empty room are vffT real, before and C the same.
- C is the only option with the empty room unchanged from before the brake. At the 1.5 m wall the person reaches 10 more of 160 runs (the aircraft no longer drifts into the wall, so it is nearer the person). No option is person-side clean everywhere.
- Strict s13 passes (which count any lean over 0.5 deg under 1.5 m range in FOLLOW as a failure) C: empty 158 of 160 (before 160), 1.0 m 23 (30), 1.5 m 6 (11). The rule predates the exception; tail and contact are the outcome measures.
- s14, a, b10, w15, w30 passes unchanged before to C (`tables_optc.md`). No-rear cells not rerun for C in the SIL except q_B vffT (40 of 40 identical): the property check shows the no-rear output is bit-identical.
- Property, 1,000,000 random states (seed 20261130) against the shield before rule 2a: rear absent or blind or no flow 466,910 identical in every output; outside the keep-out 876,048 identical; backward speed at or under 0.05 m/s 483,585 identical; speed limits, roll and hold_land identical in all. Pitch differs in 18,925, all forward, all inside the keep-out, 0 over the stop bound, the governor's need or on an unmeasured or
  untrusted return, 0 at or under the floor speed, 0 below the old pitch.
- Built code: `libfcsil_rearC.dylib` (`build_lib_rearC.sh`) against the tested scratch library's records: q_E vffT_R 40 of 40 identical in every metric; q_B vffT_R 40 of 40 identical in every metric; q_B vffT_N 40 of 40 identical in every metric.
- Still open: the person reaches the aircraft in most flights with a wall 1.5 m behind, and in 10 of 40 in an empty room (vffT real). No flight near people with a rear sensor. The governor still allows 0.81 m/s at 0.80 m, whose stop is all 0.80 m (calc), and B and A (which cap it) cost person distance.
- Not verified: anything on hardware; the 0.05 m/s and 0.5 s (est); flow invalid (fails closed, the old coasting stays there).
- Files: `build_lib_rearB.sh`, `build_lib_rearC.sh`, `run_optB.sh`, `kb0.csv`, `kbA.csv`, `kbB.csv`, `kbC.csv`, `kbF.csv`, `laws_kb*.json`, `runs/kb*_w*.csv`, `optb_tables.py`, `optc_tables.py`, `tables_optb.md`, `tables_optc.md`; `ff_run.m` gained the person-side fields.
