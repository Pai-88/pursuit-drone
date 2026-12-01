"""PURSUIT-1 canopy CHT: every input with its value, tag and source. make_case.py and the README tables read this file.

Tags: (spec) published, (calc) arithmetic on the values shown, (sim) simulation, (est) estimate.
Hover point: DEPLOY_CORE.md section 3: board power 32.2 W (sim, frame B at 127.8 g; the Quatrefoil hover CFD is within
-1.3 to +3.4 %), avionics 3.6 W (est), 8.7 A at 3.7 V, 4.4 A per pack (calc).
"""
import math

SRC = {
    "DC3": "docs/deploy/DEPLOY_CORE.md section 3 (hover power, current, avionics)",
    "DC2": "docs/deploy/DEPLOY_CORE.md sections 2 and 4 (MaixCAM about 1.6 W at 5 V, 5 V loads)",
    "DC7": "docs/deploy/DEPLOY_CORE.md section 7, step 8 (MaixCAM SoC 80 C or less)",
    "CU": "hardware/carrier/copper_results.md of 30 Nov (release e, md5 54d113cb): hover copper 0.12 W; board 1445.4 mm2, "
          "copper 733.6 mm2 top and 855.1 mm2 bottom (calc), ripple 2.95 A rms per capacitor",
    "PCB": "docs/review/PCB_SPEC_2026-11-22.md section 5 via DEPLOY_CORE section 4 (JFC2410-2200TS 1.88 mOhm cold, "
           "APXF 10 mOhm ESR, 105 C)",
    "EL": "docs/record/notes/electrical.md (3901-L0X 40 mA at 5 V; 1N5817 0.32 V at 0.1 A; XIAO input diode 0.39 V at "
          "0.1 A; SGM6029 93 to 96 %)",
    "HT": "docs/record/notes/heat.md sections 2.1 and 3 (motor 68 mOhm [M1], hover speed, FET range, ESC switching "
          "terms, FC and receiver draw, 5 V regulator efficiency, board copper; part numbers of the ESC FETs are not "
          "published, checked again 29 Nov 2026)",
    "ST5": "ST AN5657 (VL53L5CX thermal guidelines): 216 mW typical at 2.8 / 1.8 V, 430 mW maximum at 3.3 / 3.3 V; ST "
           "community answer 313 mW at 3.3 / 3.3 V. Read from search extracts of those documents, not from the files",
    "E3": "ESP32-S3 ambient rating of the R8 part, -40 to 65 C (85 C with PSRAM ECC), as heat.md quotes the data sheet. "
          "The modem-sleep current table was NOT read: the XIAO load is an estimate (third-party pages give 24 to 28 mA for "
          "the chip alone)",
    "INC": "handbook values (Incropera and DeWitt tables A.1 and A.4) quoted from memory, not checked against the book: "
           "copper 401, silicon 148 W/(m K), air at 300 K",
    "GRB": "Graebner 1995, Thermal conductivity of printed wiring boards, Electronics Cooling, October 1995: glass-epoxy "
           "0.8 W/(m K) in plane, 0.59 through the thickness, copper layers 385 +/- 15; board values kP = 0.8 + 350 f, "
           "kN = 1 / (1.69 (1 - f) + 0.0026 f), f = copper thickness fraction, within 10 % of measurement",
    "PL": "heat.md sources [PL1] PLA 0.13 W/(m K), [PL2] printed PLA 0.18 to 0.20 W/(m K) and cp, [BP] Bambu PLA Basic "
          "TDS (density, HDT 54 C at 1.8 MPa, 57 C at 0.45 MPa, Tg 60 C), [PL3] emissivity about 0.92",
    "DRK": "Drake et al. 2014, J. Power Sources 252, 298 (wound cells, 0.20 across and about 30 W/(m K) along), quoted "
           "from memory, not checked",
    "CFD": "sim/aero_campaign/quatrefoil_r3_v_hover_m1, iteration 1500 (docs/record/notes/cfd.md section 6, "
           "superseded 29 Nov 2026 and being redone)",
}

# ---------------------------------------------------------------- hover operating point
V_CELL = 3.7                      # V (calc basis of DEPLOY_CORE 8.7 A)
P_BOARD = 32.2                    # W (sim) DC3
P_AVIONICS = 3.6                  # W (est) DC3
P_DRIVE = (P_BOARD - P_AVIONICS) / 4        # 7.15 W per motor drive (calc)
I_PACK = 4.35                     # A per pack (calc) DC3, CU
KV = 18000.0                      # rpm/V (spec) [M1]
RPM = 25500.0 * math.sqrt(30.4 / 27.55)     # hover speed, heat.md nominal at 27.55 gf scaled to 30.4 gf (calc, est)
R_MOTOR = 0.068                   # ohm lead to lead (spec) [M1]
RDS25 = 0.012                     # ohm per conducting FET at 25 C (est, range 0.006 to 0.025) HT
TJ_EVAL = 90.0                    # C, FET temperature for R_ds(on) (est; check against the result)
R_CONTACT = 0.005                 # ohm per mated motor plug contact (est, range 0.002 to 0.020; route A decides)
F_PWM, T_SW, T_DEAD = 96e3, 25e-9, 30e-9    # Hz, s, s (spec 96 kHz [BG]; est times) HT


def esc_point():
    rds = RDS25 * (1 + 0.004 * (TJ_EVAL - 25))
    E = RPM / KV
    rl = R_MOTOR + 2 * rds + 2 * R_CONTACT
    psw = 0.06
    I = (-E + math.sqrt(E * E + 4 * rl * (P_DRIVE - psw))) / (2 * rl)
    p_cond = I * I * 2 * rds
    p_sw = V_CELL * I * F_PWM * T_SW + 2 * 0.7 * I * T_DEAD * F_PWM + 2 * 5e-9 * V_CELL * F_PWM
    p_con = I * I * 2 * R_CONTACT
    return {"I_w": I, "E": E, "rds_hot": rds, "p_cond": p_cond, "p_sw": p_sw, "p_esc": p_cond + p_sw, "p_contact": p_con}


ESC = esc_point()
# 5 V rail at the Matrix regulator
P_XIAO_CHIP = 0.165               # W, ESP32-S3R8 at 160 MHz, Wi-Fi off, with PSRAM, about 50 mA at 3.3 V (est from E3)
P_RANGE = 0.31                    # W at the range module (spec, ST5, 3.3 V rails, continuous)
P_BUCK = (1 / 0.94 - 1) * (P_XIAO_CHIP + P_RANGE)     # XIAO 3V3 buck loss (calc, EL)
I_XIAO = (P_XIAO_CHIP + P_RANGE + P_BUCK) / 4.5        # A at the XIAO's VIN (calc)
P_XIAO_DIODE = 0.39 * I_XIAO      # W, XIAO input diode (calc, EL)
P_MAIX = 1.6                      # W at 5 V (est) DC2
P_FLOW = 0.20                     # W, 40 mA at 5 V (spec, EL)
I_CAM = P_MAIX / 4.6              # A (calc)
P_D1 = 0.32 * I_XIAO              # W, B5817W at about 0.1 A (calc, EL)
P_D2 = 0.35 * I_CAM               # W, DSL34 at about 0.35 A, 0.35 V (est)
P_D2 = 0.0                        # release e: the MaixCAM feed is an ideal diode, loss in "path"
P_5V_OUT = P_XIAO_CHIP + P_RANGE + P_BUCK + P_XIAO_DIODE + P_D1 + P_MAIX + P_D2 + P_FLOW
ETA_5V = 0.88                     # Matrix 5 V regulator (est) HT
P_5V_LOSS = P_5V_OUT * (1 / ETA_5V - 1)
P_FC = 0.55                       # W, STM32G473, ELRS receiver, OSD, 3.3 V regulator (est) HT
P_MX_COPPER = (2 * I_PACK) ** 2 * 0.002     # W, Matrix copper 2 mOhm (est) HT

# ---------------------------------------------------------------- heat loads: region -> {source box: (W, tag, note)}
LOADS = {
    "matrix": {
        **{f"esc{i + 1}": (ESC["p_esc"] + ESC["p_contact"], "calc on est",
                           "ESC stage %.2f W (I_w %.2f A, 2 x %.1f mOhm hot, switching %.3f W) + motor plug contacts "
                           "%.2f W" % (ESC["p_esc"], ESC["I_w"], ESC["rds_hot"] * 1e3, ESC["p_sw"], ESC["p_contact"]))
           for i in range(4)},
        "core": (P_FC + P_5V_LOSS + P_MX_COPPER, "est",
                 "FC and receiver %.2f + 5 V regulator %.2f + copper %.2f W, spread over the board"
                 % (P_FC, P_5V_LOSS, P_MX_COPPER)),
    },
    "carrier": {
        **{c: (2.95 ** 2 * 0.010, "calc", "ripple 2.95 A rms x 10 mOhm ESR (CU, PCB)") for c in ("C1", "C2", "C3", "C4")},
        **{f: (I_PACK ** 2 * 0.00188, "calc", "4.35 A x 1.88 mOhm cold (PCB)") for f in ("F1", "F2")},
        "D1": (P_D1, "calc", "B5817W at %.2f A" % I_XIAO),
        "path": (0.12 + 0.010, "calc", "battery path copper 0.12 W (release e copper_results.md hover row) and the MaixCAM "
                 "ideal diode, AO3401A and 7.4 mOhm feed at 0.35 A, about 0.01 W (est)"),
    },
    "xiao": {"chip": (P_XIAO_CHIP + P_BUCK + P_XIAO_DIODE, "est",
                      "ESP32-S3 %.3f + buck %.3f + input diode %.3f W" % (P_XIAO_CHIP, P_BUCK, P_XIAO_DIODE))},
    "soc": {"sg2002": (1.10, "est", "share of the MaixCAM's 1.6 W in the SoC")},
    "maixcam": {"board": (0.30, "est", "share of the MaixCAM's 1.6 W in regulators and the rest of the board")},
    "camera": {"sensor": (0.20, "est", "share of the MaixCAM's 1.6 W in the GC4653 module")},
    "sensors": {"flow": (P_FLOW, "spec", "3901-L0X 40 mA at 5 V (EL)"),
                "range": (P_RANGE, "spec", "VL53L5CX continuous, 3.3 V rails (ST5)")},
    "packs": {"front": (I_PACK ** 2 * 0.010, "est", "4.35 A x 10 mOhm (pack resistance not published)"),
              "rear": (I_PACK ** 2 * 0.010, "est", "4.35 A x 10 mOhm (pack resistance not published)")},
}

# ---------------------------------------------------------------- materials (SI); kappa (x y z) in frame axes
K_CU = 385.0                      # W/(m K), PCB copper layers (GRB); pure copper 401 at 300 K (INC)


def pcb(t_mm, cu_frac):
    """Board conductivity from Graebner's fits (GRB): copper layers of 35 um with the given plane fractions (calc).
    The model uses the in-plane value in every direction. Through the 0.8 to 1.2 mm boards the true value (kz_true)
    gives 6e-4 to 8e-4 m2 K/W to mid-plane, 1 to 3 % of an air film of 10 to 30 W/(m2 K) (calc), but it is not small
    under the battery-lead pads: make_case.py --linklayer 1 puts half the thickness at kz_true there. The orthotropic
    form (constAnIso) diverges in the coupled model (RESULTS.md section 4)."""
    f = 0.035 * sum(cu_frac) / t_mm
    kin = 0.8 + 350.0 * f
    kz = 1.0 / (1.69 * (1 - f) + 0.0026 * f)
    rho = 8933 * f + 1850 * (1 - f)
    cp = (385 * 8933 * f + 1100 * 1850 * (1 - f)) / rho
    return {"kappa": round(kin, 2), "kz_true": round(kz, 3), "rho": round(rho), "Cp": round(cp)}


MATERIALS = {
    "shell": {"kappa": 0.16, "rho": 1240, "Cp": 1250, "tag": "spec", "src": "PL", "note": "PLA, 0.13 to 0.20"},
    "matrix": dict(pcb(1.0, [0.7, 0.7, 0.7, 0.7]), tag="calc on est", src="GRB",
                   note="4 layers 1 oz, 70 % copper per layer (est), 1.0 mm (est)"),
    "carrier": dict(pcb(0.8, [733.6 / 1445.4, 855.1 / 1445.4]), tag="calc", src="GRB, CU",
                    note="2 layers 1 oz, copper 50 % top, 60 % bottom (calc from the layout), 0.8 mm; the four "
                         "capacitor cans take the same properties (est)"),
    "xiao": dict(pcb(1.0, [0.7, 0.7, 0.7, 0.7]), tag="calc on est", src="GRB",
                 note="as the Matrix (est); shield and USB blocks too"),
    "maixcam": dict(pcb(1.2, [0.7, 0.7, 0.7, 0.7]), tag="calc on est", src="GRB", note="1.2 mm (CAD), layers est"),
    "soc": {"kappa": 148.0, "rho": 2330, "Cp": 712, "tag": "spec", "src": "INC", "note": "silicon at 300 K"},
    "camera": {"kappa": 1.0, "rho": 1500, "Cp": 1100, "tag": "est", "src": "", "note": "board, lens holder and lens"},
    "links": {"kappa": 5.0, "rho": 4000, "Cp": 500, "tag": "calc on est", "src": "INC",
              "note": "two 20 AWG battery leads at the 10 mm hard rule, 0.0203 W/K each (calc), as blocks of 0.015 to 0.032 W/K; the 14 "
                      "header pins in their sockets, 0.050 W/K (calc), as two blocks of 0.042 W/K (low)"},
    "packs": {"kappa": 25.0, "kz_true": 0.8, "rho": 1940, "Cp": 1000, "tag": "est", "src": "DRK",
              "note": "pouch lump, along-layer value used in every direction (across the layers 0.8, est: the 9 mm "
                      "stack then adds about 0.2 K at 0.19 W, calc); density from 21 g in 9 x 18.5 x 65 mm (calc)"},
    "sensors": dict(pcb(1.0, [0.5, 0.5]), tag="calc on est", src="GRB", note="2-layer boards (est)"),
    "trapped": {"kappa": 0.0263, "rho": 1.16, "Cp": 1007, "tag": "spec", "src": "INC",
                "note": "air pockets the mesh closes off, as still air"},
}
BOARD_T = {"matrix": 1.0e-3, "carrier": 0.8e-3, "xiao": 1.0e-3, "maixcam": 1.2e-3}      # m, as modelled
AIR = {"mu": 1.846e-5, "Pr": 0.707, "Cp": 1007.0, "W": 28.97, "src": "INC"}
EMISSIVITY = {"shell": 0.92, "packs": 0.9, "default": 0.9}      # PLA (PL); boards with solder mask, packs (est)

# ---------------------------------------------------------------- contact layers on solid-solid faces (one side)
CONTACT = {   # (thickness m, kappa W/(m K), note); applied on the named region's side of any interface with 'shell'
    "packs": (0.5e-3, 0.04, "0.5 mm foam pad (est)"),
    "camera": (0.5e-3, 0.05, "0.5 mm foam tape to the adapter (est)"),
    "default": (0.05e-3, 0.0263, "board on PLA: 0.05 mm air gap (est)"),
    "soc": (0.3e-3, 3.0, "BGA balls and underfill (est)"),
}

# ---------------------------------------------------------------- limits for the peak table
LIMITS = {
    "matrix": (80.0, "BetaFPV lists -10 to 80 C for the Matrix 5IN1 and the Air 4IN1 (search extracts); the 4IN1 page gives "
               "none. 85 C is the STM32G473 ambient rating (suffix 6, heat.md [ST]), a chip rating, not a board rating"),
    "carrier": (105.0, "APXF capacitor rating, 105 C (PCB)"),
    "xiao": (65.0, "ESP32-S3R8 ambient rating without PSRAM ECC (E3)"),
    "soc": (70.0, "SG2002 temperature range 0 to 70 C (milkv.io SG2002 page; ambient or junction not stated); DEPLOY_CORE "
            "step 8 gate 80 C"),
    "maixcam": (70.0, "as the SoC"),
    "camera": (60.0, "GC4653 rating not found; 60 C (est)"),
    "sensors": (85.0, "VL53L5CX operating range -30 to 85 C (data sheet range as a search extract quotes it; AN5657 uses 70 C"
                " in its thermal sums); 3901-L0X rating not found"),
    "packs": (60.0, "Li-ion discharge upper limit used in thermal.md (spec of the P30B; GNB not published)"),
    "shell": (54.0, "PLA Basic heat deflection 54 C at 1.8 MPa, 57 C at 0.45 MPa (Bambu TDS as heat.md quotes it)"),
    "links": (105.0, "carrier pads"),
}

# ---------------------------------------------------------------- flow from the hover CFD
# parent: quatrefoil_r3_gm_hover_trim, iteration 673, rotorDisk 37,500 rpm, total vertical force 1.2893 N (sim); target
# 1.2592 N at 128.40 g (the case's own note). Velocity taken as force^0.5 (momentum theory, calc), which is also the
# rpm ratio 37,060 / 37,500 = 0.9883 of the trim2 verification.
F_CFD, F_NOW = 1.2893, 1.2592
U_SCALE = math.sqrt(F_NOW / F_CFD)
H_DUCT = 60.0   # W/(m2 K), duct film coefficient. The running verification case quatrefoil_r3_gm_hover_trim2 (37,060 rpm,
                # film monitor at iteration 450) gives 62.3, 57.6, 63.0, 54.3 for ducts 1 to 4, mean 59.3 (sim); the
                # superseded hover gave 55.7 to 63.9 (sim). The trim case stopped at iteration 671, before its film
                # monitor (iteration 1000) started, so it has none.


def total():
    return sum(v[0] for d in LOADS.values() for v in d.values())


if __name__ == "__main__":
    print("ESC point", {k: round(v, 4) for k, v in ESC.items()})
    for r, d in LOADS.items():
        print(r, round(sum(v[0] for v in d.values()), 3), {k: round(v[0], 3) for k, v in d.items()})
    print("total W", round(total(), 3), "5V out", round(P_5V_OUT, 3), "U scale", round(U_SCALE, 4))
    for k, m in MATERIALS.items():
        print(k, m["kappa"], m["rho"], m["Cp"])
