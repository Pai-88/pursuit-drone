#!/usr/bin/env python3
"""PURSUIT-1 carrier board: writes carrier.pretty, so the project carries every footprint it uses."""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "carrier.pretty")
K = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
STOCK = {"Jumper": ["SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm"]}


def head(name, descr, attr):
    return f'''(footprint "{name}"
  (version 20260206) (generator "kicad-footprint-generator") (layer "F.Cu")
  (descr "{descr}")
  (property "Reference" "REF**" (at 0 -2 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "{name}" (at 0 2 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))
  (property "Footprint" "" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1))))
  (property "Datasheet" "" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1))))
  (property "Description" "" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1))))
  (attr {attr})
'''


def rect(x0, y0, x1, y1, layer, w):
    return (f'  (fp_rect (start {x0} {y0}) (end {x1} {y1}) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))\n')


def write(name, body):
    with open(os.path.join(OUT, name + ".kicad_mod"), "w") as f:
        f.write(body + ")\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):            # the library holds only what this script writes
        if old.endswith(".kicad_mod"):
            os.remove(os.path.join(OUT, old))
    for lib, names in STOCK.items():
        for nm in names:
            shutil.copy(os.path.join(K, lib + ".pretty", nm + ".kicad_mod"), OUT)
    # SH headers: 0.6 x 1.6 contact pads, 1.2 x 2.0 retention pads at Y 2.0, which cover both the JST and the XYECONN land.
    # The retention pads are mechanical, so they carry no pad number or net. Pad 1 is ground on every plug.
    for n, nm, row in ((4, "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", -2.0),):
        half = (n - 1) / 2
        tab = half + 1.3
        body = half + 1.5
        b = head(nm, f"JST SH {n}-pin side-entry header, land pattern covering the maker drawings", "smd")
        for i in range(n):
            b += (f'  (pad "{i + 1}" smd roundrect (at {-half + i} {row}) (size 0.6 1.6) (layers "F.Cu" "F.Mask" "F.Paste") '
                  '(roundrect_rratio 0.25))\n')
        for x in (-tab, tab):
            b += (f'  (pad "" smd roundrect (at {x} 2.0) (size 1.2 2.0) (layers "F.Cu" "F.Mask" "F.Paste") '
                  '(roundrect_rratio 0.2))\n')
        b += rect(-body, -1.3, body, 2.9, "F.Fab", 0.1) + rect(-(tab + 0.65), -2.85, tab + 0.65, 3.05, "F.CrtYd", 0.05)
        b += (f'  (fp_circle (center {-half - 0.7} {row}) (end {-half - 0.55} {row}) (stroke (width 0.15) (type solid)) '
              '(fill yes) (layer "F.SilkS"))\n')
        b += (f'  (model "${{KICAD10_3DMODEL_DIR}}/Connector_JST.3dshapes/{nm}.step" '
              '(offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n')
        write(nm, b)
    # 0603 resistor without silk: the board is too dense for outlines between the rows
    b = head("R_0603_1608Metric", "Chip resistor, 0603 (1608 metric)", "smd")
    for num, x in (("1", -0.825), ("2", 0.825)):
        b += (f'  (pad "{num}" smd roundrect (at {x} 0) (size 0.8 0.95) (layers "F.Cu" "F.Mask" "F.Paste") '
              '(roundrect_rratio 0.25))\n')
    b += rect(-0.8, -0.4, 0.8, 0.4, "F.Fab", 0.1) + rect(-1.48, -0.73, 1.48, 0.73, "F.CrtYd", 0.05)
    b += ('  (model "${KICAD10_3DMODEL_DIR}/Resistor_SMD.3dshapes/R_0603_1608Metric.step" (offset (xyz 0 0 0)) '
          '(scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n')
    write("R_0603_1608Metric", b)
    # SOD-123 and SOD-123F with courtyards that fit the 1.6 mm row spacing; pad 1 is the cathode
    for nm, px, sx, sy, model in (("D_SOD-123", 1.65, 0.9, 1.2, "D_SOD-123"), ("D_SOD-123F", 1.5, 1.1, 1.5, "D_SOD-123F")):
        b = head(nm, "Schottky diode, pad 1 cathode", "smd")
        for num, x in (("1", -px), ("2", px)):
            b += (f'  (pad "{num}" smd roundrect (at {x} 0) (size {sx} {sy}) (layers "F.Cu" "F.Mask" "F.Paste") '
                  '(roundrect_rratio 0.2))\n')
        b += rect(-1.4, -0.85, 1.4, 0.85, "F.Fab", 0.1) + rect(-px - sx / 2 - 0.1, -sy / 2 - 0.05, px + sx / 2 + 0.1, sy / 2 + 0.05, "F.CrtYd", 0.05)
        b += '  (fp_line (start -0.75 -0.85) (end -0.75 0.85) (stroke (width 0.2) (type solid)) (layer "F.Fab"))\n'
        b += ('  (fp_line (start -0.45 -0.5) (end -0.45 0.5) (stroke (width 0.15) (type solid)) (layer "F.SilkS"))\n')
        b += (f'  (model "${{KICAD10_3DMODEL_DIR}}/Diode_SMD.3dshapes/{model}.step" (offset (xyz 0 0 0)) '
              '(scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n')
        write(nm, b)
    # 6.3 mm polymer can: stock pads and model, courtyard on the largest 6.8 mm plate, for a bank 7.0 mm apart.
    # Polarity marks follow JLC's own footprint for this F61 case (CAP-SMD_BD6.3-L6.6-W6.6-FD): a 6.6 mm body with two
    # 45 deg chamfers on the + pad side, "+" by pad 1 and "-" by pad 2. Silk side lines stop clear of the pads.
    b = head("CP_Elec_6.3x5.8_Tight", "SMD polymer capacitor, D6.3 x 5.8 mm, pad 1 positive, chamfered corners on the + side", "smd")
    for num, x in (("1", -2.7), ("2", 2.7)):
        b += (f'  (pad "{num}" smd roundrect (at {x} 0) (size 3.5 1.6) (layers "F.Cu" "F.Mask" "F.Paste") '
              '(roundrect_rratio 0.15))\n')
    H, CH, GY = 3.3, 1.4, 1.1

    def ln(a, c, layer, w):
        return (f'  (fp_line (start {round(a[0], 3)} {round(a[1], 3)}) (end {round(c[0], 3)} {round(c[1], 3)}) '
                f'(stroke (width {w}) (type solid)) (layer "{layer}"))\n')
    body = [(-H, -H + CH), (-H + CH, -H), (H, -H), (H, H), (-H + CH, H), (-H, H - CH)]
    for i in range(len(body)):
        b += ln(body[i - 1], body[i], "F.Fab", 0.1)
    b += ln((1.65, -H), (1.65, H), "F.Fab", 0.1)                       # edge of the - band on the can top
    b += ln((-0.9, 0), (0.1, 0), "F.Fab", 0.12) + ln((-0.4, -0.5), (-0.4, 0.5), "F.Fab", 0.12)   # "+"
    b += ln((0.9, 0), (1.4, 0), "F.Fab", 0.12)                          # "-"
    # courtyard: the 6.8 mm plate plus 0.05 mm, with lobes over the pad ends
    cy = [(-3.45, -3.45), (3.45, -3.45), (3.45, -0.9), (4.55, -0.9), (4.55, 0.9), (3.45, 0.9), (3.45, 3.45), (-3.45, 3.45),
          (-3.45, 0.9), (-4.55, 0.9), (-4.55, -0.9), (-3.45, -0.9)]
    b += "  (fp_poly (pts " + " ".join(f"(xy {x} {y})" for x, y in cy) + ') (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n'
    silk = [((-H, -H + CH), (-H + CH, -H)), ((-H + CH, -H), (H, -H)), ((H, -H), (H, -GY)), ((H, GY), (H, H)),
            ((H, H), (-H + CH, H)), ((-H + CH, H), (-H, H - CH)), ((-H, H - CH), (-H, GY)), ((-H, -GY), (-H, -H + CH))]
    for a, c in silk:
        b += ln(a, c, "F.SilkS", 0.15)
    for a, c in (((-3.0, -1.55), (-2.4, -1.55)), ((-2.7, -1.85), (-2.7, -1.25)), ((2.4, -1.55), (3.0, -1.55))):
        b += ln(a, c, "F.SilkS", 0.15)                                  # "+" by pad 1, "-" by pad 2
    b += ('  (model "${KICAD10_3DMODEL_DIR}/Capacitor_SMD.3dshapes/CP_Elec_6.3x5.8.step" (offset (xyz 0 0 0)) '
          '(scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n')
    write("CP_Elec_6.3x5.8_Tight", b)
    # 2410 fuse: JDT land pattern, 2.5 x 3.0 pads at +/- 2.75, which also covers a Bel or Bourns 2410
    b = head("Fuse_2410", "2410 (6125 metric) fuse, 2.5 x 3.0 mm pads", "smd")
    for num, x in (("1", -2.75), ("2", 2.75)):
        b += (f'  (pad "{num}" smd roundrect (at {x} 0) (size 2.5 3.0) (layers "F.Cu" "F.Mask" "F.Paste") '
              '(roundrect_rratio 0.08))\n')
    b += rect(-3.05, -1.25, 3.05, 1.25, "F.Fab", 0.1) + rect(-4.25, -1.6, 4.25, 1.6, "F.CrtYd", 0.05)
    b += ('  (model "${KICAD10_3DMODEL_DIR}/Resistor_SMD.3dshapes/R_2512_6332Metric.step" (offset (xyz 0 0 0)) '
          '(scale (xyz 0.96 0.8 1)) (rotate (xyz 0 0 0)))\n')
    write("Fuse_2410", b)
    # 1 x 7 staggered SMD socket: odd pins at -1.65, even at +1.65, 2.54 pitch, pin 1 at +Y
    b = head("PinSocket_1x07_SMD_Stagger", "1x7 2.54 mm SMD socket, staggered tails 3.30 mm apart, 2.5 x 0.9 mm pads", "smd")
    for i in range(7):
        x = -1.65 if i % 2 == 0 else 1.65
        y = round(7.62 - 2.54 * i, 2)
        b += (f'  (pad "{i + 1}" smd roundrect (at {x} {y}) (size 2.5 0.9) (layers "F.Cu" "F.Mask" "F.Paste") '
              '(roundrect_rratio 0.1))\n')
    b += rect(-1.27, -9.14, 1.27, 9.14, "F.Fab", 0.1)
    cy = [(-1.37, -9.14), (1.37, -9.14), (1.37, -5.63), (2.95, -5.63), (2.95, 5.63), (1.37, 5.63), (1.37, 9.14),
          (-1.37, 9.14), (-1.37, 8.17), (-2.95, 8.17), (-2.95, -8.17), (-1.37, -8.17)]
    b += "  (fp_poly (pts " + " ".join(f"(xy {x} {y})" for x, y in cy) + ') (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n'
    b += ('  (model "${KICAD10_3DMODEL_DIR}/Connector_PinSocket_2.54mm.3dshapes/'
          'PinSocket_1x07_P2.54mm_Vertical_SMD_Pin1Left.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) '
          '(rotate (xyz 0 0 0)))\n')
    write("PinSocket_1x07_SMD_Stagger", b)
    # SOT-23, stock pads, with a courtyard drawn round the body and each lead: Q11 and Q12 interleave at 2.55 mm pitch
    b = head("SOT-23_Tight", "SOT-23, stock KiCad pads, courtyard shaped to the body and leads", "smd")
    for num, x, y in (("1", -0.9375, -0.95), ("2", -0.9375, 0.95), ("3", 0.9375, 0)):
        b += (f'  (pad "{num}" smd roundrect (at {x} {y}) (size 1.475 0.6) (layers "F.Cu" "F.Mask" "F.Paste") '
              '(roundrect_rratio 0.25))\n')
    b += rect(-0.65, -1.45, 0.65, 1.45, "F.Fab", 0.1)
    b += '  (fp_circle (center -0.4 -1.15) (end -0.3 -1.15) (stroke (width 0.1) (type solid)) (fill yes) (layer "F.Fab"))\n'
    cy = [(-.78, -1.56), (.78, -1.56), (.78, -.35), (1.74, -.35), (1.74, .35), (.78, .35), (.78, 1.56), (-.78, 1.56), (-.78, 1.3),
          (-1.74, 1.3), (-1.74, .6), (-.78, .6), (-.78, -.6), (-1.74, -.6), (-1.74, -1.3), (-.78, -1.3)]
    b += "  (fp_poly (pts " + " ".join(f"(xy {x} {y})" for x, y in cy) + ') (stroke (width 0.02) (type solid)) (fill no) (layer "F.CrtYd"))\n'
    b += ('  (model "${KICAD10_3DMODEL_DIR}/Package_TO_SOT_SMD.3dshapes/SOT-23.step" (offset (xyz 0 0 0)) '
          '(scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n')
    write("SOT-23_Tight", b)
    b = head("R_0402_1005Metric", "Chip resistor, 0402 (1005 metric)", "smd")
    for num, x in (("1", -0.51), ("2", 0.51)):
        b += (f'  (pad "{num}" smd roundrect (at {x} 0) (size 0.54 0.64) (layers "F.Cu" "F.Mask" "F.Paste") '
              '(roundrect_rratio 0.25))\n')
    b += rect(-0.5, -0.25, 0.5, 0.25, "F.Fab", 0.1) + rect(-0.93, -0.47, 0.93, 0.47, "F.CrtYd", 0.05)
    b += ('  (model "${KICAD10_3DMODEL_DIR}/Resistor_SMD.3dshapes/R_0402_1005Metric.step" (offset (xyz 0 0 0)) '
          '(scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n')
    write("R_0402_1005Metric", b)
    # plated hand-solder pads
    for drill, dia in ((1.2, 2.2), (1.3, 2.4), (0.9, 1.8), (0.7, 1.4)):
        nm = f"WirePad_H{drill}_D{dia}"
        b = head(nm, f"Plated wire pad, {drill} mm hole, {dia} mm pad", "through_hole exclude_from_pos_files exclude_from_bom")
        b += f'  (pad "1" thru_hole circle (at 0 0) (size {dia} {dia}) (drill {drill}) (layers "*.Cu" "*.Mask"))\n'
        r = round(dia / 2 + 0.05, 2)
        b += f'  (fp_circle (center 0 0) (end {r} 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n'
        write(nm, b)
    b = head("WirePad_H0.7_D1.4_Square", "Plated wire pad, 0.7 mm hole, 1.4 mm square pad", "through_hole exclude_from_pos_files exclude_from_bom")
    b += '  (pad "1" thru_hole rect (at 0 0) (size 1.4 1.4) (drill 0.7) (layers "*.Cu" "*.Mask"))\n'
    b += rect(-0.75, -0.75, 0.75, 0.75, "F.CrtYd", 0.05)
    write("WirePad_H0.7_D1.4_Square", b)
    # test pad on the bottom side: drawn on F.Cu and flipped when placed
    b = head("TestPad_B_D1.0", "1.0 mm round test pad", "smd exclude_from_pos_files exclude_from_bom")
    b += '  (pad "1" smd circle (at 0 0) (size 1.0 1.0) (layers "F.Cu" "F.Mask"))\n'
    b += '  (fp_circle (center 0 0) (end 0.65 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n'
    write("TestPad_B_D1.0", b)
    # bridged 0603 site: not fitted, no paste; cut the bridge to fit a fuse
    for nm, w in (("NetTie_0603_Site", 0.3), ("NetTie_0603_Site_Wide", 0.7)):
        b = head(nm, f"0603 fuse site with a {w} mm copper bridge between its pads, not fitted",
                 "smd exclude_from_pos_files exclude_from_bom")
        b += '  (net_tie_pad_groups "1,2")\n'
        for num, x in (("1", -0.825), ("2", 0.825)):
            b += f'  (pad "{num}" smd rect (at {x} 0) (size 0.8 0.95) (layers "F.Cu" "F.Mask"))\n'
        b += f'  (fp_line (start -0.825 0) (end 0.825 0) (stroke (width {w}) (type solid)) (layer "F.Cu"))\n'
        b += rect(-1.3, -0.48, 1.3, 0.48, "F.CrtYd", 0.05)
        write(nm, b)
    # 0603 capacitor, no silk, as the 0603 resistors
    b = head("C_0603_1608Metric", "Chip capacitor, 0603 (1608 metric)", "smd")
    for num, x in (("1", -0.825), ("2", 0.825)):
        b += (f'  (pad "{num}" smd roundrect (at {x} 0) (size 0.8 0.95) (layers "F.Cu" "F.Mask" "F.Paste") '
              '(roundrect_rratio 0.25))\n')
    b += rect(-0.8, -0.4, 0.8, 0.4, "F.Fab", 0.1) + rect(-1.48, -0.73, 1.48, 0.73, "F.CrtYd", 0.05)
    b += ('  (model "${KICAD10_3DMODEL_DIR}/Capacitor_SMD.3dshapes/C_0603_1608Metric.step" (offset (xyz 0 0 0)) '
          '(scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n')
    write("C_0603_1608Metric", b)
    # top-side fiducial: 1.0 mm copper dot in a 2.0 mm mask opening
    b = head("Fiducial_1mm_Mask2mm", "Fiducial, 1.0 mm copper, 2.0 mm mask opening", "smd board_only exclude_from_pos_files exclude_from_bom")
    b += ('  (pad "" smd circle (at 0 0) (size 1.0 1.0) (layers "F.Cu" "F.Mask") (solder_mask_margin 0.5) (clearance 0.5) '
          '(property pad_prop_fiducial_glob))\n')
    b += '  (fp_circle (center 0 0) (end 1.02 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n'
    write("Fiducial_1mm_Mask2mm", b)
    # non-plated holes. 1.152 mm with 0.148 mm mask expansion is JLC's tooling hole (T1, T4)
    for d in (1.152, 1.6):
        nm = f"NPTH_{d}"
        b = head(nm, f"Non-plated hole, {d} mm", "board_only exclude_from_pos_files exclude_from_bom")
        b += (f'  (pad "" np_thru_hole circle (at 0 0) (size {d} {d}) (drill {d}) (layers "*.Cu" "*.Mask")'
              + (" (solder_mask_margin 0.148)" if d == 1.152 else "") + ')\n')
        write(nm, b)


if __name__ == "__main__":
    main()
