"""Matrix turned on the release f carrier, plan view. Carrier frame: X nose, Y tail-side (KiCad sense, Y down when drawn), so a viewer from above sees Y down.
The Matrix photo is also seen from above, with y up: photo (x, y) -> carrier (x, -y) before turning. arrow_deg: arrow direction in carrier axes."""
import json, math, sys
from shapely.geometry import Polygon, Point, box
from shapely import affinity
J = json.load(open('studies/rev_f/matrix_outline.json'))
# features, photo mm: name -> (x, y), underside sockets as boxes (x0,y0,x1,y1) in the TOP view: the bottom photo is mirrored, so ESC1 and ESC2, left there, are right here
PT = dict(BATm=(-4.4, -8.15), BATp=(-4.4, -10.45), V5=(-2.95, -16.3), G5=(2.8, -16.3), RX2=(2.8, 16.5), TX2=(1.7, 15.5), ANT=(3.8, 14.4))
SK = dict(ESC3=(-15.1, -5.2, -9.2, -1.7), ESC4=(-15.1, 1.7, -9.2, 5.2), ESC1=(9.2, -5.2, 15.1, -1.7), ESC2=(9.2, 1.7, 15.1, 5.2), USB=(-3.1, -15.1, 3.1, -11.9))
def T(p, arrow_deg, cx=0.0, cy=0.0):
    x, y = p[0], -p[1]                       # photo to carrier axes: arrow (0,+1) becomes (0,-1)
    a = math.radians(arrow_deg + 90)         # turn so that (0,-1) points at arrow_deg (measured +X toward +Y)
    return (x * math.cos(a) - y * math.sin(a) + cx, x * math.sin(a) + y * math.cos(a) + cy)
def place(arrow_deg, cx=0, cy=0):
    o = Polygon([T(p, arrow_deg, cx, cy) for p in J['outline']]).buffer(0)
    s = {k: Polygon([T(q, arrow_deg, cx, cy) for q in ((b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3]))]) for k, b in SK.items()}
    return o, s, {k: T(p, arrow_deg, cx, cy) for k, p in PT.items()}, [T(p, arrow_deg, cx, cy) for p in J['holes']]
if __name__ == '__main__':
    for arrow in (225, 45, 135, 315):
        for cy in (0, -1, -2):
            o, s, f, h = place(arrow, 0, cy)
            notch = min(y for y in [i * 0.05 for i in range(0, 500)] if not o.contains(Point(0, y)))
            print(arrow, cy, 'holes', [(round(x, 1), round(y, 1)) for x, y in h], 'BAT- (%.1f,%.1f) BAT+ (%.1f,%.1f)' % (*f['BATm'], *f['BATp']), '5V (%.1f,%.1f)' % f['V5'], 'ANT (%.1f,%.1f)' % f['ANT'], 'notch Y %.2f' % notch, 'maxY outline %.2f' % o.bounds[3], 'sockets maxY', {k: round(v.bounds[3], 1) for k, v in s.items()})
