# PURSUIT-1 frame B: rotor guard aerodynamic study (2026-11-18)

Scope: the guard round each rotor of frame B (97 g all-up, one 18650, 4 x GTS V3 1003 18000KV, Gemfan 2015 2-blade,
50.8 mm, 114 mm wheelbase, one-piece PLA). Figure of merit: hover endurance at the full mass, guard mass included.
Hard constraint: a finger guard round every prop. Every earlier aero conclusion (sim/duct_cfd/LOG.md sections 6 to 9,
the "lip gives no thrust at 1.25 mm" line in an earlier re-check) is treated as unproven.

Labels used on every number:
- **[VAL]** validated against an independent reference within the stated tolerance
- **[CAL]** calibrated model: checked against measured data for similar props, error band stated
- **[LIT]** taken from (or interpolated between) published measurements, source cited
- **[EST]** engineering estimate, not validated; the band is a judgement
- **[CAD]** computed from the solid model (FreeCAD volume x 1.24 g/cm3)
- **[CFD-NV]** CFD result that is not validated (see section 4)

Nothing here is measured on PURSUIT-1 hardware. The coupons in section 7 exist to replace sections 4 and 5 with
measurements.

## 0. Answer

Recommended guard (section 6): **lip duct, tip gap 0.8 mm, inner bellmouth lip radius 2.5 mm (4.9 % D), throat
straight from 4 mm below to 1.0 mm above the prop plane, top 3.5 mm above the prop, 0.84 mm wall, 45 deg chamfer
under the lip, 18 diamond cut-outs only below 4 mm under the prop, spokes unchanged.** 3.35 g per guard [CAD]
(current ring 2.57 g [CAD]), so +3.1 g on the aircraft.

Predicted endurance change against the current ring: **+4.6 % median, -1.5 % to +11.0 % (10th to 90th
percentile), probability of being better 0.83** [EST, literature-calibrated, section 5]. In minutes: about 25.7 to
26.9 min median (absolute minutes carry the larger motor and cell uncertainty: 22.6 to 30.5 min across the band).
About two thirds of the median gain comes from closing the gap (the plain ring at 0.8 mm alone: +3.1 %); the lip
adds the rest and is what the literature says makes a tight gap pay. The prediction is not strong enough to
build the frame on: the coupons in section 7 measure it.

The largest single lever is not aerodynamic: the four current rings weigh 10.3 g [CAD], 10.6 % of the aircraft. With
no guard at all the model gives +18.9 % endurance [EST]; the guard is mandatory, so the job is to make the 10 g
work. A tight gap, and a lip to make the gap work, is the only option in the literature that pays back its own mass;
the CFD here confirms the lip-versus-sharp-ring sign but cannot size it.

What is validated: the BEMT hover point against measured static data of four similar props (FM error band about
+-0.1, section 3), and the actuator-disk CFD of the OPEN rotor against momentum theory for the same loading
(+4.8 to +6.7 %, about +4 % mesh-extrapolated; 3 meshes, 2 domains, section 4). What is not: every ducted number. The ducted CFD runs are
reported for the sign of the lip effect only. The guard ranking rests on published shrouded-rotor data at larger
size, scaled with stated judgement; the stand test decides.

## 1. Operating point

| Quantity | Value | Label / source |
|---|---|---|
| All-up mass, current ring | 97.0 g, 24.25 gf = 0.238 N per rotor | DEPLOY_CORE.md |
| Disk area (D 50.8) | 2.03e-3 m2; disk loading 117 N/m2 | calc |
| Ideal induced power per rotor | 1.66 W (T^1.5 / sqrt(2 rho A), rho 1.20) | calc |
| Hover rpm | 26,800 median (23,600 to 31,700) | [CAL] BEMT, section 3 |
| Tip speed | 69 m/s (227 ft/s) at 26,000 rpm | calc |
| Blade Reynolds number, 0.75 R | about 22,000 | [CAL] BEMT |
| Lip Reynolds number (r_lip 2.5 mm, inflow 7 m/s) | about 1,200 | calc |
| Shaft power per rotor | 3.35 W median (2.85 to 4.21), FM 0.50 (0.40 to 0.58) | [CAL] BEMT |
| Electrical power per motor, current ring | 4.7 W median (4.1 to 5.4) | [EST] section 5 |
| Endurance, current ring | 25.7 min median (22.6 to 29.1) | [EST] section 5 |

## 2. Literature: design rules with numbers

| Source | Scale, Re | Finding (numbers) |
|---|---|---|
| Pereira, PhD thesis, U. Maryland 2008, [drum.lib.umd.edu/handle/1903/8752](https://drum.lib.umd.edu/handle/1903/8752) | 16 cm rotor, tip Re 11,500 to 23,000 (ours about 22,000), 17 shrouds | Thrust up to +94 % at equal power, or up to -62 % power at equal thrust, vs the open rotor. Larger lip radius and smaller tip gap always helped. Best hover model: lip radius 13 % D, tip gap 0.1 % D, diffuser 10 deg included, diffuser length 50 % of throat D (31 to 72 % tested). Sensitivity (Pereira's Table 3.2): FM* ratio falls 0.5 to 1.8 per +1 % D of gap (range tested 0.1 to 1.6 % D); rises about 0.09 per +1 % D of lip radius (6.5 to 13 % D), nearly independent of the other parameters. Exit pressure did not reach ambient on short shrouds, so simple duct momentum theory over-predicts |
| Hrishikeshavan, Sirohi, Tishchenko, Chopra, JAHS 56, 012008 (2011), [pdf](https://sites.utexas.edu/sirohi/files/2017/07/015_hrishikeshavan11_jahs.pdf) | 9 in rotor MAV, tip Re 20,000 to 100,000 | Tip gap must stay below 1.2 % R (0.6 % D) "for good performance"; they flew 1.5 % R because smaller gaps rubbed. Shroud with lip 9 % D, length 15 % D, sigma_d 1.0: +40 % power loading, shroud thrust 30 to 40 % of total (ideal 50 %). Outer half of the lip carries little load: shorten it to save mass. Mass rule (their eq. 17 to 20): shroud mass must stay below about 26 % of the unshrouded vehicle for a net gain at equal span |
| Martin and Tung, AHS Forum 60 (2004), via Pereira section 1 | 10 in ducted rotor, lips 1.7 % and 2.9 % D, sigma_d about 1.0 | Lip 2.9 % D: FM 0.67 / 0.51 / 0.46 at gaps 0.5 / 1 / 2 % D against 0.44 open (FM ratio 1.52 / 1.16 / 1.045). Lip 1.7 % D: max CT about 15 % below the 2.9 % lip at the same gap. Below 40 to 52 m/s tip speed the shrouded CT fell under the open rotor's (laminar separation on the lip or duct viscous loss). Our tip speed is 69 m/s, above that knee, but our lip Re is about 4 times lower than theirs |
| Hubbard, NACA TN 2024 (1950), via Pereira | shrouded propellers, lip 1.5 % D, length 24 % D | Gap 0.2 to 4.4 % D: total thrust fell 84 %, mostly shroud thrust lost; power fell 15 % |
| Mort, NASA SP-116 (1966), via Pereira | 7 ft ducted fan | Gap 0.3 to 2.0 % D: static thrust -20 %, mostly shroud thrust. Smaller models lose shroud-thrust per power faster with gap |
| Review data quoted by Pereira (section 1.6) | various ducted fans | FM 0.74 at lip 5 % D falling to 0.50 at lip radius zero (sharp inlet) |
| Sensors 23(14):6413 (2023), ducted coaxial rotor, [mdpi](https://www.mdpi.com/1424-8220/23/14/6413) | small ducted coaxial rotor | Tip clearance dominant for gaps at or below 1.5 % R (0.75 % D); best FM 0.61 (abstract only read) |
| Perforated / lattice guards | | No controlled study found at this scale. One 2013 honours thesis on perforated 2-D ducts (results not read) and anecdotal hobby tests only. Rule used here: physics only; perforations near the rotor plane open a tip leakage path (bad); perforations well downstream of the rotor only shorten the effective duct |
| UIUC propeller data, Brandt / Deters / Selig, [vol 2](https://m-selig.ae.illinois.edu/props/volume-2/propDB-volume-2.html), Deters et al. AIAA 2014-2151 [pdf](https://m-selig.web.engr.illinois.edu/pubs/DetersAnandaSelig-2014-AIAA-2014-2151.pdf) | 2.5 to 3.2 in props, Re 15,000 to 31,000 | Static FM of GWS 2.5x1, 3x2, 3x3 and MI 3.2x2.2: 0.45 to 0.59 (used to calibrate the BEMT, section 3) |
| RCinpower GTS V3 1003 18000KV manual (Rotorama), [pdf](https://www.rotorama.com/assets/docs/92756d74646b7c4a469ca8a16b9daf55/47664-1/rcinpower-gts-v3-1003-18000kv-manual-en.pdf) | this motor + GF2015R*2, 3.7 V | 50 %: 3.0 A, 50 g, 11.1 W (4.505 g/W); 100 %: 10.8 A, 107 g, 40.0 W |

Design rules extracted, in our units (D = 50.8 mm):

| Rule | Literature value | At D 50.8 | What frame B v3.1 has |
|---|---|---|---|
| Tip gap for a real duct effect | below 0.6 to 1.2 % D (Hrishikeshavan, Sensors 2023); gains fall fast to 2 % D (Martin) | below 0.3 to 0.6 mm; useful up to about 1 mm | 1.25 mm = 2.5 % D: past the knee |
| Inlet lip radius | 13 % D optimum (Pereira), 9 % D flown (Hrishikeshavan), 2.9 % D still gains (Martin); sharp lips separate | 6.6 mm optimum, 1.5 mm useful minimum | 0.42 mm round top on a 0.84 wall = 0.8 % D: effectively sharp |
| Diffuser | 10 deg included (5 deg half angle), length 31 to 72 % D, expansion about 1.1 | 16 to 36 mm long | none; diamonds vent the skirt from 2.5 mm below the prop |
| Duct length | 15 % D still gave +40 % PL (with a 9 % D lip and a 0.75 % D gap) | 7.6 mm | 15 mm total, 3.4 mm above the prop |
| Shroud mass | net gain only if the shroud thrust exceeds its weight; outer lip removable | | 10.3 g for four |

Reading for this aircraft: the current ring sits where the literature says a shroud gives nothing (sharp lip, 2.5 % D
gap) and pays 10 % of the aircraft mass for it. Lip radius and gap are the two parameters with a monotonic, large
effect; we cannot reach the optimum lip (6.6 mm) without a mass penalty that cancels it, so the useful corner is a
modest lip (1.5 to 2.5 mm) at the tightest gap the print and motor tolerances allow.

## 3. BEMT model of the Gemfan 2015 [CAL]

Code: `sim/duct_cfd/bemt.py` (hover BEMT with swirl, Prandtl tip and hub loss; polars from NeuralFoil "large",
n_crit 9, thin cambered sections NACA 3404 / 4405 / 5406, tabulated over alpha and Re). NeuralFoil was pip-installed
into `sim/duct_cfd/.venv` (about 390 MB with its aerosandbox dependency; delete the folder to reclaim it).

Geometry: no measured geometry of the Gemfan 2015 is published. Estimate: 2 blades, R 25.4 mm, hub 0.12 R, helical
twist at the label pitch 38.1 mm, broad whoop blade c/R 0.30 peak, rounded tip (`gemfan_2015()`). Uncertainty is
carried by a sweep: pitch x 0.85 / 1.0 / 1.15 (the UIUC scans show real 0.75 R pitch 5 to 15 % off the label), chord
x 0.8 / 1.0 / 1.2, three sections: 27 cases, 24 solved (`bemt_sweep.py`, `bemt_gf2015.json`).

Calibration against measured static data (same code, measured UIUC geometry), 10,000 and 15,000 rpm:

| Prop | rpm | Re 0.75R | CT meas | CT BEMT | CP meas | CP BEMT | FM meas | FM BEMT |
|---|---|---|---|---|---|---|---|---|
| GWS 3x2 | 10,030 | 20,900 | 0.135 | 0.138 | 0.0691 | 0.0762 | 0.573 | 0.538 |
| GWS 3x2 | 14,913 | 31,100 | 0.137 | 0.154 | 0.0694 | 0.0806 | 0.582 | 0.600 |
| MI 3.2x2.2 | 10,057 | 15,300 | 0.112 | 0.086 | 0.0534 | 0.0451 | 0.561 | 0.443 |
| MI 3.2x2.2 | 14,917 | 22,800 | 0.120 | 0.094 | 0.0563 | 0.0462 | 0.587 | 0.499 |
| GWS 2.5x1 | 10,067 | 16,700 | 0.075 | 0.103 | 0.0366 | 0.0504 | 0.447 | 0.521 |
| GWS 2.5x1 | 14,993 | 24,900 | 0.075 | 0.105 | 0.0341 | 0.0490 | 0.484 | 0.555 |
| GWS 3x3 | 9,910 | 17,600 | 0.194 | 0.147 | 0.1438 | 0.1273 | 0.473 | 0.352 |
| GWS 3x3 | 14,920 | 26,500 | 0.195 | 0.150 | 0.1434 | 0.1285 | 0.478 | 0.361 |

(NACA 4405 section; the other two sections are within a few % of these.) CT errors -25 to +37 %, FM errors -0.12 to
+0.07. The BEMT is good to about +-0.1 in FM, i.e. +-20 % in hover power; it is used for the hover rpm, the radial
loading shape (CFD input) and the power-thrust exponent, not as an absolute power prediction.

Gemfan 2015 at 24.25 gf per rotor (all 24 cases):

| | min | median | max |
|---|---|---|---|
| rpm | 23,600 | 26,800 | 31,700 |
| shaft power, W | 2.85 | 3.35 | 4.21 |
| FM | 0.40 | 0.50 | 0.58 |
| exponent k in P ~ T^k (24 to 50 gf) | 1.30 | 1.41 | 1.48 |

Cross-check with the vendor table (electrical, 3.7 V): at 50 g, 11.1 W; BEMT nominal shaft power at 50 g is 8.98 W,
so drive efficiency about 0.81. At 107 g, 40.0 W against 27.3 W shaft: 0.68 (copper loss). The two vendor points do
not fit a constant-loss motor model (the fit gives a negative no-load loss), so the drive efficiency at hover is taken
as 0.70 to 0.84 and the electrical exponent as 1.40 to 1.65. The vendor table extrapolated down to 24.25 g gives
3.3 to 3.75 W per motor, the low end of the 3.4 to 6.0 W range used below.

## 4. CFD: what was wrong, what was fixed, what is validated

### 4.1 Diagnosis of the old set-up

The old open-rotor offset (+14 % at 65 mm, LOG.md section 6; the stored 50.8 mm run `cases_v3/v3_open` reproduces
+14.2 % on the same metric; the "46 %" figure could not be reproduced from the stored logs) comes mainly from HOW the
disk velocity was read, not from the domain or the turbulence model:

1. The disk velocity was the volume average of U over the cells that carry the body force. On a collocated grid
   the 119 Pa pressure jump across a 2-cell layer biases the cell-centred velocity there (Rhie-Chow). Read from the
   face fluxes on the disk's upstream and downstream faces instead (`diskflux.py`), the same open-rotor solution
   gives +2.5 % (uniform loading, laminar) instead of +19 %, and +6.7 % instead of +17 % (BEMT loading, SST).
2. Laminar and SST give the same answer to 3 %; turbulent mixing is not the cause.
3. The disk was uniformly loaded with a step at the tip, which the momentum comparison cannot match.
4. Duct and open meshes put a different number of cells across the disk, so the bias in (1) differed between
   the cases that the old R and H ratios divided. **The old duct ranking (LOG.md sections 7 to 9, sweep_scores.txt)
   therefore cannot rank ducts and is withdrawn**, including the basis of the lip removal.
5. The ring cases oscillate under steady SIMPLE (separating flow at a sharp lip); a steady snapshot is not a mean.

### 4.2 Fixed set-up (`gen_case_v4.py`, `post_v4.py`, `diskflux.py`, `make_transient.py`, `score_ducts.py`)

- Axisymmetric 5 deg wedge, D 50.8 mm, slip hub rod r 3.05 mm, domain 6 R upstream and radially, 12 R downstream.
- Disk split into 12 radial bands, each with the BEMT axial force and the BEMT tangential (swirl) force at hover
  (`loading.py` -> `loading_gf2015.json`): the loading matches the BEMT radial distribution band by band.
- Induced power = sum over bands of (band thrust x band axial velocity from face fluxes). Reference = momentum
  theory for the same loading, annulus by annulus: v = sqrt(dT / (2 rho dA)), P_mom = 1.756 W.
- Cases that oscillate are restarted transient (pimpleFoam from the steady field; 40 ms = 11 flow-through times for
  the open-rotor check, 10 ms = 3 flow-through times for the ducts) and time-averaged over the second half (phiMean,
  mean duct force); where the transient would not run, over 1,000 further steady iterations (`avg_phi.py`).

### 4.3 Open-rotor validation [VAL]

Reference: momentum theory for the same 12-band BEMT loading, P_mom = 1.756 W (uniform loading: 1.676 W).
T = 0.2379 N on the disk in every case.

| Case | Loading | Model | Mesh factor | Domain | Cells | P from face flux, W | CFD / momentum | Old metric (volAverage in force cells) |
|---|---|---|---|---|---|---|---|---|
| o_u_lam | uniform | laminar | 1.0 | 6 R | 17,370 | 1.717 | 1.025 | 1.190 |
| o_u_sst | uniform | SST | 1.0 | 6 R | 17,370 | 1.719 | 1.026 | 1.145 |
| o_b_lam | BEMT | laminar | 1.0 | 6 R | 17,370 | 1.917 | 1.092 | 1.227 |
| o_b_sst | BEMT | SST | 1.0 | 6 R | 17,370 | 1.873 | 1.067 | 1.172 |
| o_b_sst_f9 | BEMT | SST | 1.0 | 9 R | 35,136 | 1.875 | 1.068 | 1.173 |
| o_b_sst_r15 | BEMT | SST | 1.5 | 6 R | 38,745 | 1.853 | 1.055 | 1.164 |
| o_b_sst_r225 | BEMT | SST | 2.25 | 6 R | 87,493 | 1.840 | 1.048 | 1.149 |
| o_b_sst_tr | BEMT | SST, transient 40 ms, averaged | 1.0 | 6 R | 17,370 | 1.874 | 1.068 | |

Mesh: three levels (1.0, 1.5, 2.25; 17k, 39k, 87k cells) converge monotonically, 1.067, 1.055, 1.048 (successive
changes 1.1 % and 0.7 %); Richardson extrapolation gives about 1.04. Domain 6 R to 9 R: +0.1 %. Transient
averaging reproduces the steady answer to 0.1 %. A fourth level (3.0, 155k cells) was started and stopped to stay
inside the compute budget.
Verdict: the integrated induced power of the open actuator disk is within +4 to +7 % of momentum theory, mesh-
and domain-independent to about 1 %: **validated to the 10 % criterion**. Not validated: the radial distribution in
the outer 15 % of the span. Every mesh shows a steady recirculation at the disk edge (negative axial flux in the
outermost band), which no real rotor has. The tip region is exactly where the gap and the lip act, so the validation
does not carry over to the ducted cases.

### 4.4 Ducted cases [CFD-NV]

Equal-total-thrust ratio R = (P_duct / P_open) x (T_rotor / T_total)^1.5 against the open rotor on the same mesh
level (`score_ducts.py`). Rotor force fixed at 0.2379 N with the BEMT shape. "full" = solid skirt to the plate,
"short" = duct cut off where the diamond band starts (the band treated as fully open).

| Case | Guard | Gap mm | Skirt | Mesh | Treatment | T_duct / T_rotor | R vs open |
|---|---|---|---|---|---|---|---|
| d_ring_short_tr | current ring (r 0.42 top) | 1.25 | short (5.9 mm) | 1.0 | transient, averaged | +0.013 | 0.99 |
| d_ring_full | current ring | 1.25 | full (15 mm) | 1.0 | steady | +0.015 | 1.22 |
| d_ring_full_tr (added 2026-11-21) | current ring | 1.25 | full (15 mm) | 1.0 | transient restart of d_ring_full, mean of 15 to 20 ms | +0.010 | 1.11 |
| d_ring_full_r15 | current ring | 1.25 | full | 1.5 | steady | +0.005 | 1.16 |
| d_lip25_g08_short_pa | lip 2.5 | 0.8 | short (8.5 mm) | 1.0 | steady, pseudo-time averaged (oscillates +-11 %) | +0.171 | 1.00 |
| d_lip25_g125_short_pa | lip 2.5 | 1.25 | short | 1.0 | steady, pseudo-time averaged | +0.163 | 1.02 |
| d_lip25_g08_full | lip 2.5 | 0.8 | full (15.1 mm) | 1.0 | steady | +0.127 | 0.99 |
| d_lip25_g08_full_r15 | lip 2.5 | 0.8 | full | 1.5 | steady | +0.097 | 1.03 |
| d_lip25_g125_full | lip 2.5 | 1.25 | full | 1.0 | steady | +0.084 | 1.02 |
| d_lip15_g08_short_tr | lip 1.5 | 0.8 | short (7.5 mm) | 1.0 | transient, averaged | +0.073 | 1.02 |

Note, 2026-11-21: the steady d_ring_full run had not settled (disk power cycling by 1.5 %, guard thrust between 0.5
and 2.5 % of rotor thrust), so its 1.22 is a snapshot. The transient restart gives 1.11; the cases and their
convergence are in docs/record/notes/cfd.md section 2.

The lip cases on the short skirt would not run transient (aspect-ratio-170 cells at the bead forced time steps of
1e-6 s; at a Courant limit of 4 the ring and lip 1.5 runs diverged and were restarted at 1.0), so they were
averaged over 1,000 further steady iterations instead.

Why these numbers are not used for the decision: (1) the rotor loading is held at the open-rotor BEMT shape, so the
model has no tip-loss change with gap and no blade-tip vortex, which is the main mechanism of the gap effect; (2)
the lip Reynolds number is about 1,200, a laminar-separation regime where SST RANS is not reliable; (3) there is no
ducted reference at this size to validate against; (4) the diamond cut-outs cannot be represented in an axisymmetric
model, so each guard was run as a solid skirt ("full") and cut off at the top of the cut-out band ("short") to
bracket them. What they do show:
(1) the lip works as a lip: it carries 7 to 17 % of the rotor thrust as suction, the sharp ring 0.5 to 1.5 %;
(2) on a solid skirt the sharp ring is 13 to 23 % worse than the lip at the same rotor loading (it straightens the
wake without any inlet thrust), which is the failure mode the literature warns about; (3) on the real vented skirt
ring and lips all sit within 3 % of the open rotor at fixed loading, so in this model the lip's gain does not appear without the
tip-gap mechanism, which the model does not have; (4) the duct results move 4 to 5 % between mesh levels 1.0 and
1.5 (the open rotor moves 1 %). Net: the CFD supports the sign of the lip-versus-sharp-ring comparison, cannot size
it, and gives no evidence for or against the gap effect. The intervals in section 5 were widened accordingly.

## 5. Parametric comparison [EST, literature-calibrated]

Model (`sim/duct_cfd/aero_study.py`, `aero_study_results.json`): electrical power per motor
P = P_e0 x R^m x (1 + b) x (T / 24.25 gf)^k_e, endurance t = E / (4 P + P_av). R = power of the guarded rotor over
the open rotor at the same total thrust (aero only), triangular (low, mode, high) per variant from the anchors in
section 2. Inputs drawn independently (40,000 samples): P_e0 = BEMT shaft power (2.85 to 4.21 W) / drive efficiency
(0.70 to 0.84); k_e 1.40 to 1.65; m 1.00 to 1.15; spoke download b 0.5 to 2 %; usable energy 8.6 to 9.5 Wh;
avionics 1.8 to 3.0 W. Guard masses are [CAD] (FreeCAD and the Pappus formula in `guard_profiles.py` agree to
0.001 g). AUW = 97.0 g - 4 x 2.57 g + 4 x guard. Treating R draws as independent between variants widens the
difference bands (the variants share most unknowns), so the bands are conservative.

How the R anchors were set (mode, with low to high):
- b, current ring: 1.02 (0.96 to 1.10). Gap 2.5 % D with an effectively sharp 0.8 % D lip: Hubbard and Mort show
  the shroud thrust gone by 2 to 4 % D; the sharp-inlet data (FM 0.74 to 0.50 as lip radius goes to zero) and
  Martin's 1.7 % D lip put a sharp ring below a rounded one. Small skin-friction and inlet-separation penalty.
- b1 / b2, same ring at 0.8 / 0.6 mm: 0.99 / 0.98: a little tip-loss relief, no lip suction.
- c, lip at 0.8 mm (1.6 % D): Martin's 2.9 % D lip interpolated to 1.6 % D gives FM ratio 1.09 (R 0.92); Pereira's
  lip sensitivity (+0.09 FM ratio per % D) halved for our larger gap; the scale penalty (lip Re about 1,200 against
  about 5,000 for Martin, Martin's own low-tip-speed loss) moves the mode to the conservative side and the high end
  above 1.0. Lip 1.5 mm: 0.96 (0.90 to 1.05); 2.5 mm: 0.93 (0.85 to 1.03); 4.0 mm: 0.91 (0.83 to 1.02).
- c4, lip 2.5 at 0.6 mm: 0.91 (0.83 to 1.02); c5, lip 2.5 at 1.25 mm: 0.98 (0.90 to 1.06).
- d, c2 plus a 5 deg half-angle diffuser on a solid skirt (expansion 1.07 over 9 mm, 18 % D): 0.91 (0.83 to 1.02).
- e1, current ring with a 75 % open lattice skirt: as b, 1.02 (0.96 to 1.11); e2, c2 with a 75 % open lattice below
  4 mm under the prop: 0.94 (0.86 to 1.04); e3, cut-outs at the rotor plane: 1.05 (0.99 to 1.15).
- After the ducted CFD (section 4.4) every lip mode was moved 0.01 towards 1 and every no-lip ring mode 0.01 below
  its first value, and the high ends widened, because the CFD at fixed loading shows no lip benefit on a vented skirt.
- Spokes (all variants, unchanged): 3 teardrop spokes 1.2 mm wide plus the 1.2 mm keel, about 93 mm2 = 4.6 % of the
  disk, 4.6 to 7.6 mm below the prop in a wake of about 9 m/s, Cd 0.3 to 0.5: download 0.5 to 2 % of thrust.

Results (10th / 50th / 90th percentile):

| Variant | Guard g [CAD] | AUW g | R mode (lo to hi) | T at equal P vs open | P per motor W | Endurance min | Endurance vs b % | P(better than b) |
|---|---|---|---|---|---|---|---|---|
| a open rotor (no guard) | 0.00 | 86.7 | 1.00 | 1.000 | 3.39 / 3.83 / 4.37 | 27.1 / 30.6 / 34.4 | +14.8 / +18.9 / +23.6 | 1.00 |
| b current ring, gap 1.25 | 2.57 | 97.0 | 1.02 (0.96 to 1.10) | 0.986 | 4.11 / 4.67 / 5.36 | 22.6 / 25.7 / 29.1 | 0 (reference) | - |
| b1 ring, gap 0.8 | 2.52 | 96.8 | 0.99 (0.94 to 1.06) | 1.007 | 3.97 / 4.51 / 5.17 | 23.4 / 26.5 / 29.9 | -1.5 / +3.1 / +8.0 | 0.80 |
| b2 ring, gap 0.6 | 2.50 | 96.7 | 0.98 (0.93 to 1.05) | 1.014 | 3.92 / 4.46 / 5.10 | 23.6 / 26.8 / 30.2 | -0.4 / +4.3 / +9.2 | 0.88 |
| c1 lip 1.5, gap 0.8 | 2.82 | 98.0 | 0.96 (0.90 to 1.05) | 1.029 | 3.92 / 4.47 / 5.13 | 23.6 / 26.8 / 30.3 | -1.2 / +4.2 / +9.7 | 0.83 |
| **c2 lip 2.5, gap 0.8 (recommended)** | **3.35** | **100.1** | **0.93 (0.85 to 1.03)** | **1.053** | **3.89 / 4.45 / 5.12** | **23.6 / 26.9 / 30.5** | **-1.5 / +4.6 / +11.0** | **0.83** |
| c3 lip 4.0, gap 0.8 | 4.42 | 104.4 | 0.91 (0.83 to 1.02) | 1.069 | 4.05 / 4.65 / 5.35 | 22.7 / 25.9 / 29.4 | -5.7 / +0.6 / +7.1 | 0.55 |
| c4 lip 2.5, gap 0.6 | 3.33 | 100.0 | 0.91 (0.83 to 1.02) | 1.069 | 3.80 / 4.35 / 5.02 | 24.0 / 27.4 / 31.1 | -0.1 / +6.5 / +13.5 | 0.90 |
| c5 lip 2.5, gap 1.25 | 3.41 | 100.4 | 0.98 (0.90 to 1.06) | 1.014 | 4.11 / 4.69 / 5.38 | 22.5 / 25.7 / 29.0 | -5.4 / -0.2 / +5.4 | 0.48 |
| d lip 2.5, gap 0.8, 5 deg diffuser, solid skirt | 3.65 | 101.3 | 0.91 (0.83 to 1.02) | 1.069 | 3.87 / 4.44 / 5.12 | 23.6 / 26.9 / 30.6 | -1.8 / +4.7 / +11.6 | 0.82 |
| e1 ring 1.25, 75 % open lattice skirt | 2.10 | 95.1 | 1.02 (0.96 to 1.11) | 0.986 | 4.00 / 4.55 / 5.22 | 23.2 / 26.3 / 29.7 | -2.7 / +2.4 / +7.7 | 0.72 |
| e2 c2 with 75 % open lattice below -4 mm | 2.93 | 98.4 | 0.94 (0.86 to 1.04) | 1.045 | 3.83 / 4.38 / 5.04 | 23.9 / 27.3 / 30.9 | -0.2 / +6.0 / +12.4 | 0.89 |
| e3 ring with cut-outs at the rotor plane | 2.48 | 96.7 | 1.05 (0.99 to 1.15) | 0.966 | 4.23 / 4.83 / 5.54 | 22.0 / 25.0 / 28.3 | -7.8 / -2.8 / +2.3 | 0.25 |

Gap sweep (f) is rows b, b1, b2 (no lip) and c5, c2, c4 (lip 2.5): 1.25 / 0.8 / 0.6 mm.
Closing 1.25 to 0.8 mm is worth about +3 % endurance with no lip and +5 % with the lip; 0.8 to 0.6 mm a further
+1 to +2 % [EST]. Each gram on the aircraft costs about 1.4 % endurance (AUW^1.40 to 1.65).

Notes:
- "T at P" = thrust at equal shaft power relative to the open rotor, R^(-1/1.41), at the mode.
- Gap 0.6 mm (c4) scores best but its worst-case tolerance stack (section 6) is 0.1 mm of clearance: not
  recommended until the 0.8 mm coupon has shown its real gap and runout.
- The lip beyond 2.5 mm (c3) costs more mass than it returns.
- A diffuser (d) needs a solid skirt; its gain is eaten by the 0.3 g it adds per guard.
- A lattice skirt (e2) is the next step after the coupon test, if the frame FE (ring stiffness, currently 1.44 N/mm
  at the lip) still passes with 75 % of the lower skirt removed; it adds about 1.4 % on c2 (+6.0 % against +4.6 %).
- Never put cut-outs at the rotor plane (e3).
- Forward flight at 1 to 2 m/s: advance ratio 0.03; ring cross-flow drag about 8 mN on the aircraft at 2 m/s (Cd 1,
  frontal 3.4e-3 m2), under 1 % of thrust; the lip changes it by less than that. Not a discriminator.

## 6. Recommended geometry

Section (one rotor, z up from the bed, prop plane z_p = 11.6 mm, all in `guard_profiles.section("lip", 0.8, rl=2.5)`):

| Parameter | Value | Why |
|---|---|---|
| Tip gap (radial, prop tip to throat) | 0.80 mm: throat radius 26.20 mm (throat D 52.40) | 1.6 % D; best gap with a tolerance margin |
| Throat | straight cylinder from the bed to z 12.6 (1.0 above the prop), uncut from z 7.6 (4.0 below the prop) up | prop plane stays in the parallel part with coning and seat tolerance |
| Lip | inner quarter-round bellmouth, radius 2.50 mm (4.9 % D), z 12.6 to 15.1 | lip radius is the parameter with the steadiest gain in every source |
| Nose | flat 0.3 mm then radius 0.5 mm; outer edge at r 29.5 (guard OD 59.0) | |
| Underside | 45 deg chamfer from the nose down to the wall's outside at z 12.1 | prints lip-up with no supports |
| Top above the prop | 3.5 mm (current 3.4) | same finger coverage above the prop |
| Wall | 0.84 mm (two 0.42 perimeters) | as now |
| Diffuser | none (expansion 1.0) | a diffuser needs a solid skirt; mass cancels gain |
| Cut-outs | 18 diamonds, 45 deg sides, half-diagonal 2.6 mm, between z 2.4 and 7.6, phased onto the spokes as now | vent and lighten only below 4 mm under the prop; openings 5.2 mm, finger-safe (well under the 12 mm test finger) |
| Flange | 1.0 mm outside the wall in the plate layer, as now | |
| Spokes | unchanged (teardrop, 1.2 mm round top into the wash, keel along the core diagonal) | spoke download 0.5 to 2 %; a thinner section is worth under 1 % |
| Mass | 3.35 g per guard, 13.4 g for four (+3.1 g on the aircraft) | [CAD] |
| Predicted endurance change vs current ring | +4.6 % (-1.5 to +11.0 %, P(better) 0.83) | [EST] |
| Predicted thrust at equal power vs open rotor | +5 % (mode); current ring -1.4 % | [EST] |

Tolerance stack at 0.8 mm (radial): throat print error +-0.10 (P1S, after checking the coupon), motor position
+-0.20 (M1.4 screws in 1.8 mm holes), prop radius +-0.15 (moulding; calliper the props), bearing runout 0.05.
Root-sum-square 0.27 mm, worst case 0.50 mm: clearance never below 0.3 mm. At 0.6 mm the worst case is 0.1 mm.

Integration notes for the frame owner (frame.py and params.json were not edited by this study):
- The guard OD grows from 57.0 to 59.0 mm; adjacent guards stay 21.6 mm apart (motor pitch 80.6 mm). Re-run the
  frame.py clearance checks for the 18650 (its end is about 31.9 mm from a motor axis, so 2.4 mm from the new lip).
- Reduce the motor hole slop: 1.8 mm holes allow 0.2 mm of motor shift; 1.55 mm holes (or a printed centring ring
  on the motor base) halve the largest term in the stack.
- The lip ring stiffens the top of the guard; re-run the guard FE (1.44 N/mm at the lip today) with the new section,
  and check that a 1 N finger push does not close a 0.8 mm gap.
- params.json `lip_r` (0.8) and `tip_gap` (1.25) would become 2.5 and 0.8, `ring_l`/`rotor_below_bead` replaced by
  the section above. Do this only after the stand test (section 7) confirms the ranking.

## 7. Test coupons (`cad/frame_b/coupons_aero.py` -> `cad/frame_b/out_aero/`)

`/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd coupons_aero.py` (freecadcmd is not on PATH). Each
coupon is pod + three spokes + keel + guard, built standalone from params.json and the shared section code, with the
stand's hole pattern (3 x 1.8 mm on 6.6 mm at 45 + 120 k deg) and 3.5 mm bore, so it drops onto `stand.py`'s pad
with the same 3 x M1.4 x 4 screws. Keel along -x, over the stand arm. Print flat, pod down, lip up, no supports.

| STL | What it tests | Gap mm | Guard g | Coupon g | Size mm | Hover target on the stand |
|---|---|---|---|---|---|---|
| `A_open.stl` | open rotor, same spokes (reference) | - | 0 | 0.74 | 40 x 46 x 7 | 21.7 g |
| `B_ring.stl` | current v3.1 ring (replica) | 1.25 | 2.57 | 3.31 | 57.0 dia x 15.0 | 24.25 g |
| `C_lipduct.stl` | **recommended lip duct** | 0.80 | 3.35 | 4.09 | 59.0 dia x 15.1 | 25.0 g |
| `D_lip_g125.stl` | optional: C's lip at B's gap | 1.25 | 3.41 | 4.16 | 59.9 dia x 15.1 | 25.1 g |

B replicates the flight ring's section, cut-outs and spokes but not the wire notch and not the frame's webs; the
flight frame itself (cad/frame_b/frame.py) is the check on the true flight part.

STL gate (as in cad/frame_b/frame.py): every STL is a closed solid with no non-manifold edges, one piece, valid BRep, zero
overlap with the prop disk (`out_aero/checks_aero.json`, FAILS = []).

Protocol (adds to MOTOR_TEST.md; same stand, supply 3.70 V, scale, Betaflight motor tab):
1. Before running, check each guarded coupon's gap with the prop on: a 0.6 mm feeler (or drill shank) must pass
   all the way round when turning the prop by hand; a 1.0 mm one must not pass anywhere on C. Note the tightest point.
2. Run order A, B, C, A, B, C (D optional, after), throttle steps 1100 to 1300 plus two rows bracketing the
   target thrust, 5 s holds, 30 s cool-down between steps.
3. Compare electrical power at each coupon's own hover thrust, which includes its mass: A 21.7 g, B 24.25 g,
   C 25.0 g, D 25.1 g (= (97.0 - 10.3 + 4 x guard) / 4). Interpolate with `tools/thrust_test.py`.
4. Decision: if P_C(25.0 g) < P_B(24.25 g) by more than the A-to-A repeat spread, adopt C. D against C splits the
   lip from the gap: if D is no better than B while C is, the gain is the gap, and a plain ring at 0.8 mm (b1,
   0.8 g lighter per aircraft than C) is worth printing and testing before committing. If C does not beat B, keep the
   ring and move the effort to guard mass (lattice skirt, e1).
5. The scale reads rotor plus guard thrust (the guard is on the weighed side), which is what the aircraft feels.

## 8. Open items

- No measured geometry for the Gemfan 2015; the BEMT hover power carries +-20 %. A photo scan (PropellerScanner
  method, as UIUC) would tighten it.
- Ducted CFD is not validated; a blade-resolved or actuator-line model with the gap would be needed to replace the
  stand test, which is cheaper.
- Lattice skirt (e2): needs the frame FE before it is drawn.
- The open-rotor CFD tip recirculation (outer 15 % of span) is unexplained; candidates are the 1 mm disk thickness
  on a 0.4 to 0.6 mm grid and the steady treatment of the tip vortex.
- `sim/duct_cfd/.venv` (about 390 MB) can be deleted after the study.
- `sim/duct_cfd/cases_v4` holds about 1.7 GB of case data; the scores are reproducible from the scripts.
- DEPLOY_CORE.md no longer cites the withdrawn CFD (revised 2026-11-19).
- The motor/ESC efficiency at hover is not measured; the stand test gives it directly (shaft power is not needed for
  the ranking, only electrical power at each coupon's own hover thrust).
