# Centre of gravity and mass (calc). Bought masses: cad/frame_b/out/mass_table.json with the swaps in PCB_SPEC section 12;
# the two packs carry the 124.8 g two-pack basis of that section (43.36 g the pair, est). Printed parts come from CAD when given.
from r6_layout import *
PACK_PAIR = 124.80 - (131.69 - (47.0 + 0.9 + 1.16 + 0.294 + 0.9))
from shapely.geometry import Polygon as _P
_o = _P([p[:2] for p in D.OUTLINE]); PCB_G = 2.89 * _o.area / 1445.0; PCB_C = (_o.centroid.x, _o.centroid.y)      # release f outline at the spec's 2.89 g for 1445 mm2
def items(body=None):
    b = body or dict(frame=(22.92, 0.6, 0.0, 9.9), cap=(5.67, XD + 1.0, 0.0, 21.7), tray=(5.54, 2.0, -1.0, 4.5), adapter=(0.32, XCAM + 3.0, CAM_Y, ZCAM),
                     pin=(0.06, XR - 4.0, 0, 12.0), retainer=(0.19, 0, -48.2, 12.0))
    L = [(k, v[0], v[1], v[2], v[3]) for k, v in b.items()]
    C = lambda X, Y: b2f(X, Y)
    L += [('motors', 13.8, 0, 0, 6.2), ('motor screws', 0.36, 0, 0, 1.1), ('props', 2.0, 0, 0, 11.6), ('foam soles', 0.139, 0, 0, -3.0),
          ('Matrix', 3.6, *MC, ZMU + PCB_T / 2), ('board screws, dampers', 0.3, *MC, ZMU + PCB_T), ('2 block screws, M1.4 x 3', 0.06, 0.0, -7.75, 1.0), ('pads', 0.3, XD, 0, ZP0),
          ('pack 1', PACK_PAIR / 2, XD + 33.3, 0, (ZP0 + ZP1) / 2), ('pack 2', PACK_PAIR / 2, XD - 33.3, 0, (ZP0 + ZP1) / 2)]
    L += [('carrier PCB', PCB_G, *C(*PCB_C), ZCU + 0.4), ('4 capacitors', 1.40, *C(0, 23.95), ZCT + 3.0), ('2 fuses', 0.20, *C(0, 22.5), ZCT + 1.0),
          ('2 sockets', 0.90, *C(0, 40.4), ZCT + 3.7), ('XIAO header pins', 0.70, *C(0, 40.4), ZCT + 8.0), ('3 SH headers', 0.09, *C(0, 52.4), ZCT + 1.5),
          ('diodes, resistors, solder', 0.32, *C(0, 40.0), ZCT + 0.4), ('5 V link', 0.015, *C(-13.7, 16.3), ZCT), ('2 tail screws', 0.06, *C(0, 48.2), ZCT),
          ('3 SH leads', 0.43, *C(0, 45.0), ZCT + 4.0), ('4 range wires', 0.14, 42.0, RING_Y, RING_Z), ('2 A30 leads', 1.0, XD, -14.0, 12.0),
          ('XIAO', 3.0, *C(0, 40.4), ZCT + 12.0), ('XIAO antenna', 0.3, *C(0, 45.0), ZCT + 15.0)]
    L += [('MaixCAM', 8.5, 0, (MAI['y0'] + MAI['y1']) / 2, sum(MAI['pcb']) / 2), ('microSD', 0.3, 0, MAI['y1'] - 6, 1.2), ('camera', 5.0, XCAM + 5.5, CAM_Y, ZCAM),
          ('camera screws', 0.24, XCAM + PIVOT, CAM_Y, ZCAM), ('camera FFC', 0.45, 32.0, 14.0, 10.0), ('range module', 1.0, TOF_X + 1.0, TOF_Y, TOF_Z),
          ('flow sensor', 2.0, FLOW['lens'], 0, 3.4), ('ELRS element + coax', 0.3, 1.5, 34.0, 19.0), ('tray screws, 4 x M1.4 x 5', 0.2, 0, 0, 2.0)]
    return L
def cg(body=None):
    L = items(body); m = sum(i[1] for i in L)
    return m, [sum(i[1] * i[k] for i in L) / m for k in (2, 3, 4)]
if __name__ == '__main__':
    m, c = cg(); print('mass', round(m, 2), 'g  CG x y z', [round(v, 2) for v in c], '| XD', XD, 'pack pair g', round(PACK_PAIR, 2))
