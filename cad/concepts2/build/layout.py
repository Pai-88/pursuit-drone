# PURSUIT-1 exterior designs, second round: packaging table and planforms. mm; x forward, y left, z up, bed z = 0.
# The carrier interface is one table (CARRIER) so a changed board outline only needs a rerun.
import json, math
from shapely.geometry import Point, Polygon, box, MultiPoint
from shapely.ops import unary_union
S = 114.0 / 2 / math.sqrt(2)
MOTORS = [(S, S), (-S, S), (-S, -S), (S, -S)]
RP, GAP, RI, RL, Z1, ZTOP, ZPROP = 25.4, 0.85, 26.25, 2.5, 12.6, 15.1, 11.6
RW, FLARE = 27.05, 1.95           # outer duct wall radius, rim flare beyond it (lip nose at 29.55)
SKIN, FLOOR = 0.8, 0.8
# --- carrier, PCB_SPEC_2026-11-22 section 4. Board X = frame x, board Y = frame -y. dx, dy move the whole interface.
CARRIER = dict(dx=0.0, dy=0.0, z_under=2.3, t=0.8,
    outline=[(-15,-15),(-10.5,-15),(-10.5,10.5),(10.5,10.5),(10.5,-15),(15,-15),(15,27),(12,30),(12,49.6),(14.4,49.6),(14.4,56.5),(-14.4,56.5),(-14.4,49.6),(-12,49.6),(-12,30),(-15,27)],
    posts=[(-12.75,-12.75),(12.75,-12.75),(-12.75,12.75),(12.75,12.75),(-10.2,48.6),(10.2,48.6)])
def b2f(X, Y): return (X + CARRIER['dx'], -Y + CARRIER['dy'])
ZCT = CARRIER['z_under'] + CARRIER['t']       # carrier top 3.1
ZM0, ZM1 = ZCT, ZCT + 5.5                     # Matrix (est height)
ZXIAO = ZCT + 16.0                            # 19.1
ZP0, ZP1 = ZM1 + 3.0, ZM1 + 3.0 + 10.0        # packs with 0.5 foam each side: 11.6 to 21.6
PW = 9.45                                     # pack half width with clearance
XD = -11.6                                    # divider between the packs
XF = XD + 66.2; XR = XD - 66.2                # bay ends 53.5, -78.9
XCAM = 59.0                                   # camera board back: its corner clears the front lip (r 29.95)
CAM_Y, TOF_Y = 7.0, -7.95                       # camera on +y (offsets the carrier tail on -y), range sensor on -y
XFACE = 76.2                                  # nose face (wall) on the centreline
BARS = [XR + 0.3, -50.0, -29.0, 31.0, 43.0, XF + 0.1]   # pack cradle stations
if __name__ == '__main__':
    print('ZCT', ZCT, 'Matrix', ZM0, ZM1, 'XIAO top', ZXIAO, 'packs', ZP0, ZP1, 'bay', XR, XF, 'cam', XCAM, XCAM + 14.5)
    pts = [b2f(*p) for p in CARRIER['outline']]
    # plan clearance of the board to the duct walls and of the pack to the lip crest
    bd = Polygon(pts)
    for m in MOTORS: print('board to wall', round(bd.distance(Point(m).buffer(RW, 128)), 2), end=' | ')
    print()
    pk = box(XR, -PW, XF, PW)
    print('pack to lip crest r28.75', round(pk.distance(Point(MOTORS[0]).buffer(28.75, 128)), 2), ' to nose r29.55', round(pk.distance(Point(MOTORS[0]).buffer(29.55, 128)), 2))
    print('board y range', min(p[1] for p in pts), max(p[1] for p in pts))
