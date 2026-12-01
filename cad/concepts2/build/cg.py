# Centre of gravity (calc on est masses). Packs 24 g each (est); others from params.json and the PCB spec section 12.
XD, XCAM, CAM_Y, TOF_Y = -11.6, 59.0, 7.0, -7.95
def run(body_g, body_x=-3.0):
    items = [('frame+cap+tray', body_g, body_x, 0.0, 12.0), ('motors+props', 4 * 3.9, 0, 0, 8.0), ('pack front', 24, XD + 33.4, 0, 16.6), ('pack rear', 24, XD - 33.4, 0, 16.6),
             ('Matrix', 3.6, 0, 0, 6.0), ('carrier populated', 8.17 - 1.0, 0.0, -28.0, 6.0), ('XIAO', 2.6, 0, -40.0, 15.0), ('A30 leads', 1.0, -13, -14, 12.0),
             ('MaixCAM', 8.5, 34.8, 0, 8.0), ('GC4653', 5.0, XCAM + 5.0, CAM_Y, 11.6), ('VL53L5CX', 1.0, 72.0, TOF_Y, 10.9), ('flow', 1.4, -34.0, 0, 3.4)]
    m = sum(i[1] for i in items)
    return m, [sum(i[1] * i[k] for i in items) / m for k in (2, 3, 4)]
if __name__ == '__main__':
    for g in (28.6, 30.0, 31.5):
        m, c = run(g); print('body', g, 'g: listed mass', round(m, 1), 'CG x, y, z', [round(v, 2) for v in c])
