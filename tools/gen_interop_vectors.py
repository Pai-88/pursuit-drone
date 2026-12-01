#!/usr/bin/env python3
"""Capture real Python-generated packets as C test vectors.

The firmware and the vision stack each have their own tests, and
gen_protocol_header.py asserts their struct sizes agree. None of that proves
they interoperate: field ORDER can differ while sizes match, endianness can be
right in one direction and wrong in the other, and a CRC computed over a
different byte range on each side is self-consistent within each language and
rejects everything across the link.

Every one of those bugs passes both suites and fails on the first flight.

So this writes actual bytes from vision/pursuit/protocol.py into a header the
firmware tests parse with the code the aircraft will run:

  INTEROP_VECTORS        laptop commands (protocol version 2)
  ONBOARD_CMD_VECTORS    MaixCAM commands (version 3), payload and framed
  ONBOARD_TELEM_VECTORS  companion telemetry (version 3): the SI values the
                         companion holds, the bytes protocol.py packs from
                         them, and the wire integers, so the C side can show
                         it packs the same bytes from the same values
  TOF_VECTORS            ToF frames (version 3), the same way

For the telemetry the generator also reproduces the C conversion in float32
(the companion multiplies and rounds in single precision) and refuses a value
where that would round differently from protocol.py, so a vector can never
fail on a rounding tie instead of a real disagreement.

    python3 tools/gen_interop_vectors.py            # write the vectors
    python3 tools/gen_interop_vectors.py --check    # verify only

Re-run it whenever the protocol changes, then `pio test -e native`.
"""
from __future__ import annotations

import math
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "vision"))

from pursuit import protocol as P                                   # noqa: E402
from pursuit.protocol import (CMD_SIZE, FLAG_ALT_HOLD,              # noqa: E402
                              FLAG_ARMED, FLAG_FAILSAFE, FLAG_LOCKED,
                              FLAG_REQ_HOLD, FLAG_REQ_LAND, LIGHT_LOCKED,
                              LIGHT_SEARCHING, LIGHT_UNSURE, Command,
                              OnboardCommand, OnboardTelemetry, TofFrame,
                              Zone)

OUT = os.path.join(ROOT, "firmware", "test", "test_interop",
                   "interop_vectors.h")

# One per interesting state the aircraft can be commanded into, plus a
# deliberately out-of-range one to prove the firmware clamps rather than
# trusting the sender.
CASES = [
    ("armed_hover", Command(seq=1, t_ms=100, alt_sp=1.20,
                            flags=FLAG_ARMED | FLAG_ALT_HOLD,
                            light=LIGHT_SEARCHING)),
    # Status light (protocol v2): a non-default colour, so a swapped r/b
    # byte order shows up as a wrong value rather than a coincidence.
    ("armed_locked", Command(seq=2, t_ms=133, roll=1.5, pitch=-2.25,
                             yaw_rate=45.0, alt_sp=1.40,
                             flags=FLAG_ARMED | FLAG_ALT_HOLD | FLAG_LOCKED,
                             light=LIGHT_LOCKED, light_rgb=(0x12, 0xC8, 0x7F))),
    ("failsafe", Command(seq=3, t_ms=166, alt_sp=1.40,
                         flags=FLAG_ARMED | FLAG_ALT_HOLD | FLAG_FAILSAFE,
                         light=LIGHT_UNSURE)),
    ("disarmed", Command(seq=4, t_ms=199, alt_sp=1.40, flags=FLAG_ALT_HOLD)),
    ("manual", Command(seq=5, t_ms=232, roll=10.0, pitch=-14.0,
                       yaw_rate=-120.0, alt_sp=0.65, flags=FLAG_ARMED)),
    ("extreme", Command(seq=6, t_ms=265, roll=900.0, pitch=-900.0,
                        yaw_rate=9000.0, alt_sp=50.0,
                        flags=FLAG_ARMED | FLAG_ALT_HOLD)),
]

FLY = FLAG_ARMED | FLAG_ALT_HOLD
TARGET = (0x12, 0xC8, 0x7F)

# --- onboard commands: the MaixCAM's packets ----------------------------------
# Synthetic values. The clock is about a minute after the MaixCAM booted, the
# frames about 45 ms old when sent, except where a case says otherwise.
ONBOARD_CMDS = [
    ("follow_locked", OnboardCommand(
        seq=101, t_ms=60000, exposure_ms=59955, frame=1800, roll=1.5,
        pitch=-2.25, yaw_rate=45.0, alt_sp=0.8, flags=FLY | FLAG_LOCKED,
        light=LIGHT_LOCKED, light_rgb=TARGET)),
    ("searching", OnboardCommand(
        seq=102, t_ms=60033, exposure_ms=59990, frame=1801, yaw_rate=-20.0,
        alt_sp=0.8, flags=FLY, light=LIGHT_SEARCHING)),
    ("hold_gesture", OnboardCommand(
        seq=103, t_ms=60066, exposure_ms=60022, frame=1802, alt_sp=0.8,
        flags=FLY | FLAG_LOCKED | FLAG_REQ_HOLD, light=LIGHT_LOCKED,
        light_rgb=TARGET)),
    # Both gesture bits: LAND wins.
    ("land_gesture", OnboardCommand(
        seq=104, t_ms=60100, exposure_ms=60055, frame=1803, alt_sp=0.8,
        flags=FLY | FLAG_LOCKED | FLAG_REQ_HOLD | FLAG_REQ_LAND,
        light=LIGHT_LOCKED, light_rgb=TARGET)),
    ("target_lost", OnboardCommand(
        seq=105, t_ms=60133, exposure_ms=60088, frame=1804, alt_sp=0.8,
        flags=FLY | FLAG_FAILSAFE, light=LIGHT_UNSURE)),
    # Well formed, and its frame was 180 ms old when sent: over the 150 ms
    # frame-age limit, so the companion must hold, whatever the sequence.
    ("stale_frame", OnboardCommand(
        seq=106, t_ms=60300, exposure_ms=60120, frame=1805, roll=2.0,
        pitch=3.0, yaw_rate=10.0, alt_sp=0.8, flags=FLY | FLAG_LOCKED,
        light=LIGHT_LOCKED, light_rgb=TARGET)),
    # The MaixCAM's clock wrapped between exposure and send (36 ms apart),
    # and the frame counter is at its last value before wrapping.
    ("clock_wrap", OnboardCommand(
        seq=107, t_ms=20, exposure_ms=0xFFFFFFF0, frame=0xFFFFFFFF,
        alt_sp=0.8, flags=FLY, light=LIGHT_SEARCHING)),
    ("released", OnboardCommand(
        seq=108, t_ms=60366, exposure_ms=60321, frame=1807, alt_sp=0.8,
        flags=FLAG_ALT_HOLD)),
    ("extreme", OnboardCommand(
        seq=109, t_ms=60400, exposure_ms=60355, frame=1808, roll=900.0,
        pitch=-900.0, yaw_rate=9000.0, alt_sp=50.0, flags=FLY)),
]

# --- onboard telemetry: what the companion sends --------------------------------
GROUND_ST = (P.ST_FC_ALIVE | P.ST_FC_BOXES | P.ST_LATCHED | P.ST_ACC_LEARNED
             | P.ST_ATT_VALID | P.ST_VBAT_VALID | P.ST_ARMING_HELD
             | P.ST_WIFI_ON)
FLYING_ST = (P.ST_FC_ARMED | P.ST_FC_OVERRIDE | P.ST_FC_ALIVE | P.ST_FC_BOXES
             | P.ST_ACC_LEARNED | P.ST_HEIGHT_VALID | P.ST_FLOW_VALID
             | P.ST_ATT_VALID | P.ST_VBAT_VALID)
UART_INFO = P.SRC_UART | P.INFO_UART_ALIVE
WIFI_INFO = P.SRC_WIFI | P.INFO_WIFI_ALIVE

ONBOARD_TELEMS = [
    ("ground_idle", 0x00, OnboardTelemetry(
        seq=1, clock_ms=5000, echo_t_ms=0, echo_age_ms=0, mode=P.MODE_IDLE,
        reason=P.REASON_FC_DISARMED, roll_deg=0.4, pitch_deg=-0.6,
        yaw_deg=271.5, vbat_v=4.12, ibat_a=0.35,
        front=Zone(P.ZONE_VALID, 2900), rear=Zone(P.ZONE_ABSENT, 0),
        status=GROUND_ST, shield=P.SHIELD_REAR_BLIND, source=P.SRC_NONE,
        light=P.SHOW_GROUND, temp_c=41, lq=100, land_in_s=None, fc_hz=50)),
    # Values between wire units, so the bytes also pin the rounding.
    ("follow", UART_INFO, OnboardTelemetry(
        seq=2048, clock_ms=61234, echo_t_ms=60000, echo_age_ms=7,
        mode=P.MODE_FOLLOW, reason=P.REASON_NONE, height_m=0.6107,
        vz_mps=-0.0456, vx_mps=1.2344, vy_mps=-0.0876, roll_deg=1.537,
        pitch_deg=6.404, yaw_deg=12.257, vbat_v=3.8744, ibat_a=8.4237,
        throttle=0.5123, range_m=0.6274, front=Zone(P.ZONE_VALID, 3020),
        rear=Zone(P.ZONE_ABSENT, 0), status=FLYING_ST,
        shield=P.SHIELD_REAR_BLIND, source=P.SRC_UART, light=P.SHOW_LOCKED,
        temp_c=52, lq=99, land_in_s=None, fc_hz=50)),
    # A person inside 1.2 m and no rear sensor: hold, then land, with the
    # countdown running.
    ("keepout_land", UART_INFO, OnboardTelemetry(
        seq=2101, clock_ms=62300, echo_t_ms=61980, echo_age_ms=12,
        mode=P.MODE_HOLD, reason=P.REASON_KEEPOUT_LAND, height_m=0.58,
        vz_mps=-0.12, vx_mps=-0.31, vy_mps=0.05, roll_deg=-2.5,
        pitch_deg=-3.75, yaw_deg=350.0, vbat_v=3.81, ibat_a=7.9,
        throttle=0.468, range_m=0.6, front=Zone(P.ZONE_VALID, 1100),
        rear=Zone(P.ZONE_ABSENT, 0), status=FLYING_ST,
        shield=(P.SHIELD_ACTIVE | P.SHIELD_KEEPOUT | P.SHIELD_HOLD_LAND
                | P.SHIELD_REAR_BLIND),
        source=P.SRC_UART, light=P.SHOW_ALERT, temp_c=53, lq=97,
        land_in_s=1.6, fc_hz=49)),
    # The optional rear sensor fitted and clear: backing away.
    ("backing_away", UART_INFO, OnboardTelemetry(
        seq=2102, clock_ms=62320, echo_t_ms=62290, echo_age_ms=3,
        mode=P.MODE_FOLLOW, reason=P.REASON_KEEPOUT, height_m=0.6,
        vz_mps=0.01, vx_mps=-0.42, vy_mps=0.0, roll_deg=0.25,
        pitch_deg=-4.5, yaw_deg=180.0, vbat_v=3.79, ibat_a=8.1,
        throttle=0.49, range_m=0.611, front=Zone(P.ZONE_VALID, 1150),
        rear=Zone(P.ZONE_VALID, 2450), status=FLYING_ST,
        shield=(P.SHIELD_ACTIVE | P.SHIELD_SPEED_CAP | P.SHIELD_KEEPOUT
                | P.SHIELD_BACKING),
        source=P.SRC_UART, light=P.SHOW_UNSURE, temp_c=54, lq=100,
        land_in_s=None, fc_hz=50)),
    # Every field at or past its limit: the wire saturates rather than wraps.
    ("saturating", WIFI_INFO, OnboardTelemetry(
        seq=0xFFFFFFFF, clock_ms=0xFFFFFFFE, echo_t_ms=0xFFFFFF00,
        echo_age_ms=255, mode=P.MODE_HANDBACK, reason=P.REASON_HANDBACK,
        height_m=40.0, vz_mps=-50.0, vx_mps=99.0, vy_mps=-99.0,
        roll_deg=400.0, pitch_deg=-400.0, yaw_deg=-90.0, vbat_v=70.0,
        ibat_a=-400.0, throttle=1.7, range_m=80.0,
        front=Zone(P.ZONE_BLIND, 0), rear=Zone(P.ZONE_BLIND, 0),
        status=(P.ST_LATCHED | P.ST_BATT_CAP | P.ST_BATT_LAND
                | P.ST_FRAME_STALE),
        shield=(P.SHIELD_FRONT_BLIND | P.SHIELD_REAR_BLIND
                | P.SHIELD_NO_FLOW),
        source=P.SRC_WIFI, light=P.SHOW_HANDBACK, temp_c=P.TEMP_UNKNOWN,
        lq=P.LQ_UNKNOWN, land_in_s=99.0, fc_hz=255)),
]


# --- ToF frames ------------------------------------------------------------------
# The front sensor's 4 x 4 zones (P.TOF_ROWS x P.TOF_COLS), row 0 the top of
# the view, column 0 the aircraft's left. A NO_RETURN carries the guaranteed
# range it is counted at: 1900 mm for an inner zone and 1800 mm for a corner
# one in the dark, 900 and 850 mm at 5 klux (DS13754 4x4 minimums, tof.h).
def _corner(r: int, c: int) -> bool:
    return r in (0, P.TOF_ROWS - 1) and c in (0, P.TOF_COLS - 1)


def _room():
    """A dark room: a person about 3 m ahead in the middle two columns of
    rows 1 and 2, a far wall beside them, nothing seen above (counted at the
    guaranteed range), the floor in the bottom row with a guard masked in
    each bottom corner, one bad reading (and one past 8191 mm, to show the
    word saturates)."""
    zones = []
    for r in range(P.TOF_ROWS):
        for c in range(P.TOF_COLS):
            if r == 0:
                z = Zone(P.ZONE_NO_RETURN, 1800 if _corner(r, c) else 1900)
            elif r == P.TOF_ROWS - 1:
                z = Zone(P.ZONE_FLOOR, 1390 + 40 * c)
            elif c in (1, 2):
                z = Zone(P.ZONE_VALID, 3010 + 5 * r)
            else:
                z = Zone(P.ZONE_VALID, 3900 + 7 * c)
            zones.append(z)
    bottom = (P.TOF_ROWS - 1) * P.TOF_COLS
    zones[bottom] = Zone(P.ZONE_MASKED, 45)
    zones[bottom + P.TOF_COLS - 1] = Zone(P.ZONE_MASKED, 47)
    zones[1 * P.TOF_COLS + 3] = Zone(P.ZONE_INVALID, 3480)
    zones[0] = Zone(P.ZONE_INVALID, 9000)
    return tuple(zones)


def _window():
    """Bright light (5 klux): most zones see nothing as far as the short
    guaranteed range, one object at 0.9 m in the middle, the floor in the
    bottom row."""
    zones = []
    for r in range(P.TOF_ROWS):
        for c in range(P.TOF_COLS):
            if 1 <= r <= 2 and 1 <= c <= 2:
                zones.append(Zone(P.ZONE_VALID, 900 + 10 * (r - 1) + c))
            elif r == P.TOF_ROWS - 1:
                zones.append(Zone(P.ZONE_FLOOR, 700))
            else:
                zones.append(Zone(P.ZONE_NO_RETURN,
                                  850 if _corner(r, c) else 900))
    return tuple(zones)


TOF_FRAMES = [
    ("room_person", UART_INFO, TofFrame(
        seq=900, clock_ms=61200, flags=P.TOF_FRONT_NEW | P.TOF_FLOOR_MASKED,
        front_guard_mm=1800, rear_guard_mm=0, front_ambient=1,
        rear_ambient=0, rear=Zone(P.ZONE_ABSENT, 0), i2c_errors=3,
        front=_room())),
    ("front_blind_rear_fitted", UART_INFO, TofFrame(
        seq=901, clock_ms=61267, flags=P.TOF_REAR_NEW, front_guard_mm=0,
        rear_guard_mm=1300, front_ambient=0, rear_ambient=40,
        rear=Zone(P.ZONE_VALID, 2200), i2c_errors=17,
        front=tuple(Zone(P.ZONE_BLIND, 0) for _ in range(P.TOF_ZONES)))),
    ("bright_window", WIFI_INFO, TofFrame(
        seq=0xFFFFFFFF, clock_ms=61333,
        flags=P.TOF_FRONT_NEW | P.TOF_REAR_NEW | P.TOF_FLOOR_MASKED,
        front_guard_mm=850, rear_guard_mm=600, front_ambient=40,
        rear_ambient=410, rear=Zone(P.ZONE_NO_RETURN, 600), i2c_errors=0xFFFF,
        front=_window())),
]


# --- the C side's arithmetic, reproduced --------------------------------------------
def _f32(x: float) -> float:
    return struct.unpack("<f", struct.pack("<f", x))[0]


def _c_quantise(x: float, lo: int, hi: int) -> int:
    """pursuit_q_* on a float32 value: saturate, then lroundf."""
    if x >= hi:
        return hi
    if x <= lo:
        return lo
    return P._round_half_away(x)


def _c_scaled(si: float, scale: float, lo: int, hi: int) -> int:
    return _c_quantise(_f32(_f32(si) * _f32(scale)), lo, hi)


def _c_heading(deg: float) -> int:
    d = math.fmod(_f32(deg), 360.0)
    if d < 0.0:
        d = _f32(d + 360.0)
    q = _c_quantise(_f32(d * 100.0), 0, 65535)
    return 0 if q >= 36000 else q


def _c_land_in(seconds) -> int:
    if seconds is None or seconds < 0:
        return P.LAND_IN_NONE
    return min(254, _c_quantise(_f32(_f32(seconds) * 10.0), 0, 255))


TELEM_WIRE = (   # (C field, SI attribute, scale, lo, hi)
    ("height_mm", "height_m", 1000.0, -32768, 32767),
    ("vz_mms", "vz_mps", 1000.0, -32768, 32767),
    ("vx_mms", "vx_mps", 1000.0, -32768, 32767),
    ("vy_mms", "vy_mps", 1000.0, -32768, 32767),
    ("roll_cdeg", "roll_deg", 100.0, -32768, 32767),
    ("pitch_cdeg", "pitch_deg", 100.0, -32768, 32767),
    ("vbat_mv", "vbat_v", 1000.0, 0, 65535),
    ("ibat_ca", "ibat_a", 100.0, -32768, 32767),
    ("throttle_pm", "throttle", 1000.0, 0, 1000),
    ("range_mm", "range_m", 1000.0, 0, 65535),
)


def telemetry_wire(t: OnboardTelemetry) -> dict:
    """The integers protocol.py packed, after checking the C conversion of
    the same SI values gives the same ones."""
    raw = t.pack()
    names = [f.name for f in P.ONBOARD_TELEM_FIELDS]
    packed = dict(zip(names, struct.unpack(P.ONBOARD_TELEM_FORMAT, raw)))
    for cname, attr, scale, lo, hi in TELEM_WIRE:
        c = _c_scaled(getattr(t, attr), scale, lo, hi)
        if c != packed[cname]:
            raise AssertionError(f"{cname}: C would send {c}, protocol.py "
                                 f"{packed[cname]}; pick another value")
    if _c_heading(t.yaw_deg) != packed["yaw_cdeg"]:
        raise AssertionError("yaw_cdeg differs between C and protocol.py")
    if _c_land_in(t.land_in_s) != packed["land_in_ds"]:
        raise AssertionError("land_in_ds differs between C and protocol.py")
    return packed


# --- emitting C ---------------------------------------------------------------------
def _bytes(raw: bytes, per_line: int = 18, indent: str = "        ") -> str:
    rows = [", ".join(f"0x{b:02X}" for b in raw[i:i + per_line])
            for i in range(0, len(raw), per_line)]
    return "{\n" + ",\n".join(indent + r for r in rows) + " }"


def _f(x: float) -> str:
    """A C float literal for exactly the float32 protocol.py puts on the wire."""
    v = _f32(x)
    if not math.isfinite(v):
        raise AssertionError(f"{x!r} is not finite")
    return f"{v!r}f"


def _ints(values, per_line: int = 16, indent: str = "        ") -> str:
    vals = [str(v) for v in values]
    rows = [", ".join(vals[i:i + per_line])
            for i in range(0, len(vals), per_line)]
    return "{\n" + ",\n".join(indent + r for r in rows) + " }"


def _v2_lines() -> list[str]:
    lines = [
        "struct InteropVector {",
        "    const char *name;",
        f"    const uint8_t bytes[{CMD_SIZE}];",
        "    float roll, pitch, yaw_rate, alt_sp;",
        "    uint32_t seq;",
        "    uint8_t flags;",
        "    uint8_t light, light_r, light_g, light_b;",
        "};",
        "",
        "static const InteropVector INTEROP_VECTORS[] = {",
    ]
    for name, cmd in CASES:
        raw = cmd.pack()
        body = ", ".join(f"0x{b:02X}" for b in raw)
        lines += [
            f'    {{ "{name}",',
            f"      {{ {body} }},",
            f"      {cmd.roll}f, {cmd.pitch}f, {cmd.yaw_rate}f, "
            f"{cmd.alt_sp}f,",
            f"      {cmd.seq}u, 0x{cmd.flags:02X},",
            f"      {cmd.light}u, {cmd.light_rgb[0]}u, {cmd.light_rgb[1]}u, "
            f"{cmd.light_rgb[2]}u }},",
        ]
    lines += [
        "};",
        "",
        f"static const int INTEROP_VECTOR_COUNT = {len(CASES)};",
        "",
    ]
    return lines


def _cmd_lines() -> list[str]:
    lines = [
        "/* ---- onboard link (protocol version 3): MaixCAM commands ---- */",
        "struct OnboardCmdVector {",
        "    const char *name;",
        f"    uint8_t bytes[{P.ONBOARD_CMD_SIZE}];",
        f"    uint8_t frame[{P.frame_bytes(P.ONBOARD_CMD_SIZE)}];"
        "      /* framed, INFO 0 */",
        "    uint32_t seq, t_ms, exposure_ms, frame_no;",
        "    uint32_t age_ms;                  /* t_ms - exposure_ms */",
        "    float roll, pitch, yaw_rate, alt_sp;",
        "    uint8_t flags, light, light_r, light_g, light_b;",
        "};",
        "",
        "static const OnboardCmdVector ONBOARD_CMD_VECTORS[] = {",
    ]
    for name, cmd in ONBOARD_CMDS:
        raw = cmd.pack()
        if OnboardCommand.unpack(raw).frame_age_ms != cmd.frame_age_ms:
            raise AssertionError(f"{name}: frame age does not round-trip")
        lines += [
            f'    {{ "{name}",',
            f"      {_bytes(raw)},",
            f"      {_bytes(P.encode_frame(raw, 0))},",
            f"      {cmd.seq}u, {cmd.t_ms}u, {cmd.exposure_ms}u, "
            f"{cmd.frame}u, {cmd.frame_age_ms}u,",
            f"      {_f(cmd.roll)}, {_f(cmd.pitch)}, {_f(cmd.yaw_rate)}, "
            f"{_f(cmd.alt_sp)},",
            f"      0x{cmd.flags:02X}, {cmd.light}u, {cmd.light_rgb[0]}u, "
            f"{cmd.light_rgb[1]}u, {cmd.light_rgb[2]}u }},",
        ]
    lines += [
        "};",
        "",
        f"static const int ONBOARD_CMD_VECTOR_COUNT = {len(ONBOARD_CMDS)};",
        "",
    ]
    return lines


def _telem_lines() -> list[str]:
    lines = [
        "/* ---- onboard link: companion telemetry ---- */",
        "struct OnboardTelemVector {",
        "    const char *name;",
        f"    uint8_t bytes[{P.ONBOARD_TELEM_SIZE}];",
        f"    uint8_t frame[{P.frame_bytes(P.ONBOARD_TELEM_SIZE)}];",
        "    uint8_t info;                     /* INFO of the frame */",
        "    /* what the companion holds */",
        "    uint32_t seq, clock_ms, echo_t_ms;",
        "    uint8_t echo_age_ms, mode, reason;",
        "    float height_m, vz_mps, vx_mps, vy_mps, roll_deg, pitch_deg, "
        "yaw_deg;",
        "    float vbat_v, ibat_a, throttle, range_m;",
        "    float land_in_s;                  /* < 0: no countdown */",
        "    uint8_t front_state;",
        "    uint16_t front_mm;",
        "    uint8_t rear_state;",
        "    uint16_t rear_mm;",
        "    uint16_t status;",
        "    uint8_t shield, source, light;",
        "    int8_t temp_c;",
        "    uint8_t lq, fc_hz;",
        "    /* the wire integers protocol.py packed from them */",
        "    int16_t height_mm, vz_mms, vx_mms, vy_mms, roll_cdeg, "
        "pitch_cdeg;",
        "    uint16_t yaw_cdeg, vbat_mv;",
        "    int16_t ibat_ca;",
        "    uint16_t throttle_pm, range_mm;",
        "    uint8_t land_in_ds;",
        "};",
        "",
        "static const OnboardTelemVector ONBOARD_TELEM_VECTORS[] = {",
    ]
    for name, info, t in ONBOARD_TELEMS:
        raw = t.pack()
        w = telemetry_wire(t)
        land = -1.0 if t.land_in_s is None else t.land_in_s
        lines += [
            f'    {{ "{name}",',
            f"      {_bytes(raw)},",
            f"      {_bytes(P.encode_frame(raw, info))},",
            f"      0x{info:02X},",
            f"      {t.seq}u, {t.clock_ms}u, {t.echo_t_ms}u,",
            f"      {t.echo_age_ms}u, {t.mode}u, {t.reason}u,",
            f"      {_f(t.height_m)}, {_f(t.vz_mps)}, {_f(t.vx_mps)}, "
            f"{_f(t.vy_mps)}, {_f(t.roll_deg)}, {_f(t.pitch_deg)}, "
            f"{_f(t.yaw_deg)},",
            f"      {_f(t.vbat_v)}, {_f(t.ibat_a)}, {_f(t.throttle)}, "
            f"{_f(t.range_m)},",
            f"      {_f(land)},",
            f"      {t.front.state}u, {t.front.mm}u, {t.rear.state}u, "
            f"{t.rear.mm}u,",
            f"      0x{t.status:04X},",
            f"      0x{t.shield:02X}, {t.source}u, {t.light}u,",
            f"      {t.temp_c},",
            f"      {t.lq}u, {t.fc_hz}u,",
            f"      {w['height_mm']}, {w['vz_mms']}, {w['vx_mms']}, "
            f"{w['vy_mms']}, {w['roll_cdeg']}, {w['pitch_cdeg']},",
            f"      {w['yaw_cdeg']}u, {w['vbat_mv']}u,",
            f"      {w['ibat_ca']},",
            f"      {w['throttle_pm']}u, {w['range_mm']}u,",
            f"      {w['land_in_ds']}u }},",
        ]
    lines += [
        "};",
        "",
        f"static const int ONBOARD_TELEM_VECTOR_COUNT = "
        f"{len(ONBOARD_TELEMS)};",
        "",
    ]
    return lines


def _tof_lines() -> list[str]:
    lines = [
        "/* ---- onboard link: ToF frames ---- */",
        "struct TofVector {",
        "    const char *name;",
        f"    uint8_t bytes[{P.TOF_SIZE}];",
        f"    uint8_t frame[{P.frame_bytes(P.TOF_SIZE)}];",
        "    uint8_t info;",
        "    uint32_t seq, clock_ms;",
        "    uint8_t flags;",
        "    uint16_t front_guard_mm, rear_guard_mm, front_ambient, "
        "rear_ambient, i2c_errors;",
        "    uint8_t rear_state;",
        "    uint16_t rear_mm;",
        f"    uint8_t state[{P.TOF_ZONES}];             /* front zones, "
        "row-major */",
        f"    uint16_t mm[{P.TOF_ZONES}];               /* before the word "
        "saturates at 8191 */",
        "};",
        "",
        "static const TofVector TOF_VECTORS[] = {",
    ]
    for name, info, f in TOF_FRAMES:
        raw = f.pack()
        TofFrame.unpack(raw)
        lines += [
            f'    {{ "{name}",',
            f"      {_bytes(raw)},",
            f"      {_bytes(P.encode_frame(raw, info))},",
            f"      0x{info:02X},",
            f"      {f.seq}u, {f.clock_ms}u,",
            f"      0x{f.flags:02X},",
            f"      {f.front_guard_mm}u, {f.rear_guard_mm}u, "
            f"{f.front_ambient}u, {f.rear_ambient}u, {f.i2c_errors}u,",
            f"      {f.rear.state}u, {f.rear.mm}u,",
            f"      {_ints(z.state for z in f.front)},",
            f"      {_ints(z.mm for z in f.front)} }},",
        ]
    lines += [
        "};",
        "",
        f"static const int TOF_VECTOR_COUNT = {len(TOF_FRAMES)};",
        "",
    ]
    return lines


def render() -> str:
    """The whole vectors header, as main() writes it."""
    lines = [
        "/* GENERATED by tools/gen_interop_vectors.py: do not edit.",
        " *",
        " * Real packets produced by the Python side",
        " * (vision/pursuit/protocol.py), captured as bytes so the firmware",
        " * tests can prove the two implementations actually interoperate,",
        " * not merely that their struct sizes agree. The onboard vectors",
        " * also carry the same packets framed (A5 5A, LEN, INFO, payload,",
        " * FCRC) as the MaixCAM sends and expects them on the UART.",
        " * The values are synthetic.",
        " */",
        "#ifndef PURSUIT_INTEROP_VECTORS_H",
        "#define PURSUIT_INTEROP_VECTORS_H",
        "",
        "#include <stdint.h>",
        "",
    ]
    lines += _v2_lines()
    lines += _cmd_lines()
    lines += _telem_lines()
    lines += _tof_lines()
    lines += ["#endif"]
    return "\n".join(lines) + "\n"


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="verify the vectors on disk are current")
    args = ap.parse_args()
    text = render()

    if args.check:
        current = open(OUT).read() if os.path.exists(OUT) else None
        if current != text:
            print(f"STALE   {os.path.relpath(OUT, ROOT)}: rerun "
                  f"tools/gen_interop_vectors.py")
            return 1
        print(f"ok      {os.path.relpath(OUT, ROOT)} is current")
        return 0

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as fh:
        fh.write(text)

    print(f"wrote {len(CASES)} laptop, {len(ONBOARD_CMDS)} onboard command, "
          f"{len(ONBOARD_TELEMS)} telemetry and {len(TOF_FRAMES)} ToF vectors "
          f"-> {os.path.relpath(OUT, ROOT)}")
    for name, cmd in CASES:
        print(f"  {name:24} {cmd.pack().hex()}")
    for name, cmd in ONBOARD_CMDS:
        print(f"  {name:24} {P.encode_frame(cmd.pack()).hex()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
