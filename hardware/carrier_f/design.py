"""PURSUIT-1 carrier board, rev F: parts, nets and placement.

The single source for gen_sch.py, gen_pcb.py and the checks. Geometry follows docs/review/PCB_SPEC_2026-11-22.md.
Origin kept from release e (the Matrix centre is now at MATRIX, release f), +X to the nose, +Y to the board's plug end, frame -y (KiCad's Y sense), millimetres.
"""

TITLE = "Carrier board"
PROJECT = "PURSUIT-1"
REV = "F"
DATE = "2026-12-01"
DRAWN = "Paing Hein Htet"
STATUS = "Design release, not manufactured"

# value, footprint, LCSC, maker, MPN, western maker, western MPN, western distributors, note on the alternative
BOM = {
    "CAP": ("330uF 6.3V", "CP_Elec_6.3x5.8_Tight", "C133476", "Chemi-Con", "APXF6R3ARA331MF61G",
            "Chemi-Con", "APXF6R3ARA331MF61G", "Mouser 661-APXF6R3RA331MF61",
            "Same part. Same F61 land as the 220 uF APXF6R3ARA221MF61G, C2161568, which is the fallback"),
    "FUSE": ("20A 2410", "Fuse_2410", "C39833125", "JDT", "JFC2410-2200TS",
             "Bel Fuse", "0ACA-9200-TE", "Mouser 530-0ACA-9200-TE; DigiKey 5923-0ACA-9200-TECT-ND",
             "Primary is LCSC-only. Same 2410 case, 20 A, 500 A at 72 V. 2.3 mOhm, 210 A2s against 1.88 mOhm, 394 A2s"),
    "SOCKET": ("1x7 2.54mm SMD", "PinSocket_1x07_SMD_Stagger", "C55218898", "SHOU HAN", "PM2.54-1x7PLT-H8.5-R",
               "Samtec", "SSM-107-L-SV", "Mouser 200-SSM107LSV; DigiKey 612-SSM-107-L-SV-ND",
               "Primary is LCSC-only. 7.37 mm tall against 8.5 mm. Samtec land pattern not confirmed against these pads"),
    "SH4": ("SH 4P", "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", "C51940130", "XYECONN", "XY-SM04B-SRSS-TB",
            "JST", "SM04B-SRSS-TB(LF)(SN)", "Mouser 306-SM04BSRSSTBLFSN; DigiKey 455-SM04B-SRSS-TBCT-ND",
            "Primary is LCSC-only. The footprint is JST's own land pattern"),
    "D1": ("B5817W", "D_SOD-123", "C7420328", "hongjiacheng", "B5817W",
           "MCC", "B5817W-TP", "Mouser 833-B5817W-TP", "Same SOD-123, 1 A 20 V"),
    "PFET": ("AO3401A", "SOT-23_Tight", "C15127", "Alpha & Omega", "AO3401A",
             "Alpha & Omega", "AO3401A", "DigiKey 785-1001-1-ND", "Same part, SOT-23, 30 V P-channel"),
    "PNP": ("MMBT3906", "SOT-23_Tight", "C7420354", "hongjiacheng", "MMBT3906",
            "onsemi", "MMBT3906LT1G", "Mouser 863-MMBT3906LT1G", "Same SOT-23, pin 1 base, 2 emitter, 3 collector"),
    # 680 ohm and 3.3k, not 10k and 47k: the gate has to follow the ground bounce at 24 A (circuit c13)
    "R680": ("680", "R_0402_1005Metric", "C25130", "UNI-ROYAL", "0402WGF6800TCE",
             "YAGEO", "RC0402FR-07680RL", "Mouser 603-RC0402FR-07680RL", "Same 0402 1 %. 26 mW of 62.5 mW"),
    "R3K3": ("3.3k", "R_0402_1005Metric", "C25890", "UNI-ROYAL", "0402WGF3301TCE",
             "YAGEO", "RC0402FR-073K3L", "Mouser 603-RC0402FR-073K3L", "Same 0402 1 %"),
    "R1K": ("1k", "R_0603_1608Metric", "C21190", "UNI-ROYAL", "0603WAF1001T5E",
            "YAGEO", "RC0603FR-071KL", "Mouser 603-RC0603FR-071KL", "Same 0603 1 %"),
    "C220P": ("220pF 50V", "C_0603_1608Metric", "C1603", "Samsung", "CL10B221KB8NNNC",
              "Samsung", "CL10B221KB8NNNC", "Mouser 187-CL10B221KB8NNNC", "Same part, X7R 0603"),
    "R2K": ("2k", "R_0603_1608Metric", "C22975", "UNI-ROYAL", "0603WAF2001T5E",
            "YAGEO", "RC0603FR-072KL", "Mouser 603-RC0603FR-072KL", "Same 0603 1 %"),
}

# ref: (BOM key or None, x, y, rotation, {pin: net})
PLACED = {
    "C1": ("CAP", -4.72, 20.45, 180, {"1": "VBAT", "2": "GND"}),
    "C2": ("CAP", 4.72, 20.45, 0, {"1": "VBAT", "2": "GND"}),
    "C3": ("CAP", -4.72, 27.45, 180, {"1": "VBAT", "2": "GND"}),
    "C4": ("CAP", 4.72, 27.45, 0, {"1": "VBAT", "2": "GND"}),
    "F1": ("FUSE", -11.00, 22.50, 270, {"1": "PACK1", "2": "VBAT"}),
    "F2": ("FUSE", 11.00, 22.50, 270, {"1": "PACK2", "2": "VBAT"}),
    # X1 is the 5V column of the XIAO, X2 the D0 to D6 column. Pin 1 of X2 is at Y 48.02, pin 1 of X1 at Y 32.78.
    # Against the spec: this group is 0.8 mm toward +Y so that a 6.8 mm capacitor plate clears C1 and the socket;
    # D1 and D2 are turned so that each cathode faces its load on the X1 side.
    "X1": ("SOCKET", -7.62, 40.40, 180, {"1": "", "2": "XIAO_TX_CAM", "3": "XIAO_RX_CAM", "4": "SDA",
                                         "5": "3V3", "6": "GND", "7": "5V_XIAO"}),
    "X2": ("SOCKET", 7.62, 40.40, 0, {"1": "", "2": "XIAO_RX_FLOW", "3": "", "4": "XIAO_TX_FC",
                                      "5": "XIAO_RX_FC", "6": "SCL", "7": ""}),
    # every plug: pin 1 ground, pin 2 its supply, then signals
    # 8.0 mm pitch, so 7.0 mm SH plugs with protrusions sit side by side with 1.0 mm between them
    "J6": ("SH4", -8.00, 52.40, 0, {"1": "GND", "2": "5V_CAM", "3": "CAM_RX", "4": "CAM_TX", "MP": ""}),
    "J5": ("SH4", 0.00, 52.40, 0, {"1": "GND", "2": "5V_FLOW", "3": "FLOW_TX", "4": "", "MP": ""}),
    "J3": ("SH4", 8.00, 52.40, 0, {"1": "GND", "2": "J3_P2", "3": "FC_TX", "4": "FC_RX", "MP": ""}),
    "R5": ("R1K", -2.60, 35.40, 0, {"1": "XIAO_TX_CAM", "2": "CAM_RX"}),
    "R6": ("R1K", -2.60, 37.95, 0, {"1": "XIAO_RX_CAM", "2": "CAM_TX"}),
    "R9": ("R2K", -2.60, 40.50, 180, {"1": "3V3", "2": "SDA"}),
    # MaixCAM feed, ideal diode: Q10 at the end of the 5 V strip; Q11, Q12, R10, R11 in the band between the cans and the 1k row
    "Q10": ("PFET", -9.95, 29.35, 90, {"1": "CAM_G", "2": "5V_CAM", "3": "5V_F4"}),
    "Q11": ("PNP", 1.05, 33.06, 180, {"1": "CAM_B", "2": "5V_IN", "3": "CAM_B"}),
    "Q12": ("PNP", -1.50, 33.06, 180, {"1": "CAM_B", "2": "5V_CAM", "3": "CAM_G"}),
    "R10": ("R680", 4.10, 33.06, 90, {"1": "CAM_B", "2": "GND"}),
    "R11": ("R3K3", -3.75, 33.06, 270, {"1": "CAM_G", "2": "GND"}),
    "D1": ("D1", -2.20, 46.80, 0, {"1": "5V_XIAO", "2": "5V_F3"}),
    "R8": ("R2K", 2.60, 35.40, 180, {"1": "SCL", "2": "3V3"}),
    "R1": ("R1K", 2.60, 37.95, 0, {"1": "FC_TX", "2": "XIAO_RX_FC"}),
    "R2": ("R1K", 2.60, 40.50, 0, {"1": "FC_RX", "2": "XIAO_TX_FC"}),
    "R7": ("R1K", 2.60, 45.60, 180, {"1": "XIAO_RX_FLOW", "2": "FLOW_TX"}),
    # 220 pF on the XIAO's FC receive line: with R1 it filters the UART ground bounce at real current
    "C5": ("C220P", 3.75, 43.00, 270, {"1": "XIAO_RX_FC", "2": "GND"}),
}

# Bridged 0603 sites, not fitted in rev A: cut the bridge and fit a 2 A fuse to isolate a branch.
TIES = {
    "F3": (-2.60, 45.20, 0, {"1": "5V_IN", "2": "5V_F3"}),
    "F4": (-11.60, 27.50, 0, {"1": "5V_IN", "2": "5V_F4"}),      # the MaixCAM branch, ahead of Q10, 0.7 mm bridge
    "F5": (0.62, 45.75, 270, {"1": "5V_IN", "2": "5V_FLOW"}),   # pad 1 toward -Y, on the 5 V via in the centre channel
}

TIE_FP = {"F4": "NetTie_0603_Site_Wide"}      # the others use NetTie_0603_Site

JUMPER = ("JP2", 2.95, 48.25, 0, {"1": "5V_IN", "2": "J3_P2"})

# no unfitted sites in release e
DNP = {}

# ref: (label, x, y, drill, pad, net)
WIRE_PADS = {
    "WP1": ("P1+", -11.0, 15.8, 1.2, 2.2, "PACK1"),
    "WP2": ("P1-", -7.9, 15.8, 1.2, 2.2, "GND"),
    "WP3": ("BAT+", 3.3, 12.2, 1.3, 2.4, "VBAT"),
    "WP4": ("BAT-", -0.9, 12.2, 1.3, 2.4, "GND"),
    "WP5": ("P2-", 7.9, 15.8, 1.2, 2.2, "GND"),
    "WP6": ("P2+", 11.0, 15.8, 1.2, 2.2, "PACK2"),
    "WP7": ("5V_IN", -13.7, 16.3, 0.9, 1.8, "5V_IN"),
    # range sensor, four soldered wires, on the nose side of the board
    "WP11": ("GND", 14.0, 16.15, 0.7, 1.4, "GND"),
    "WP12": ("3V3", 14.0, 18.15, 0.7, 1.4, "3V3"),
    "WP13": ("SDA", 14.0, 20.15, 0.7, 1.4, "SDA"),
    "WP14": ("SCL", 14.0, 22.15, 0.7, 1.4, "SCL"),
}
SQUARE_PADS = {"WP11"}   # the range sensor's ground pad is square, so it reads as pin 1


def wire_fp(ref):
    """Footprint name of a wire pad."""
    w = WIRE_PADS[ref]
    return f"WirePad_H{w[3]}_D{w[4]}" + ("_Square" if ref in SQUARE_PADS else "")

TEST_PADS = {
    "TP1": ("VBAT", -1.5, 24.5), "TP2": ("GND", 1.5, 24.5), "TP3": ("5V_IN", -6.0, 33.5),
    "TP4": ("5V_XIAO", -8.9, 47.0), "TP5": ("5V_CAM", -10.6, 35.6), "TP6": ("3V3", -3.58, 41.2),
    "TP7": ("FC_TX", 6.0, 33.5), "TP8": ("FC_RX", 6.0, 36.0), "TP9": ("CAM_RX", -6.0, 43.5),
    "TP10": ("CAM_TX", -6.0, 46.0), "TP11": ("FLOW_TX", 6.0, 38.5), "TP12": ("SCL", 6.0, 41.0),
    "TP13": ("SDA", 6.0, 43.5),
}

# Non-plated round holes (slots H1 to H4 are drawn on the outline layer)
HOLES = {"H5": (-10.7, 48.2, 1.6), "H6": (10.7, 48.2, 1.6),
         "T1": (-13.6, 19.4, 1.152), "T2": (-13.6, 23.2, 1.152), "T3": (13.6, 24.05, 1.152), "T4": (13.4, 27.1, 1.152)}
SLOTS = {}                          # release f: the fork and its slots are gone, the Matrix stands on its own body posts
# Matrix 1S 4IN1, component side up. Its 25.5 mm hole square stands on its corner relative to its arrow (BetaFPV photos), so the arrow lies
# at 225 deg (from +X toward +Y): toward the tail-left diagonal away from the carrier. Centre, arrow (deg), holes in carrier axes.
MATRIX = dict(centre=(0.0, -3.0), arrow_deg=225.0, holes=[(12.75, 9.75), (12.75, -15.75), (-12.75, 9.75), (-12.75, -15.75)])
SLOT_W, SLOT_L = 1.6, 2.5

# (x, y, corner radius)
OUTLINE = [(-15.0, 13.3, 0.5), (-6.4, 13.3, 0.5), (-6.4, 12.3, 0.5), (-4.3, 10.0, 0.5), (4.3, 10.0, 0.5), (6.4, 12.3, 0.5),
           (6.4, 13.3, 0.5), (15.0, 13.3, 0.5), (15.0, 27.0, 0.5), (12.0, 30.0, 0.5), (12.0, 46.0, 0.5), (12.5, 46.8, 0.5),
           (12.5, 56.8, 0.5), (-12.5, 56.8, 0.5), (-12.5, 46.8, 0.5), (-12.0, 46.0, 0.5), (-12.0, 30.0, 0.5),
           (-15.0, 27.0, 0.5)]

# three top-side fiducials: 1.0 mm copper dot, 2.0 mm mask opening
FIDUCIALS = {"FID1": (10.60, 28.50), "FID2": (-13.75, 25.70), "FID3": (-3.00, 48.48)}

# rear duct walls in plan, for the outline check (frame B, 114 mm wheelbase)
DUCT_CENTRE = 57.0 / 2 ** 0.5
DUCT_WALL_R = 27.09

# rotation added to the KiCad rotation for JLC's own footprint of each part
JLC_ROT = {"SOCKET": 90, "D1": 180, "PFET": 180, "PNP": 180, "R680": 0, "R3K3": 0, "CAP": 0, "FUSE": 0, "SH4": 0, "R1K": 0, "R2K": 0, "C220P": 0}
