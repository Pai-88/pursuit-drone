# freecadcmd make_sheet.py: A3 sheet from FreeCAD TechDraw projections (TechDraw.projectToSVG), scale 1:1.5. Writes stand_r1_sheet.svg.
import sys; sys.path.insert(0, '/Users/paing/Documents/pursuit_drone/cad/stand_r1/'); sys.dont_write_bytecode = True
from params import *
import Part, TechDraw, re
from FreeCAD import Vector as V
H = '/Users/paing/Documents/pursuit_drone/cad/stand_r1/'
def rd(n): q = Part.Shape(); q.read(H + n); return q
st, yk, asm, cc, ca = rd('stand_r1_frame.step'), rd('stand_r1_yoke.step'), rd('stand_r1_assembly_C.step'), rd('coupon_C_r5duct.step'), rd('coupon_A_open.step')
S = 1 / 1.5
def view(q, d, x, y, s=S):
    if abs(d.y) > 0.5: q = q.copy(); q.rotate(V(0, 0, 0), V(1, 0, 0), -90); d = V(0, 0, 1)      # front view: z up the sheet
    g = TechDraw.projectToSVG(q, d, ''); b = q.BoundBox
    g = re.sub(r'stroke-width="[^"]*"', 'stroke-width="%.3f"' % (0.25 / s), g); return f'<g transform="translate({x},{y}) scale({s})">{g}</g>'
out = [view(asm, V(0, -1, 0), 82, 165), view(asm, V(0, 0, 1), 205, 75), view(cc, V(0, 0, 1), 330, 60), view(ca, V(0, 0, 1), 330, 135), view(cc, V(0, -1, 0), 330, 190), view(st, V(0, 0, 1), 205, 190)]
T = [(20, 15, 'PURSUIT-1 thrust stand r1, assembly with coupon C. mm, PLA, scale 1:1.5. Drawn, not printed, not tested.'), (20, 185, 'Front'), (170, 130, 'Top (wake side)'), (285, 25, 'Coupon C, plan'), (285, 100, 'Coupon A, plan'), (285, 205, 'Coupon C, side'), (170, 150, 'Stand frame, plan'),
     (225, 258, 'Pan to prop plane %.1f (%.2f D). Coin cup to prop plane %.1f (%.2f D). Foot dia %.0f.' % (ZY + ARM_T - ZPROP, (ZY + ARM_T - ZPROP) / D, ZY + ARM_T - ZPROP - CUP_TOP, (ZY + ARM_T - ZPROP - CUP_TOP) / D, 2 * FOOT_R)),
     (225, 264, 'Yoke ring dia %.0f / %.0f x %.0f. Coupon screws 3 x M3 on r %.1f. Yoke screws 6 x M3 on r %.1f, %.1f.' % (2 * YK_R0, 2 * YK_R1, YK_T, R_ARM, *R_YS)),
     (225, 270, 'Duct throat dia %.2f, prop dia %.1f, gap %.2f. Motor 3 x M1.4 on %.1f, pod %.1f thick (r5, unchanged).' % (2 * RI, D, RI - RP, MOTOR_PCD, POD_T)),
     (225, 276, 'Motor axis to Matrix centre %.2f, Matrix posts %.1f pitch, pilots 1.2. Fins %.0f thick. General tolerance +/-0.3.' % (R_MATRIX, PITCH, FIN_T))]
dims = []
def vdim(x, z0, z1, t): dims.append(f'<path d="M{x-2} {z0}h4M{x-2} {z1}h4M{x} {z0}V{z1}" stroke="#000" stroke-width=".18" fill="none"/><text x="{x+1}" y="{(z0+z1)/2}" font-size="3.2">{t}</text>')
y0 = 165; vdim(17, y0, y0 - ZY * S, '%.0f yoke top' % ZY); vdim(140, y0, y0 - (ZY + ARM_T - ZPROP) * S, '%.1f prop plane' % (ZY + ARM_T - ZPROP))
svg = '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297"><rect width="420" height="297" fill="#fff"/><rect x="8" y="8" width="404" height="281" fill="none" stroke="#000" stroke-width=".5"/>' + ''.join(out) + ''.join(dims) + ''.join(f'<text x="{x}" y="{y}" font-size="3.8" font-family="Helvetica">{t}</text>' for x, y, t in T) + '</svg>'
open(H + 'drawing/stand_r1_sheet.svg', 'w').write(svg)
