"""Explicit routing for PURSUIT-1. All coordinates in board-mm.

Endpoints snap to actual pad centres; waypoints are hand-derived and
DRC-iterated. Arm paths use radial/perp coords via AP().

Waist-region lane plan (between J4 row y4.2 and J2 row y7):
  B: SDA col x-0.3 -> J2.3/4 gap x-1.05 -> via north of row
  B: SCL col x0.55 -> J2.4/5 gap x1.49 -> via north of row
  B: IMU_INT col x6.35 -> J2.6/7 gap x6.57 -> west along y8.55
  F: +3V3 corridor y5.7 from J2.2 east to C6 (top is otherwise clear)
Arm lanes: M_SW jog at perp -3 (arms 1-3) / +3 (arm 4); LED1 on arm 2 at
perp +2.8 (lane +3.9), LED2 on arm 4 at perp -2.8 (lane -4.0).
"""
import math

C45 = math.cos(math.radians(45))
SIGN = {1: (-1, -1), 2: (1, -1), 3: (-1, 1), 4: (1, 1)}
JOG_P = {1: -3.0, 2: -3.0, 3: -3.0, 4: -3.0}


def AP(i, r, p=0.0):
    sx, sy = SIGN[i]
    ux, uy = sx * C45, sy * C45
    return (r * ux - uy * p, r * uy + ux * p)


def add_routes(board, nets, placed, P, FromMM, FAB):
    import pcbnew

    def pad(ref, num):
        fp = placed[ref]
        pd = fp.FindPadByNumber(str(num))
        assert pd, f"{ref}.{num} missing"
        pos = pd.GetPosition()
        return (pcbnew.ToMM(pos.x) - 150.0, pcbnew.ToMM(pos.y) - 100.0)

    F, B = pcbnew.F_Cu, pcbnew.B_Cu
    tracks, vias = [], []

    def T(net, layer, wkey, pts):
        tracks.append((net, layer, wkey, pts))

    def V(net, x, y):
        vias.append((net, x, y))

    # ---------------- motor PWM fan-out (top) -----------------------------
    T("M1_PWM", F, "sig_w", [pad("U1", 1), (-9.5, -14.5), pad("R1", 1)])
    # M2_PWM runs on B.Cu across the front: on F.Cu it cut arm 2's VBAT
    # pour in half, stranding that motor's supply on an island.
    T("M2_PWM", B, "sig_w", [pad("U1", 2), (-6.0, -14.35), (10.5, -14.35),
                             (12.0, -12.6)])
    V("M2_PWM", 12.0, -12.6)
    T("M2_PWM", F, "sig_w", [(12.0, -12.6), pad("R2", 1)])
    T("M3_PWM", F, "sig_w", [pad("U1", 4), (-14.2, -6.5), (-14.2, 11.5),
                             pad("R3", 1)])
    T("M4_PWM", F, "sig_w", [pad("U1", 13), (10.6, -1.0), (10.6, 10.5),
                             pad("R4", 1)])

    # ---------------- gate nets -------------------------------------------
    T("M1_GATE", F, "sig_w", [pad("R5", 1), (-14.16, -12.5), pad("R1", 2),
                              pad("Q1", 1)])
    T("M2_GATE", F, "sig_w", [pad("R6", 1), (12.5, -14.16), pad("R2", 2),
                              pad("Q2", 1)])
    T("M3_GATE", F, "sig_w", [pad("R7", 1), (-12.5, 14.16), pad("R3", 2),
                              pad("Q3", 1)])
    T("M4_GATE", F, "sig_w", [pad("R8", 1), (14.16, 12.5), pad("R4", 2),
                              pad("Q4", 1)])

    # ---------------- switched motor nodes (2mm, top, along arms) ---------
    for i in (1, 2, 3, 4):
        j = JOG_P[i]
        T(f"M{i}_SW", F, "motor_w",
          [pad(f"Q{i}", 3), AP(i, 25.6, j), AP(i, 30.4, j),
           pad(f"D{i}", 2), AP(i, 33.0, 1.27), pad(f"MT{i}", 2)])

    # ---------------- battery telemetry -----------------------------------
    T("VBAT_SENSE", B, "sig_w", [pad("U1", 3), (-6.6, -9.27), (13.8, -9.27)])
    V("VBAT_SENSE", 13.8, -9.27)
    T("VBAT_SENSE", F, "sig_w", [(13.8, -9.27), (17.6, -8.9), pad("C8", 1)])
    T("VBAT_SENSE", F, "sig_w", [pad("C8", 1), pad("R11", 2)])
    T("VBAT_SENSE", F, "sig_w",
      [pad("R11", 2), (18.0, -6.0), (18.0, -2.2), pad("R12", 1)])

    # ---------------- LED control + anodes --------------------------------
    T("LED_CTRL", F, "sig_w", [pad("U1", 11), (9.7, -9.4), pad("R13", 1)])
    T("LED_CTRL", B, "sig_w", [pad("U1", 11), (9.65, -6.8), (9.65, 6.6),
                               (11.2, 8.5), (11.9, 16.5), (11.5, 17.5)])
    V("LED_CTRL", 11.5, 17.5)
    T("LED_CTRL", F, "sig_w", [(11.5, 17.5), pad("R14", 1)])

        # enters arm 2 outboard of the Q2 ground-via cluster (radial <=22.65)
    T("LED1_A", F, "sig_w", [pad("R13", 2), (18.6, -11.6), (20.2, -13.6),
                             AP(2, 26, 5.0), pad("LED1", 2)])
    T("LED2_A", F, "sig_w", [pad("R14", 2), pad("LED2", 2)])

    # ---------------- REV D power bay (rear tab) --------------------------
    # VBAT_RAW: the XT30's + pad (belly THT, pierces) north into Q5's drain
    # column, entering at the bottom pad (5). 2mm: the full pack current.
    T("VBAT_RAW", F, "motor_w", [pad("J1", 2), (5.5, 31.5), (5.5, 27.0), pad("Q5", 5)])
    T("VBAT_RAW", F, "pwr_w", [pad("Q5", 5), pad("Q5", 8)])
    T("PFET_GATE", F, "sig_w", [pad("Q5", 4), (1.55, 27.2), pad("R15", 1)])
    # REV E boost (TPS61023, synchronous): EN tied to VIN beside it; VIN and
    # GND straight south into C14; SW straight east into L1; VOUT north into
    # C15; FB west to the divider. Every power loop is a few millimetres.
    _u = {n: pad("U3", n) for n in range(1, 7)}
    # Narrow where the 0.5mm-pitch pins are, widening once clear of the row.
    T("VBAT", F, "fine_w", [_u[2], _u[3]])
    T("VBAT", F, "pwr_w", [_u[3], (_u[3][0], 26.6), pad("C14", 1)])
    T("GND", F, "sig_w", [_u[4], (_u[4][0], 26.1)])
    T("GND", F, "pwr_w", [(_u[4][0], 26.1), pad("C14", 2)])
    T("BOOST_SW", F, "sig_w", [_u[5], (-3.4, _u[5][1])])
    T("BOOST_SW", F, "mid_w", [(-3.4, _u[5][1]), pad("L1", 1)])
    T("+5V", F, "sig_w", [_u[6], (_u[6][0], 23.3)])
    T("+5V", F, "pwr_w", [(_u[6][0], 23.3), pad("C15", 1)])
    _r16b, _r17a = pad("R16", 2), pad("R17", 1)
    T("BOOST_FB", F, "sig_w", [_u[1], (_r16b[0], _u[1][1])])
    T("BOOST_FB", F, "sig_w", [_r16b, _r17a])
    # +5V to the divider top, north of the FB pads
    _c15 = pad("C15", 1)
    _r16a = pad("R16", 1)
    T("+5V", F, "sig_w", [_c15, (_c15[0] - 0.55, 22.05), (_r16a[0], 22.05), _r16a])
    # ...and on to the module's 5V pin (U1.8, front-right): down a via just
    # north of C15, east along the belly at y 21.4, then rev D's proven lane.
    # The IMU_INT column (B, x 6.35, y -5.5..8.5) spans the whole waist, so the
    # westward return crosses it on F. Belly lane at x 7.8: 0.35 clear of TP2's
    # 2.0mm PTH pad (6.3,14.8) and of the IMU_INT jog at 6.57. Jog to x 9.1
    # between the bridge via (8.3,4.0) and LED_CTRL (B, x 9.65), up to F at
    # (8.8,1.0). F: west along y 1.0, down x 4.6 into pin 8. 0.3mm: ~1A
    # against a 0.5A load.
    _v5 = (_c15[0], 20.6)
    T("+5V", F, "sig_w", [_c15, _v5])
    V("+5V", *_v5)
    T("+5V", B, "sig_w", [_v5, (0.2, 20.6), (1.0, 20.5), (7.8, 20.5), (7.8, 6.2),
                          (9.1, 6.2), (9.1, 2.0), (8.8, 2.0), (8.8, 1.0)])
    V("+5V", 8.8, 1.0)
    _u8 = pad("U1", 8)
    T("+5V", F, "sig_w", [(8.8, 1.0), (4.6, 1.0), (4.6, _u8[1]), _u8])

    # ---------------- I2C bus ----------------------------------------------
    # SDA: B column through the J4 gap, up the J2.3/4 pin gap, via, top fan
    T("SDA", B, "sig_w", [pad("U1", 5), (-0.3, -5.0), (-0.3, 5.05),
                          (-1.05, 5.9), (-1.05, 7.75)])
    V("SDA", -1.05, 7.75)
    T("SDA", F, "sig_w", [(-1.05, 7.75), (0.0, 7.5), pad("J2", 3)])
    T("SDA", F, "sig_w", [(-1.05, 7.75), (-0.68, 8.7), pad("U2", 14)])
    T("SDA", F, "sig_w", [(-1.05, 7.75), (-2.0, 8.35), (-8.5, 8.35),
                          (-11.3, 8.55), pad("R9", 1)])
    # SCL: B column x0.55, J2.4/5 gap, via, top fan
    # SCL: west dive through the U1.6/7 gap, south under SDA, east along
    # y-6.73 (U1 4/5 pin gap), up the J2.5/6 gap, via NE of J2.5
    T("SCL", B, "sig_w", [pad("U1", 6), (-8.9, -1.65), (-8.9, -6.73),
                          (3.9, -6.73), (4.03, 4.2), (4.03, 7.5),
                          (3.55, 8.3), (2.9, 8.6)])
    V("SCL", 2.9, 8.6)
    T("SCL", F, "sig_w", [(2.9, 8.6), (2.76, 7.6), pad("J2", 4)])
    T("SCL", F, "sig_w", [(2.9, 8.6), (0.9, 8.5), (0.0, 8.75),
                          pad("U2", 13)])
    T("SCL", B, "sig_w", [(2.9, 8.6), (-3.0, 9.1), (-8.0, 9.3),
                          (-8.5, 9.6)])
    V("SCL", -8.5, 9.6)
    T("SCL", F, "sig_w", [(-8.5, 9.6), pad("R10", 1)])

    # ---------------- IMU interrupt (B, J2.6/7 gap, west along y8.55) -----
    T("IMU_INT", B, "sig_w",
      [pad("U1", 12), (6.35, -4.6), (6.35, 5.9), (6.57, 6.4), (6.57, 7.6),
       (5.2, 8.9), (-1.6, 10.6), (-2.8, 10.95)])
    V("IMU_INT", -2.8, 10.95)
    T("IMU_INT", F, "sig_w", [(-2.8, 10.95), pad("U2", 4)])

    # ---------------- +3V3 (0.3mm sensor rail) ----------------------------
    # B trunk west between U1 pin gaps, around antenna keepout, to J2.2
    T("+3V3", B, "sig_w",
      [pad("U1", 10), (6.4, -11.81), (-6.2, -11.81), (-9.6, -11.81),
       (-10.2, -10.8), (-10.2, 5.4), (-4.86, 5.4), pad("J2", 1)])
    T("+3V3", B, "sig_w", [(-10.2, 5.4), (-12.6, 7.4), (-13.2, 10.9)])
    V("+3V3", -13.2, 10.9)
    T("+3V3", F, "sig_w", [(-13.2, 10.9), pad("R9", 2)])
    T("+3V3", F, "sig_w", [pad("R9", 2), pad("R10", 2)])
    T("+3V3", F, "sig_w", [pad("R10", 2), (-8.2, 11.03), pad("C4", 1)])
    T("+3V3", F, "sig_w", [pad("C4", 1), pad("C2", 1)])
    T("+3V3", F, "sig_w", [pad("C2", 1), (-3.4, 12.2), (-0.55, 11.85),
                           pad("U2", 5)])
    # top corridor from J2.2 (THT) east to the capacitor chain
    T("+3V3", F, "sig_w", [pad("J2", 1), (-4.5, 5.7), (3.5, 5.7),
                           (4.45, 4.9), pad("C6", 1)])
    # ---- J2, the I2C expansion connector, out on the west plate ----------
    # Four short runs. SDA and SCL come straight off U1's left pin row 6-7mm
    # away; +3V3 taps the B.Cu trunk it already runs beside; ground goes down
    # a via to the plane like every other top-side part.
    T("+3V3", F, "sig_w", [pad("C6", 1), (4.03, 5.2), (4.03, 8.0),
                           (5.35, 8.8), (5.35, 10.7), pad("C3", 1)])
    T("+3V3", F, "sig_w", [pad("C3", 1), (5.2, 12.2), pad("C7", 1)])
    # TP2 stub. GND and VBAT both have a pour and pick their test point up for
    # free; 3V3 has neither, so it needs 4mm of copper to reach the north
    # plate. Worth it: 3V3 is the rail that was actually in doubt during
    # bring-up, and the only way to read it then was to back-probe a header
    # socket with the module sitting in it.
    T("+3V3", F, "sig_w", [pad("C7", 1), pad("TP2", 1)])
    T("+3V3", F, "sig_w", [pad("C3", 1), (2.6, 11.7), (1.16, 11.4),
                           pad("U2", 8)])
    # AP_CS ties to VDDIO (pin 5) through the package centre — 0.15mm
    T("+3V3", F, "fine_w", [pad("U2", 12), (0.62, 9.9), (0.0, 10.5),
                            (-0.55, 10.65), pad("U2", 5)])

    # ---------------- VBAT: bottom bulk cap into the top pour -------------
    _c1x, _c1y = pad("C1", 1)
    _v1 = (_c1x + 0.0, _c1y + 2.4)
    _v2 = (_c1x + 1.4, _c1y + 2.2)
    T("VBAT", B, "pwr_w", [(_c1x, _c1y), _v1])
    T("VBAT", B, "pwr_w", [(_c1x, _c1y), _v2])
    V("VBAT", *_v1)
    V("VBAT", *_v2)

    # ---------------- GND stitching ---------------------------------------
    gnd = [
        ("C2", 2, [], (-3.7, 10.2)),
        ("C3", 2, [(4.35, 10.1)], (3.6, 10.4)),
        ("C4", 2, [], (-5.75, 10.0)),
        ("C6", 2, [], (7.5, 4.6)),
        ("C7", 2, [], (8.6, 9.3)),
        ("C8", 2, [], (20.2, -11.0)),
        ("R12", 2, [], (19.6, -4.0)),
        # NOTE: Q source stubs are NOT in this list — they carry the full
        # motor current and are handled separately below.
        # R5-R8 (gate pulldowns) are handled arm-aware below: their old
        # fixed vias put R6's inside the camera-hole copper keepout.
        ("U2", 1, [(-2.5, 9.6), (-3.3, 10.0)], (-3.7, 10.2)),  # shares C2's
        ("U2", 6, [(0.0, 12.5)], (0.3, 13.15)),
        ("U2", 7, [(0.4, 12.3)], (0.3, 13.15)),
        ("U2", 9, [(2.4, 10.45)], (3.6, 10.4)),     # shares C3's via
        ("LED1", 1, [], AP(2, 32.9, 3.3)),
        ("LED2", 1, [], (5.4, 18.6)),
        # REV D power bay grounds, each to its own via on the tab
        ("C14", 2, [], (-4.05, 28.9)),
        ("R17", 2, [], (-9.3, 25.6)),
        ("R15", 2, [], (3.5, 29.3)),
        ("C15", 2, [], (-2.3, 21.95)),

        # rev C arm bypass caps, now top-side: their GROUND pad is stranded in
        # the F.Cu VBAT pour and needs its own via down. Perp 4.6 -- outboard
        # of the cap at 3.4, clear of the flyback via cluster at 1.9, and in
        # the part of the 12mm arm that carries nothing.
        # Arm 2 is the exception, as it is for almost everything on this
        # board. MEASURED, not assumed: LED1_A runs the length of arm 2 at
        # perp 5.00 (the module docstring's "lane +3.9" is where it enters,
        # not where it runs). So the usable band at r=29 is 2.5..4.6 -- above
        # the flyback's VBAT vias at 1.9, below LED1_A at 5.0. A via at 5.1
        # sat directly ON the lane; 4.2 clears it by 0.25mm.
        # Arm 2's via also steps OUT along the arm, to r=30.2. Pulling it in
        # to perp 4.2 to clear LED1_A brought it within 0.15mm of the cap's
        # own VBAT pad at r=28.22 -- the other pad, the one it must NOT touch.
        # r=30.2 sits it beside pad 2 (r=29.78), which is its own net.
        *[(f"C{i + 9}", 2, [], AP(i, 29.2, 4.2) if i == 2 else AP(i, 28.0, 4.6))
          for i in (1, 2, 3, 4)],
    ]
    # ---- FET source: the motor return, same 2.75A as the drain ----------
    # This is the return leg of the motor loop and it is the ONLY path (Q is
    # SMD on F.Cu, the GND pour is on B.Cu). It was previously a 0.3mm stub
    # and a single 0.4mm via — 7x less copper than the 2.0mm drain trace for
    # identical current, and a single point of failure on an airframe that
    # flexes. Now 2.0mm into a 4-via cluster placed hard against the pad,
    # which also shrinks the source loop inductance.
    # Q source sits at arm-local (radial 22.25, perp +0.95); the drain is at
    # perp 0 and the M_SW jog at perp -3.0, so the cluster goes further out
    # along +perp where the arm is empty.
    for i in (1, 2, 3, 4):
        qx, qy = pad(f"Q{i}", 2)
        cxy = AP(i, 21.8, 3.0)
        T("GND", F, "src_w", [(qx, qy), cxy])
        for dr, dp in ((-0.45, -0.45), (0.45, -0.45),
                       (-0.45, 0.45), (0.45, 0.45)):
            V("GND", *AP(i, 21.8 + dr, 3.0 + dp))

    # ---- gate-pulldown grounds, placed relative to their own pad --------
    for i in (1, 2, 3, 4):
        sx, sy = SIGN[i]
        ux, uy = sx * C45, sy * C45
        px, py = -uy, ux
        rx, ry = pad(f"R{i+4}", 2)
        vx, vy = rx - 1.35 * px, ry - 1.35 * py   # >=0.25mm to pad edge
        T("GND", F, "sig_w", [(rx, ry), (vx, vy)])
        V("GND", vx, vy)

    # ---- VBAT ceramic bypass at each FET (belly) ------------------------
    # Pad 2 (GND) lands straight in the B.Cu GND pour — no return routing.
    # Pad 1 (VBAT) gets a via immediately beside it, lifting to the F.Cu
    # VBAT pour. Keeps the bypass loop to a few millimetres.
    for i in (1, 2, 3, 4):
        sx, sy = SIGN[i]
        ux, uy = sx * C45, sy * C45
        px, py = -uy, ux                     # arm perpendicular unit
        vxy = AP(i, 28.0, 1.9)           # beside D's VBAT pad, clear of it
        # rev C: C10-C13 moved from the BELLY to the TOP face, so the B.Cu
        # track that used to carry each cap's VBAT pad up to this via is gone
        # -- the pad now sits directly ON the F.Cu VBAT pour. The via stays,
        # because it serves D{i}'s cathode, not the capacitor. What the caps
        # need instead is a route the other way: their GROUND pad is now
        # stranded in the middle of a VBAT plane and vias down in the GND
        # stitching table above.
        V("VBAT", *vxy)
        # Redundant vias at every flyback cathode. One via per motor was the
        # blocker on the FET source; the same single-point-of-failure then
        # reappeared here when arm 2's pour pinched into an island. Three
        # barrels means a cracked one is not a dead motor.
        for _dr in (-1.5, 1.4):
            V("VBAT", *AP(i, 28.0 + _dr, 1.9))
            T("VBAT", B, "sig_w", [vxy, AP(i, 28.0 + _dr, 1.9)])
        T("VBAT", F, "pwr_w", [pad(f"D{i}", 1), vxy])
        # Explicit VBAT spine down the arm on B.Cu. The F.Cu pour is the
        # nominal path, but the M_SW jog, the flyback pads and (on arm 2)
        # the LED lane pinch it, and a motor losing VBAT in flight is not
        # something to leave to pour topology. This is a deterministic
        # 1.2mm conductor from the plate to each flyback's VBAT pad.
        # entry point differs per arm: each plate corner has its own
        # congestion (M_PWM fan-out, the +3V3 tap, R9/R10, LED_CTRL)
        # Entry is always on the PLATE side of the arm. That matters on
        # arm 2, whose F.Cu pour is severed around radial 23 where the
        # LED1_A lane crosses the source cluster — the spine bridges it.
        pr, pp = {1: (15.0, -1.5), 2: (20.0, -5.0),
                  3: (16.0, -1.5), 4: (20.0, -1.5)}[i]
        pxy = AP(i, pr, pp)
        # REV E: MT pad 1 (VBAT) sits at perp -1.27, so the spine runs out
        # along perp -1.5 and the cathode via cluster joins it across r=28.
        T("VBAT", B, "src_w", [pxy, AP(i, 26.0, -1.5), AP(i, 33.0, -1.5),
                               pad(f"MT{i}", 1)])
        T("VBAT", B, "pwr_w", [vxy, AP(i, 28.0, -1.5)])
        V("VBAT", *pxy)

    # REV D: the waist GND pocket and its F.Cu bridge are gone with J4. The
    # pocket is now a no-fill rule area (gen_pcb "waist-pocket-nofill"); C6's
    # ground reaches the main B.Cu pour through its own via at (7.5, 4.6).

    seen = set()
    for ref, num, stub, (vx, vy) in gnd:
        pts = [pad(ref, num)] + stub
        if pts[-1] != (vx, vy):
            pts.append((vx, vy))
        T("GND", F, "sig_w", pts)
        if (vx, vy) not in seen:
            V("GND", vx, vy)
            seen.add((vx, vy))

    # ---------------- emit -------------------------------------------------
    for net, layer, wkey, pts in tracks:
        for a, b in zip(pts, pts[1:]):
            if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6:
                continue
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(P(*a))
            t.SetEnd(P(*b))
            t.SetWidth(FromMM(FAB[wkey]))
            t.SetLayer(layer)
            t.SetNet(nets[net])
            board.Add(t)
    for net, x, y in vias:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(P(x, y))
        v.SetDrill(FromMM(FAB["via_drill"]))
        v.SetWidth(FromMM(FAB["via_dia"]))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(nets[net])
        board.Add(v)
