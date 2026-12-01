"""Emit JLCPCB PCBA files: BOM.csv (their column format) and CPL.csv
(pick-and-place), for TOP-SIDE SMD assembly only.

Deliberately excludes:
  - bottom-side SMD (C1 ONLY since rev C -- C10-C13 moved to the top and ARE
    machine-placed; see VERIFICATION.md s15) and all THT/wire parts, which the
    builder hand-solders;
  - the XIAO module itself (it plugs into headers, it is not a placed part).

Rotation: KiCad's footprint rotation PLUS a per-part correction into JLCPCB's
frame (JLC_ROTATION below). JLCPCB rotates ITS OWN footprint for the LCSC code,
and that footprint's zero is not always KiCad's. Until 2026-09-21 the rotation
was emitted as-is "to be read off the preview"; read off the preview, all four
AO3400A came out 180 degrees round. Every polarised part is still listed in
the ORIENTATION CHECK sheet for verification against JLCPCB's assembly preview.
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import design
import pcbnew

HW = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "hardware"))
OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "gerbers"))
OX, OY = 150.0, 100.0

# Degrees to ADD to KiCad's rotation so the part lands the right way round in
# JLCPCB's frame, keyed by LCSC code. Derived, not taken from a community table:
# fit KiCad's footprint pads against JLCPCB's own footprint for that code
# (easyeda.com/api/products/<LCSC>/components) BY PIN FUNCTION, not pad number,
# because the two libraries do not number two-pin parts alike.
#   C20917  AO3400A SOT-23  1=G 2=S 3=D in both; JLC's footprint fits KiCad's
#           SOT-23 at 180 deg (0.06 mm), next best 270 deg at 1.95 mm. The same
#           JLC footprint (uuid bade9066...) is why the RL car's Q1 carries +180.
#           Confirmed on JLCPCB's own preview 2026-09-21: uncorrected, the pin-1
#           dot sat OUTBOARD on Q1-Q4, where this board puts the single drain pin.
#   C8678 SS34, C84256 red LED, C1850418 ICM-42688-P: fit at 0 deg, preview agrees.
#   C84261 yellow LED: pads fit at 180 deg BY NUMBER, but JLC numbers the ANODE
#           as pin 1 and KiCad the cathode, so by function it is 0. Preview agrees.
JLC_ROTATION = {
    "C20917": 180.0,   # AO3400A SOT-23: JLC footprint = KiCad rotated 180
    # REV D, derived 2026-09-30 from easyeda.com/api/products/<LCSC>/components
    # (pad coordinates, fitted by pin number, KiCad y-down frame == EasyEDA):
    #   C176756 DFN-8 "..-BL": JLC pin 1 at BOTTOM-LEFT, pins 1-4 along the
    #     bottom edge = KiCad DFN-8-1EP (pin 1 top-left) rotated +90 CCW.
    #   C2833712 SOT-23-6 "..-BL": pins 1-3 along the bottom = KiCad SOT-23-6
    #     rotated +90 CCW.
    #   C8598 SOD-123: pad 1 (cathode) LEFT in both = 0. Confirmed on the
    #     JLCPCB preview (cathode bar drawn on the left).
    # A JLC footprint that is KiCad's rotated +90 needs -90 = 270 in the CPL
    # to come back. The SIGN of a 90 correction is only provable on JLCPCB's
    # placement preview: after upload, Q5's pin-1 dot must sit TOP-LEFT and
    # U3's (board rot 180) BOTTOM-RIGHT. If they land on the opposite corner,
    # the convention is inverted and these become 90.
    "C176756": 270.0,
    # 2026-11-17, derived from easyeda.com/api/products/C919459/components:
    #   JLC SOT-563 pin 1 at (+0.75, +0.5), pins 1-3 down the RIGHT edge;
    #   KiCad SOT-563 pin 1 at (-0.7125, -0.5), pins 1-3 down the LEFT edge.
    #   Every pin maps under (x, y) -> (-x, -y): JLC = KiCad rotated 180.
    #   Uncorrected, VIN would land on SW and the 5 V boost never starts.
    "C919459": 180.0,
    # REV E: C919459 (TPS61023DRLR) has no derived JLC correction. Rev E is not
    # built at JLCPCB (they refused the drone, 2026-10-02); the Western maker's
    # file is PICK_PLACE.csv, which carries KiCad's own rotations.
}

# LCSC part numbers. Only fill in codes that have been verified against a
# live LCSC/JLCPCB listing — a wrong code silently fits the wrong part.
# Verified against live LCSC / JLCPCB parts listings (Aug 2026).
LCSC = {
    "Q": ("C20917", "AO3400A"),
    # ---- REV D power entry (docs/pcb/REVD_POWER.md). EXPLICIT KEYS ON PURPOSE:
    # the lookup below falls back to the ref PREFIX, so a bare "Q5" would
    # silently become the AO3400A above and "D5" the SS34. Every code here
    # was read from a live JLCPCB listing on 2026-09-30.
    "Q5":  ("C176756", "AON7407 P-FET DFN3x3-8 EP, Rds<18mOhm@Vgs1.8V"),
    # REV E. U3 read from a live JLCPCB listing 2026-10-03. L1 has NO LCSC
    # listing: the code below is a STAND-IN so this (unused) JLCPCB file stays
    # well-formed. The part to build with is in BOM_MPN.csv.
    "U3":  ("C919459", "TPS61023DRLR boost SOT-563, VREF 0.595V"),
    "L1":  ("C2651167", "Wurth 74438336010 WE-MAPI 3020 1.0uH, same land pattern as 3015"),
    "C14": ("C45783",  "22uF 0805 X5R 25V CL21A226MAQNNNE (Basic)"),
    "C15": ("C45783",  "22uF 0805 X5R 25V CL21A226MAQNNNE (Basic)"),
    "R15": ("C25803",  "100k 0603 1% 0603WAF1003T5E (Basic)"),
    "R16": ("C25803",  "100k 0603 1% 0603WAF1003T5E (Basic)"),   # was 110k C25805: see design.py
    "R17": ("C22809",  "15k 0603 1% 0603WAF1502T5E (Basic)"),
    "D": ("C8678", "SS34"),
    "R1": ("C22775", "100R"), "R2": ("C22775", "100R"),
    "R3": ("C22775", "100R"), "R4": ("C22775", "100R"),
    # 1k, not 10k: bounds the gate below threshold even against an
    # unexpected ~45k pull-up on a PWM pin. See design.py.
    "R5": ("C21190", "1k 0603 1% 0603WAF1001T5E"),
    "R6": ("C21190", "1k 0603 1% 0603WAF1001T5E"),
    "R7": ("C21190", "1k 0603 1% 0603WAF1001T5E"),
    "R8": ("C21190", "1k 0603 1% 0603WAF1001T5E"),
    "R9": ("C23162", "4.7k"), "R10": ("C23162", "4.7k"),
    # Rev B: 10k, was 100k -- see design.py for why (50kOhm source into the
    # S3 ADC produced a fake, perfectly linear "battery sag"). Verified
    # 2026-08-21 against the JLCPCB catalogue: C25804 = 0603WAF1002T5E,
    # UNI-ROYAL, 10k +-1% 0603, Basic. Same series as every other resistor
    # here (C21190 = ...1001T5E 1k, C22808 = ...1500T5E 150R), which is the
    # cross-check that matters -- the part number differs from the 100k it
    # replaces (C25803) by one digit, and one digit is the whole error.
    # Snapshot showed 0 stock, which for the most common resistor value in
    # existence reads as a stale snapshot; re-check stock at order time.
    # STOCK: LIVE-VERIFIED 2026-08-30 -- LCSC shows 1,136,900 in stock at
    # $0.0025/ea. The snapshot's ZERO was stale, as suspected. The cart is
    # still the final word at order time, but this is no longer a blocker.
    #
    # If it really is out: C2906982 (FRC0603F1002TS) is a drop-in. Verified
    # identical spec against the same catalogue -- 100mW, 10kOhm, 75V, thick
    # film, +-1%, +-100ppm/C, 0603 -- with 10.3M in stock. It is EXTENDED, so
    # it costs one $3 setup fee, and it is the only line on this BOM that
    # would move. Do NOT substitute C23192: it looks adjacent by part number
    # and is 510k, which would put 4.2V straight onto the ADC pin.
    "R11": ("C25804", "10k 0603 1% 0603WAF1002T5E"),
    "R12": ("C25804", "10k 0603 1% 0603WAF1002T5E"),
    "U2": ("C19191783", "ICM-42686-P"),   # REV E.1; LCSC stock 0, Aisler buys at Mouser
    "C2": ("C57112", "10nF 0603 X7R 50V"),
    "C3": ("C14663", "100nF 0603 X7R 50V"),
    "C8": ("C14663", "100nF 0603 X7R 50V"),
    # rev C: C10-C13 moved from the BELLY to the top face, so they are
    # machine-placed now and need a code. Same verified 100nF 0603 X7R
    # as C3 and C8 -- design.py asks for 16V, this is the 50V part, which
    # is the same footprint and strictly more margin on a 4.2V rail.
    **{f"C{i}": ("C14663", "100nF 0603 X7R 50V") for i in (10, 11, 12, 13)},
    "C4": ("C23630", "2.2uF 0603 X5R 16V"),
    "C6": ("C45783", "22uF 0805 X5R 25V"),
    "C7": ("C15008", "100uF 1206 X5R 6.3V"),
    "R13": ("C22808", "150R 0603 1% 0603WAF1500T5E"),
    "R14": ("C22808", "150R 0603 1% 0603WAF1500T5E"),
    "LED1": ("C84261", "LED 0805 yellow NCD0805Y1 Vf1.6-2.6V"),
    "LED2": ("C84256", "LED 0805 red NCD0805R1 Vf1.6-2.6V"),
}
PENDING = "TBD"          # filled from the verified part-sourcing results

# REV E: manufacturer part numbers for a maker OUTSIDE China (PCB Train /
# Aisler / Eurocircuits source from Farnell, RS, DigiKey and Mouser). Same
# lookup rule as LCSC: explicit ref first, then the designator prefix. Stock
# checked 2026-10-03 (Mouser unless noted). ICM-42688-P: Mouser and DigiKey 0,
# Farnell UK 1,381, so name Farnell to the maker.
MPN = {
    "Q":   ("Alpha & Omega", "AO3400A", "N-MOSFET SOT-23"),
    "Q5":  ("Alpha & Omega", "AON7407", "P-MOSFET DFN3x3-8 EP (DigiKey)"),
    "U3":  ("Texas Instruments", "TPS61023DRLR", "boost SOT-563"),
    "U2":  ("TDK InvenSense", "ICM-42686-P", "IMU LGA-14 wide-range (42688-P unobtainable Oct 2026)"),
    "L1":  ("Wurth Elektronik", "74438336010", "1.0uH WE-MAPI 3020"),
    "D":   ("Vishay", "SS34-E3/57T", "3A 40V Schottky SMA"),
    "C14": ("Samsung", "CL21A226KOQNNNE", "22uF 16V X5R 0805"),
    "C15": ("Samsung", "CL21A226KOQNNNE", "22uF 16V X5R 0805"),
    "C6":  ("Samsung", "CL21A226KOQNNNE", "22uF 16V X5R 0805"),
    "C7":  ("Samsung", "CL31A107MQHNNNE", "100uF 6.3V X5R 1206"),
    "C2":  ("Samsung", "CL10B103KB8NNNC", "10nF 50V X7R 0603"),
    "C4":  ("Samsung", "CL10A225KO8NNNC", "2.2uF 16V X5R 0603"),
    "C3":  ("Yageo", "CC0603KRX7R9BB104", "100nF 50V X7R 0603"),
    "C8":  ("Yageo", "CC0603KRX7R9BB104", "100nF 50V X7R 0603"),
    **{f"C{i}": ("Yageo", "CC0603KRX7R9BB104", "100nF 50V X7R 0603")
       for i in (10, 11, 12, 13)},
    **{f"R{i}": ("Yageo", "RC0603FR-07100RL", "100R 1% 0603") for i in (1, 2, 3, 4)},
    **{f"R{i}": ("Yageo", "RC0603FR-071KL", "1k 1% 0603") for i in (5, 6, 7, 8)},
    "R9":  ("Yageo", "RC0603FR-074K7L", "4.7k 1% 0603"),
    "R10": ("Yageo", "RC0603FR-074K7L", "4.7k 1% 0603"),
    "R11": ("Yageo", "RC0603FR-0710KL", "10k 1% 0603 - MUST be 1%"),
    "R12": ("Yageo", "RC0603FR-0710KL", "10k 1% 0603 - MUST be 1%"),
    "R13": ("Yageo", "RC0603FR-07150RL", "150R 1% 0603"),
    "R14": ("Yageo", "RC0603FR-07150RL", "150R 1% 0603"),
    "R15": ("Yageo", "RC0603FR-07100KL", "100k 1% 0603"),
    "R16": ("Yageo", "RC0603FR-07100KL", "100k 1% 0603 - MUST be 1% (sets 4.56V)"),
    "R17": ("Yageo", "RC0603FR-0715KL", "15k 1% 0603 - MUST be 1% (sets 4.56V)"),
    "LED1": ("Kingbright", "APT2012SYCK", "yellow LED 0805"),
    "LED2": ("Kingbright", "APT2012SURCK", "red LED 0805"),
}

# Parts whose orientation is fatal if rotated 180 deg.
POLARISED = {
    "D": "SS34 SMA — CATHODE (banded end) must face VBAT, i.e. INBOARD "
         "toward the board centre along the arm.",
    "LED": "LED 0805 — cathode to GND. On this board GND is the pad nearer "
           "the board centre.",
    # REV D. Explicit keys: the "Q"/"D" prefixes below would otherwise describe
    # Q5 as an AO3400A and D5 as an SS34.
    "Q5": "AON7407 DFN3x3-8 — pins 1-3 SOURCE (VBAT pour side), 5-8 DRAIN "
          "(XT30 / VBAT_RAW side), pin 4 GATE; pin-1 corner marked on silk. "
          "Rotated 180 the body diode points the wrong way: the board never "
          "powers up AND reversed-pack protection is gone.",
    "U3": "TPS61023 SOT-563 — pin 1 (FB) dot at the NORTH-WEST corner, "
          "pins 1-3 facing the FB divider (west), SW (pin 5) facing L1. "
          "Rotated 180, VIN lands on SW and the boost never starts.",
    "Q": "AO3400A SOT-23 — pin1=Gate, pin2=Source, pin3=Drain. The single "
         "pin (Drain) faces OUTBOARD along the arm.",
    "U2": "ICM-42686-P LGA-14 (42688-P pinout) — pin 1 dot is at the board's FRONT-LEFT of "
          "the package (silk dot marks it). A 90 or 180 error here also "
          "silently rotates the gyro axes.",
}


def main():
    b = pcbnew.LoadBoard(os.path.join(HW, "pursuit.kicad_pcb"))
    bom_rows, cpl_rows, check_rows, missing = [], [], [], []
    mpn_rows, pp_rows = [], []

    for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
        ref = fp.GetReference()
        if ref.startswith("H") or ref not in design.COMPONENTS:
            continue
        pads = list(fp.Pads())
        if any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in pads):
            continue                      # THT: hand-soldered
        if fp.IsFlipped():
            continue                      # bottom side: hand-soldered
        comp = design.COMPONENTS[ref]
        if comp.get("dnf"):
            continue                      # pads only — see design.py
        key = ref if ref in LCSC else ref.rstrip("0123456789")
        code, _ = LCSC.get(key, (PENDING, ""))
        if code == PENDING:
            missing.append(f"{ref} ({comp['value']})")
        pos = fp.GetPosition()
        # ABSOLUTE page coordinates, Y negated — exactly what KiCad's own
        # position-file export emits, and therefore the same origin the
        # Gerbers use. Subtracting the board-centre offset here put every
        # part 150mm off the board in JLCPCB's viewer.
        x = pcbnew.ToMM(pos.x)
        y = -pcbnew.ToMM(pos.y)
        rot = fp.GetOrientationDegrees() % 360
        jlc_rot = (rot + JLC_ROTATION.get(code, 0.0)) % 360
        bom_rows.append([comp["value"], ref, comp["footprint"], code])
        mkey = ref if ref in MPN else ref.rstrip("0123456789")
        mfr, mpn, mdesc = MPN.get(mkey, (PENDING, PENDING, ""))
        if mpn == PENDING:
            missing.append(f"{ref} MPN")
        mpn_rows.append([ref, comp["value"], comp["footprint"], mfr, mpn, mdesc])
        pp_rows.append([ref, comp["value"], comp["footprint"], f"{x:.4f}",
                        f"{y:.4f}", f"{rot:.2f}", "top"])
        cpl_rows.append([ref, f"{x:.4f}", f"{y:.4f}", "Top", f"{jlc_rot:.2f}"])
        # Match the polarity rule on the DESIGNATOR FAMILY, never on the
        # LCSC key — adding an explicit per-part code once changed `key`
        # from "LED" to "LED1" and both LEDs silently vanished from the
        # orientation checklist.
        fam = ref.rstrip("0123456789")
        for pk, note in POLARISED.items():
            if fam == pk or ref == pk:
                check_rows.append([ref, comp["value"], f"{rot:.1f}", note])

    # merge BOM rows that share value+footprint+code (JLCPCB wants one line
    # per distinct part, designators comma-joined)
    merged = {}
    for val, ref, fpn, code in bom_rows:
        merged.setdefault((val, fpn, code), []).append(ref)
    with open(os.path.join(OUT, "JLCPCB_BOM.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fpn, code), refs in sorted(merged.items(),
                                             key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(sorted(refs)), fpn, code])
    with open(os.path.join(OUT, "JLCPCB_CPL.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(sorted(cpl_rows))
    # REV E: the files a maker outside China needs. One BOM line per
    # distinct MPN, designators joined; placement in KiCad's own frame and
    # rotation (the maker previews it against these footprints).
    mmerged = {}
    for ref, val, fpn, mfr, mpn, mdesc in mpn_rows:
        mmerged.setdefault((mfr, mpn, mdesc, fpn), []).append(ref)
    with open(os.path.join(OUT, "BOM_MPN.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Quantity", "Manufacturer",
                    "Manufacturer Part Number", "Description", "Footprint"])
        for (mfr, mpn, mdesc, fpn), refs in sorted(mmerged.items(),
                                                   key=lambda kv: kv[1][0]):
            w.writerow([",".join(sorted(refs)), len(refs), mfr, mpn, mdesc, fpn])
    with open(os.path.join(OUT, "PICK_PLACE.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Ref", "Val", "Package", "PosX", "PosY", "Rot", "Side"])
        w.writerows(sorted(pp_rows))
    with open(os.path.join(OUT, "ORIENTATION_CHECK.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Value", "KiCad rotation",
                    "What to confirm on JLCPCB's preview render"])
        w.writerows(sorted(check_rows))

    print("LCSC map (verify value AND package against JLCPCB's match):")
    for (val, fpn, code), refs in sorted(merged.items(), key=lambda kv: kv[1][0]):
        exp = next((d for k, (c, d) in LCSC.items() if c == code), "")
        print(f"   {','.join(sorted(refs)):14s} {val:26s} {fpn:22s} {code:10s} {exp}")
    print()
    print(f"assembled parts   : {len(cpl_rows)}")
    print(f"distinct BOM lines: {len(merged)}")
    print(f"polarised to check: {len(check_rows)}")
    if missing:
        print(f"LCSC # STILL NEEDED ({len(missing)}): {', '.join(missing)}")
    else:
        print("LCSC #: complete")


if __name__ == "__main__":
    main()
