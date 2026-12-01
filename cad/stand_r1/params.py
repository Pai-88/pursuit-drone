# PURSUIT-1 thrust stand r1: every dimension, with its source. mm, g. Nothing printed, nothing measured.
# Sources: L = cad/concepts2/quatrefoil_r3/build/r3_layout.py; B = r3_build.py; F = cad/frame_b/params.json; est = my estimate.
import math
D, RP = 50.8, 25.4            # prop diameter, radius (L: RP)
RI, RL, WT, RW = 26.25, 2.5, 0.77, 27.05   # duct inner r, lip r, wall, outer r (L)
Z1, ZTOP, ZPROP = 12.6, 15.1, 11.6         # lip start, lip top, blade plane, z up from the frame underside (L)
SM = 114.0 / 2 / math.sqrt(2)              # motor offset (L)
SPOKE_AZ = (45.0, 165.0, 285.0)            # motor 1 (rear right) spokes, flight plan azimuth: tall, low, low (B hub_units)
SLOT_AZ = 62.2                             # lead slot in the duct wall, z up to 3.6 (B stage_hubs: a + 180 + 17.2)
MOTOR_PCD, MOTOR_HOLE, MOTOR_N = 6.6, 1.8, 3   # (B: r 3.3, hole r 0.9)
POD_T = 1.6                                # pod thickness (B)
BELL_R, BELL_Z1 = 6.75, 10.8               # motor body r, top (r5 README)
M_MOTOR, M_PROP, M_MATRIX = 3.45, 0.5, 3.6 # BOM.csv; prop 0.5 est (docs/record/notes/pid_tuning.md)
AIO, PITCH = 29.5, 25.5                    # Matrix outline (assumed in F, not published), hole pitch (spec)
R_MATRIX = math.hypot(40.31, 42.31)        # motor 1 axis to Matrix centre, 58.44 (L: Matrix 2.0 toward +y)
RHO = 1.24                                 # PLA g/cm3 (F)
# ---- stand, all est (design choices) unless noted
ZY = 156.0            # yoke top face above the foot: prop plane at ZY + ARM_T - ZPROP
ARM_T = 5.0           # coupon arm thickness; flight z 0 to 5
ARM_W = 5.0
ARM_R1 = 52.0         # arm tip boss centre is R_ARM
R_ARM = 47.5          # coupon screw radius (M3)
YK_R0, YK_R1, YK_T = 43.0, 56.0, 5.0       # yoke ring
FIN_T = 8.0
FIN = [(36.0, 0.0), (36.0, 6.0), (70.0, 80.0), (70.0, ZY - YK_T), (52.0, ZY - YK_T), (52.0, 90.0), (15.0, 24.0), (14.0, 0.0)]
BOSS_R = 5.0          # M3 bosses at the fin top
R_YS = (56.5, 66.0)   # yoke to fin screws, M3, radius
M3_CLR, M3_PILOT, M3_NUT_AF, M3_NUT_T = 3.4, 2.5, 5.7, 2.6   # (spec M3 nut 5.5 AF, 2.4 thick, +0.2 est)
FOOT_R, FOOT_T = 36.0, 5.0                 # foot disc; OWNER: scale platform must take 72 mm
COIN_D, COIN_T, COIN_G, COINS = 25.9, 2.03, 7.12, 4   # UK 2p (spec, stand.py)
CUP_ID, CUP_WALL, CUP_TOP = 26.6, 2.4, 23.0
FIN_AZ = tuple(-a for a in SPOKE_AZ)       # stand azimuth: the coupon hangs upside down, so y changes sign
MX_AZ = -76.0         # Matrix direction, stand azimuth (flight 76): beside the lead slot (62.2), clear of the fin at -45
TIE_R = 82.5
SHIELD_T = 3.6        # slot for a 3 mm panel
TETHER_R, TETHER_Z = 61.0, 126.0   # 4 mm hole, one per fin, under the M3 bosses (cone starts at 133)
