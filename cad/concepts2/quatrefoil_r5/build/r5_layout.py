# Quatrefoil r5: copy of quatrefoil_r3/build/r3_layout.py, unchanged.
# PURSUIT-1 Quatrefoil r3: packaging table. mm; x forward, y left, z up, bed z = 0.
# Every carrier value comes from hardware/carrier/design.py through CARRIER and POSTS, so a changed board only needs a rerun.
import math, importlib.util, hashlib, os
ROOT = '/Users/paing/Documents/pursuit_drone/'
DESIGN = ROOT + 'hardware/carrier/design.py'
_s = importlib.util.spec_from_file_location('carrier_design', DESIGN); D = importlib.util.module_from_spec(_s); _s.loader.exec_module(D)
RELEASE = ROOT + ('hardware/carrier/release_20261123d' if os.path.isdir(ROOT + 'hardware/carrier/release_20261123d') else 'hardware/carrier/release_20261123c')
STEP_FILE = RELEASE + '/layout/carrier.step'
S = 114.0 / 2 / math.sqrt(2)
MOTORS = [(S, S, 45.0), (-S, S, 135.0), (-S, -S, 225.0), (S, -S, 315.0)]
RP, RI, RL, Z1, ZTOP, ZPROP, RW, FLARE = 25.4, 26.25, 2.5, 12.6, 15.1, 11.6, 27.05, 1.95
ZF0, ZF1, SKIN, RS = 12.75, 14.7, 0.76, 29.4
WT = 0.77                             # outer wall (r2 had 0.84)
XN, XT = 74.25, -83.2                 # the approved plan outline: wall on the centreline at nose and tail, frozen
# --- carrier interface. Board X = frame x, board Y = frame -y; dx, dy move the whole interface
CARRIER = dict(dx=0.0, dy=2.0, z_under=2.5, t=0.8, outline=[(p[0], p[1]) for p in D.OUTLINE], slots=dict(D.SLOTS), holes=dict(D.HOLES),
               placed={k: (v[1], v[2]) for k, v in D.PLACED.items()}, power_h=6.1, xiao_h=16.0, plug_h=2.9,
               hash=hashlib.md5(open(DESIGN, 'rb').read()).hexdigest()[:10], released=os.path.isdir(RELEASE))
POSTS = [tuple(v) for v in D.SLOTS.values()] + [tuple(D.HOLES[k][:2]) for k in ('H5', 'H6')]
def b2f(X, Y): return (X + CARRIER['dx'], -Y + CARRIER['dy'])
ZCU = CARRIER['z_under']; ZCT = ZCU + CARRIER['t']
ZM0, ZM1 = ZCT, ZCT + 5.5             # Matrix (est height)
ZP0, ZP1 = ZM1 + 3.0, ZM1 + 13.0      # packs with 0.5 foam each side
PW, PACK_L = 9.45, 65.0
XD = -10.4                             # divider between the packs, set for zero pitch moment (r3_cg.py)
XF, XR = XD + 66.2, XD - 66.2         # bay ends
XCAM, CAM_Y, ZCAM, PIVOT = 59.8, 7.0, 11.6, 9.0     # camera board back, axis, pivot ahead of the board back
TOF_X, TOF_Y, TOF_Z = 71.25, -10.2, 8.4             # range PCB back face, centre; landscape 20 (y) x 15 (z)
MAI = dict(x=11.5, y0=22.0, y1=58.0, z0=0.2, pcb=(1.7, 2.9), z1=5.9)         # MaixCAM in the +y arm, low in the floor window, long axis on y
FLOW = dict(x0=17.0, x1=53.0, hw=6.5, z0=0.85, z1=5.85, lens=35.0)
WIRE = ((10.5, 24.95, 21.5), (-7.5, 50.3, 21.5))    # 31 mm element of the stock U.FL antenna, diagonal across the arm crest
WIRE_R = 0.57
RANGE_PADS = {k: tuple(D.WIRE_PADS[k][1:3]) for k in ('WP11', 'WP12', 'WP13', 'WP14')}     # the one table for the range-lead pads (board X, Y)
RING_Y, RING_Z = -9.4, 7.6                          # range lead runs here, through printed rings
RING_X = (19.0, 35.0, 51.0, 63.2)
PLUG_PAST, BEND_MIN = 2.5, 3.0                      # mated SH plug past the socket mouth (est); lead-bend room wanted behind it
MOUTH_Y = 54.88                                     # socket mouth, board Y (release STEP)
def fy(Y): return -Y + CARRIER['dy']
def range_path():
    Yf = max(v[1] for v in RANGE_PADS.values()); Xp = RANGE_PADS['WP14'][0]; a = b2f(Xp, Yf)
    return [(a[0], a[1], ZCT + 0.6), (a[0] + 0.1, a[1], ZCT + 2.2), (16.2, -14.2, RING_Z), (RING_X[0] - 1.4, RING_Y, RING_Z), (RING_X[0], RING_Y, RING_Z), (RING_X[-1], RING_Y, RING_Z), (70.0, TOF_Y, TOF_Z), (TOF_X - 0.05, TOF_Y, TOF_Z)]
