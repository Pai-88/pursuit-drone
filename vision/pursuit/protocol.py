"""Wire formats of the two links into the companion (the XIAO ESP32-S3).

  laptop link   laptop <-> companion over UDP (ports 14550 / 14551),
                protocol version 2: `Command` (34 bytes) and `Telemetry`
                (38 bytes). The bench source and the fallback follow path.
  onboard link  MaixCAM Lite <-> companion over a UART at 460800 8N1,
                protocol version 3: `OnboardCommand` (42 bytes, 30 Hz),
                `OnboardTelemetry` (55 bytes, 50 Hz) and `TofFrame`
                (58 bytes, 30 Hz, the front sensor's 4 x 4 zones), each
                inside the A5 5A frame.

Raw floats over UDP would be the obvious thing and it is a genuinely bad idea
on an aircraft. UDP delivers packets corrupted, duplicated, reordered and late,
and every one of those failure modes has a specific consequence here:

  corrupted   a flipped exponent bit turns a 3 deg/s yaw into 3e38 deg/s
  reordered   a stale packet overwrites a newer command
  duplicated  harmless, but indistinguishable from a stuck sender
  late        the subject has moved; the command is for where they were

So every packet carries magic + version + sequence + CRC16, and the receiver
drops anything that fails a check. Sequence numbers make staleness detectable;
the timestamp makes latency measurable; the CRC makes corruption loud. A UART
adds two more: it has no packet boundaries, and a frozen camera pipeline can
keep sending fresh sequence numbers. The frame (sync word, length, frame CRC)
answers the first; the exposure stamp in every onboard command answers the
second (FRONTIER_2026-11-21.md section 2.5, item 4).

Byte order is little-endian to match the ESP32, so the firmware can memcpy the
struct instead of byte-swapping in the hot path. `gen_protocol_header.py`
emits the matching C header. For the laptop link it keeps its own field table
(C types, names, comments) and checks that table against the format strings
below field by field (type, order and byte offset), so the two cannot drift
silently. For the onboard link this module is the only description: the field
tables below carry the type, unit and scale of every field, the format strings
are derived from them, and the generator writes the C structs from the same
tables.
"""
from __future__ import annotations

import math
import struct
from dataclasses import dataclass, field
from typing import List, NamedTuple, Optional, Tuple

# Version 2 (2026-11-18): the command carries the status light (what the
# person being followed is shown) and its colour; telemetry echoes the light
# pattern the companion actually drives and the XIAO's chip temperature.
# The laptop link stays on version 2. The onboard link is version 3
# (ONBOARD_VERSION, below).
PROTOCOL_VERSION = 2

CMD_MAGIC = 0x5031          # 'P1'
TELEM_MAGIC = 0x5054        # 'PT'

CMD_FORMAT = "<HBBIIffffBBBBH"
TELEM_FORMAT = "<HBBIIfffffHBbH"

CMD_SIZE = struct.calcsize(CMD_FORMAT)          # 34
TELEM_SIZE = struct.calcsize(TELEM_FORMAT)      # 38

# --- command flags ---------------------------------------------------------
FLAG_ARMED = 1 << 0         # operator is holding the arm control
FLAG_LOCKED = 1 << 1        # vision has a confirmed target
FLAG_ALT_HOLD = 1 << 2      # alt_sp is metres; otherwise it is throttle 0..1
FLAG_FAILSAFE = 1 << 3      # vision has given up: hold level, do not steer

# --- vehicle states --------------------------------------------------------
STATE_BOOT, STATE_IDLE, STATE_ARMED = 0, 1, 2
STATE_FLYING, STATE_FAILSAFE, STATE_LANDING = 3, 4, 5
# Brushless companion only: it has gone silent on purpose and Betaflight has
# given the sticks back to the pilot. Added at the end so 0..5 keep their codes.
STATE_HANDBACK = 6

# --- status light: what the laptop CLAIMS (command.light) --------------------
# The companion has the last word: it shows
# this only while its own state allows (firmware/src/companion/status_light.cpp),
# and LOCKED only in FOLLOW with a fresh command that also carries FLAG_LOCKED.
LIGHT_NONE = 0          # no opinion (treated as SEARCHING)
LIGHT_SEARCHING = 1     # no confirmed target
LIGHT_LOCKED = 2        # following the enrolled person; light_rgb = their colour
LIGHT_UNSURE = 3        # coasting, ambiguous, or vision stalled
LIGHT_PILOT = 4         # an operator is steering (MANUAL / ASSIST), not following

LIGHT_NAMES = {
    LIGHT_NONE: "NONE", LIGHT_SEARCHING: "SEARCHING", LIGHT_LOCKED: "LOCKED",
    LIGHT_UNSURE: "UNSURE", LIGHT_PILOT: "PILOT",
}

# --- status light: what the companion SHOWS (telemetry.light) ---------------
SHOW_OFF = 0            # strip dark (no driver, or before the first decision)
SHOW_GROUND = 1         # dim white, steady: on the ground, flight controller disarmed
SHOW_SEARCHING = 2      # soft white breathing
SHOW_LOCKED = 3         # steady, the target's colour
SHOW_UNSURE = 4         # steady amber
SHOW_PILOT = 5          # white, every other LED: a person is steering it
SHOW_ALERT = 6          # red slow pulse: link lost, HOLD, DESCEND, BLIND_LAND
SHOW_BATTERY = 7        # red fast blink: battery cap or battery landing
SHOW_HANDBACK = 8       # solid red: the pilot's radio has the sticks

SHOW_NAMES = {
    SHOW_OFF: "OFF", SHOW_GROUND: "GROUND", SHOW_SEARCHING: "SEARCHING",
    SHOW_LOCKED: "LOCKED", SHOW_UNSURE: "UNSURE", SHOW_PILOT: "PILOT",
    SHOW_ALERT: "ALERT", SHOW_BATTERY: "BATTERY", SHOW_HANDBACK: "HANDBACK",
}

# Telemetry temp_c when the companion has no reading.
TEMP_UNKNOWN = -128

STATE_NAMES = {
    STATE_BOOT: "BOOT", STATE_IDLE: "IDLE", STATE_ARMED: "ARMED",
    STATE_FLYING: "FLYING", STATE_FAILSAFE: "FAILSAFE",
    STATE_LANDING: "LANDING", STATE_HANDBACK: "HANDBACK",
}


def _crc16_table() -> Tuple[int, ...]:
    table = []
    for byte in range(256):
        crc = byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 \
                else (crc << 1) & 0xFFFF
        table.append(crc)
    return tuple(table)


_CRC16_TABLE = _crc16_table()


def crc16_ccitt(data: bytes, seed: int = 0xFFFF) -> int:
    """CRC-16/CCITT-FALSE: poly 0x1021, init 0xFFFF, no reflection.

    Chosen over a checksum because it catches all single- and double-bit
    errors and all bursts up to 16 bits, and over CRC-32 because 2 bytes of a
    34-byte packet is enough at this rate and the ESP32 gets a smaller table.

    Table-driven (one lookup per byte, the same result as the bitwise C
    version in pursuit_link.h): the MaixCAM checks about 5.5 kB/s of frames
    (calc) in Python on a 1 GHz (spec) in-order core, where the bitwise
    loop's eight iterations per byte cost real time.
    """
    crc = seed & 0xFFFF
    table = _CRC16_TABLE
    for byte in data:
        crc = ((crc << 8) & 0xFFFF) ^ table[((crc >> 8) ^ byte) & 0xFF]
    return crc


class ProtocolError(ValueError):
    pass


def _finite(value: float, name: str) -> float:
    """Reject NaN and infinity at the boundary.

    NaN is the dangerous one: it propagates silently through every arithmetic
    operation downstream, compares false against every bound check written as
    `if x > limit`, and would sail through a naive clamp untouched.
    """
    v = float(value)
    if not math.isfinite(v):
        raise ProtocolError(f"{name} is not finite: {value!r}")
    return v


@dataclass
class Command:
    """Laptop -> drone."""
    seq: int = 0
    t_ms: int = 0
    roll: float = 0.0           # deg
    pitch: float = 0.0          # deg
    yaw_rate: float = 0.0       # deg/s
    alt_sp: float = 0.0         # m if FLAG_ALT_HOLD, else throttle 0..1
    flags: int = 0
    light: int = LIGHT_NONE     # LIGHT_*: the laptop's claim about the lock
    light_rgb: tuple = (0, 0, 0)  # target colour for LIGHT_LOCKED; 0,0,0 = companion default

    def pack(self) -> bytes:
        r, g, b = (int(v) & 0xFF for v in self.light_rgb)
        body = struct.pack(
            CMD_FORMAT[:-1],
            CMD_MAGIC, PROTOCOL_VERSION, self.flags & 0xFF,
            self.seq & 0xFFFFFFFF, self.t_ms & 0xFFFFFFFF,
            _finite(self.roll, "roll"), _finite(self.pitch, "pitch"),
            _finite(self.yaw_rate, "yaw_rate"), _finite(self.alt_sp, "alt_sp"),
            self.light & 0xFF, r, g, b,
        )
        return body + struct.pack("<H", crc16_ccitt(body))

    @classmethod
    def unpack(cls, raw: bytes) -> "Command":
        if len(raw) != CMD_SIZE:
            raise ProtocolError(f"expected {CMD_SIZE} bytes, got {len(raw)}")
        (magic, ver, flags, seq, t_ms, roll, pitch, yaw, alt,
         light, r, g, b, crc) = struct.unpack(CMD_FORMAT, raw)
        if magic != CMD_MAGIC:
            raise ProtocolError(f"bad magic 0x{magic:04X}")
        if ver != PROTOCOL_VERSION:
            raise ProtocolError(f"version {ver} != {PROTOCOL_VERSION}")
        if crc != crc16_ccitt(raw[:-2]):
            raise ProtocolError("CRC mismatch")
        for name, value in (("roll", roll), ("pitch", pitch),
                            ("yaw_rate", yaw), ("alt_sp", alt)):
            _finite(value, name)
        return cls(seq=seq, t_ms=t_ms, roll=roll, pitch=pitch,
                   yaw_rate=yaw, alt_sp=alt, flags=flags,
                   light=light, light_rgb=(r, g, b))

    # -- flag helpers --------------------------------------------------------
    @property
    def armed(self) -> bool:
        return bool(self.flags & FLAG_ARMED)

    @property
    def locked(self) -> bool:
        return bool(self.flags & FLAG_LOCKED)

    @property
    def alt_hold(self) -> bool:
        return bool(self.flags & FLAG_ALT_HOLD)

    @property
    def failsafe(self) -> bool:
        return bool(self.flags & FLAG_FAILSAFE)


@dataclass
class Telemetry:
    """Drone -> laptop."""
    seq: int = 0
    t_ms: int = 0
    vbat: float = 0.0           # V
    alt: float = 0.0            # m
    roll: float = 0.0           # deg
    pitch: float = 0.0          # deg
    yaw: float = 0.0            # deg
    loop_hz: int = 0
    state: int = STATE_BOOT
    light: int = SHOW_OFF       # SHOW_*: the pattern the strip is showing
    temp_c: int = TEMP_UNKNOWN  # XIAO chip temperature, whole deg C

    def pack(self) -> bytes:
        body = struct.pack(
            TELEM_FORMAT[:-1],
            TELEM_MAGIC, PROTOCOL_VERSION, self.state & 0xFF,
            self.seq & 0xFFFFFFFF, self.t_ms & 0xFFFFFFFF,
            _finite(self.vbat, "vbat"), _finite(self.alt, "alt"),
            _finite(self.roll, "roll"), _finite(self.pitch, "pitch"),
            _finite(self.yaw, "yaw"), self.loop_hz & 0xFFFF,
            self.light & 0xFF, max(-128, min(127, int(self.temp_c))),
        )
        return body + struct.pack("<H", crc16_ccitt(body))

    @classmethod
    def unpack(cls, raw: bytes) -> "Telemetry":
        if len(raw) != TELEM_SIZE:
            raise ProtocolError(f"expected {TELEM_SIZE} bytes, got {len(raw)}")
        (magic, ver, state, seq, t_ms, vbat, alt, roll, pitch, yaw,
         loop_hz, light, temp_c, crc) = struct.unpack(TELEM_FORMAT, raw)
        if magic != TELEM_MAGIC:
            raise ProtocolError(f"bad magic 0x{magic:04X}")
        if ver != PROTOCOL_VERSION:
            raise ProtocolError(f"version {ver} != {PROTOCOL_VERSION}")
        if crc != crc16_ccitt(raw[:-2]):
            raise ProtocolError("CRC mismatch")
        # A CRC-valid packet can still carry NaN or infinity (a sensor fault
        # upstream of the packer). The roll and pitch go straight into the
        # controller's attitude compensation, where one NaN poisons every
        # filter it touches, so the packet is refused here like a bad CRC.
        for name, value in (("vbat", vbat), ("alt", alt), ("roll", roll),
                            ("pitch", pitch), ("yaw", yaw)):
            _finite(value, name)
        return cls(seq=seq, t_ms=t_ms, vbat=vbat, alt=alt, roll=roll,
                   pitch=pitch, yaw=yaw, loop_hz=loop_hz, state=state,
                   light=light, temp_c=temp_c)

    @property
    def state_name(self) -> str:
        return STATE_NAMES.get(self.state, f"?{self.state}")

    @property
    def light_name(self) -> str:
        return SHOW_NAMES.get(self.light, f"?{self.light}")

    @property
    def temp_known(self) -> bool:
        return self.temp_c != TEMP_UNKNOWN


def is_newer(seq: int, last_seq: int, window: int = 1 << 31) -> bool:
    """Strictly newer, surviving uint32 wraparound.

    Strict matters. An earlier version returned True for `seq == last_seq`,
    which meant an exact duplicate was accepted and re-applied: a live bug
    while the link sent each command several times. It sends one copy now,
    but UDP can still duplicate a packet in transit.

    The wraparound handling is close to theatre at 30Hz (the counter lasts
    about 4.5 years) but it costs one comparison, and the alternative is a
    fault that appears once and can never be reproduced.
    """
    delta = (seq - last_seq) & 0xFFFFFFFF
    return 0 < delta < window


def ticks_diff(later: int, earlier: int) -> int:
    """`later - earlier` for uint32 clocks, as a signed number of ticks.

    Both onboard clocks are uint32 milliseconds and wrap after about 49.7 days
    (calc). The difference is right whenever the two stamps are less than
    about 24.8 days apart (calc), and negative when `later` is in fact the
    earlier one."""
    d = (later - earlier) & 0xFFFFFFFF
    return d - (1 << 32) if d & 0x80000000 else d


# =============================================================================
# The onboard link: MaixCAM Lite <-> companion over the UART, version 3
# =============================================================================
#
# Design: docs/review/FRONTIER_2026-11-21.md sections 2.3 and 2.5, as settled
# by docs/review/DECISIONS_2026-11-22.md (front VL53L5CX in 4x4 at 30 Hz,
# section 4 item 2; an optional rear VL53L1X single zone).
#
# Direction and rate (each a maximum; the sender may send fewer):
#
#   MaixCAM -> companion   OnboardCommand    42 B, 30 Hz, one per processed frame
#   companion -> MaixCAM   OnboardTelemetry  55 B, 50 Hz, one per companion pass
#   companion -> MaixCAM   TofFrame          58 B, 30 Hz, one per front sensor
#                                                 frame (4x4 continuous at
#                                                 30 Hz; UM2884 table 2 allows
#                                                 60 Hz in 4x4, spec)
#
# The ToF frame carries the 16 zones the sensor measures, no more: until
# 22 Nov 2026 it carried 64 (8x8, 154 B at 15 Hz). LEN tells the two apart, so
# a receiver built from the older table drops the new frame as an unknown
# length instead of misreading it; both ends are built from this file.
#
# Every payload travels inside the frame of uart_frame.h, unchanged:
#
#   A5 5A | LEN | INFO | PAYLOAD (LEN bytes) | FCRC lo, hi
#
# LEN is the payload size and names the payload: 42, 55 and 58 are the only
# lengths the onboard link carries, and no two payloads of either link share
# a length. INFO keeps its meaning (companion -> MaixCAM: INFO_* bits saying
# which source is in control; MaixCAM -> companion: 0). FCRC is crc16_ccitt
# over LEN, INFO and the payload.
#
# Clocks. The MaixCAM stamps commands with its own monotonic clock (uint32
# ms); the companion stamps telemetry and ToF frames with its own (millis(),
# uint32 ms). Neither converts. A command's frame age is t_ms - exposure_ms,
# both on the MaixCAM's clock, plus the time since the companion received it.
# Telemetry echoes the last accepted command's t_ms and says how long ago, on
# the companion's clock, it received that command (echo_age_ms), so the
# MaixCAM gets the round trip without the up-to-20 ms (calc) wait for the next
# companion pass, and with it the offset between the two clocks. No sender
# stamps 0: an echo of 0 means no command accepted yet.

ONBOARD_VERSION = 3
TOF_MAGIC = 0x5052          # 'PR'; the command and telemetry keep 'P1' and 'PT'

# A command whose frame is older than this is a frozen pipeline: the companion
# treats it as HOLD (FRONTIER section 2.5, item 4). The MaixCAM also drops its
# ARMED and LOCKED flags once its own pipeline has stalled this long (item 7).
FRAME_AGE_MAX_MS = 150

# --- onboard command flags: bits 0 to 3 are FLAG_* above, same meanings ------
# ARMED from the MaixCAM means "my pipeline is live and I ask to fly"; without
# it the companion lands (SAF-03).
FLAG_REQ_HOLD = 1 << 4      # a gesture asked the aircraft to hold
FLAG_REQ_LAND = 1 << 5      # a gesture asked it to land; wins over REQ_HOLD
ONBOARD_FLAGS_MASK = 0x3F   # bits 6 and 7 must be zero

# --- companion modes (OnboardTelemetry.mode) ---------------------------------
# The companion's own mode, not the coarser STATE_* of the laptop link (which
# reports GROUNDED as IDLE and TAKEOFF as ARMED: review items 15 and 38).
# Same numbers as CompanionMode in firmware/src/companion/companion.h.
MODE_IDLE = 0           # no command yet: neutral sticks, throttle low
MODE_FOLLOW = 1         # flying the vision computer's setpoints
MODE_HOLD = 2           # level, holding height (and position on flow)
MODE_DESCEND = 3        # level, flying down to the floor
MODE_GROUNDED = 4       # landed: throttle low until the operator re-arms
MODE_HANDBACK = 5       # silent: Betaflight has given the pilot the sticks
MODE_TAKEOFF = 6        # open-loop ramp off the floor
MODE_BLIND_LAND = 7     # last few cm, or range lost: ramp to zero

MODE_NAMES = {
    MODE_IDLE: "IDLE", MODE_FOLLOW: "FOLLOW", MODE_HOLD: "HOLD",
    MODE_DESCEND: "DESCEND", MODE_GROUNDED: "GROUNDED",
    MODE_HANDBACK: "HANDBACK", MODE_TAKEOFF: "TAKEOFF",
    MODE_BLIND_LAND: "BLIND_LAND",
}

MODE_DOCS = {
    MODE_IDLE: "no command yet: neutral sticks, throttle low",
    MODE_FOLLOW: "flying the vision computer's setpoints",
    MODE_HOLD: "level, holding height (and position on flow)",
    MODE_DESCEND: "level, flying down to the floor",
    MODE_GROUNDED: "landed: throttle low until the operator re-arms",
    MODE_HANDBACK: "silent: Betaflight has given the pilot the sticks",
    MODE_TAKEOFF: "open-loop ramp off the floor",
    MODE_BLIND_LAND: "last few cm, or range lost: ramp to zero",
}

# The laptop link's state for each mode (companion_telem_state() in
# companion.cpp), so code written against Telemetry.state still reads.
MODE_TO_STATE = {
    MODE_IDLE: STATE_IDLE, MODE_FOLLOW: STATE_FLYING,
    MODE_HOLD: STATE_FAILSAFE, MODE_DESCEND: STATE_LANDING,
    MODE_GROUNDED: STATE_IDLE, MODE_HANDBACK: STATE_HANDBACK,
    MODE_TAKEOFF: STATE_ARMED, MODE_BLIND_LAND: STATE_LANDING,
}

# --- reason codes (OnboardTelemetry.reason) ----------------------------------
# Why the companion is in its mode, or what it is refusing; the most important
# one when several hold (the companion decides the order). Review item 38
# (UX-03) asked for a reason the operator can act on; REASON_TEXT is that
# sentence. Codes are appended, never renumbered.
REASON_NONE = 0
REASON_NO_COMMAND = 1
REASON_FC_SILENT = 2
REASON_FC_DISARMED = 3
REASON_OVERRIDE_OFF = 4
REASON_OVERRIDE_UNKNOWN = 5
REASON_LATCHED = 6
REASON_NOT_LEVEL = 7
REASON_ACC_NOT_LEARNED = 8
REASON_NO_HEIGHT = 9
REASON_TAKEOFF_ABORTED = 10
REASON_LINK_LOST = 11
REASON_FRAME_STALE = 12
REASON_VISION_FAILSAFE = 13
REASON_RELEASED = 14
REASON_HOLD_REQUESTED = 15
REASON_LAND_REQUESTED = 16
REASON_BATTERY_CAP = 17
REASON_BATTERY_LAND = 18
REASON_TOF_BLIND = 19
REASON_TOF_RANGE_SHORT = 20
REASON_KEEPOUT = 21
REASON_KEEPOUT_LAND = 22
REASON_RANGE_LOST = 23
REASON_TIPOVER = 24
REASON_CONTACT = 25
REASON_PROFILE = 26
REASON_GROUND_DISARM = 27
REASON_HANDBACK = 28

REASON_NAMES = {
    REASON_NONE: "NONE", REASON_NO_COMMAND: "NO_COMMAND",
    REASON_FC_SILENT: "FC_SILENT", REASON_FC_DISARMED: "FC_DISARMED",
    REASON_OVERRIDE_OFF: "OVERRIDE_OFF",
    REASON_OVERRIDE_UNKNOWN: "OVERRIDE_UNKNOWN", REASON_LATCHED: "LATCHED",
    REASON_NOT_LEVEL: "NOT_LEVEL", REASON_ACC_NOT_LEARNED: "ACC_NOT_LEARNED",
    REASON_NO_HEIGHT: "NO_HEIGHT", REASON_TAKEOFF_ABORTED: "TAKEOFF_ABORTED",
    REASON_LINK_LOST: "LINK_LOST", REASON_FRAME_STALE: "FRAME_STALE",
    REASON_VISION_FAILSAFE: "VISION_FAILSAFE", REASON_RELEASED: "RELEASED",
    REASON_HOLD_REQUESTED: "HOLD_REQUESTED",
    REASON_LAND_REQUESTED: "LAND_REQUESTED",
    REASON_BATTERY_CAP: "BATTERY_CAP", REASON_BATTERY_LAND: "BATTERY_LAND",
    REASON_TOF_BLIND: "TOF_BLIND", REASON_TOF_RANGE_SHORT: "TOF_RANGE_SHORT",
    REASON_KEEPOUT: "KEEPOUT", REASON_KEEPOUT_LAND: "KEEPOUT_LAND",
    REASON_RANGE_LOST: "RANGE_LOST", REASON_TIPOVER: "TIPOVER",
    REASON_CONTACT: "CONTACT", REASON_PROFILE: "PROFILE",
    REASON_GROUND_DISARM: "GROUND_DISARM", REASON_HANDBACK: "HANDBACK",
}
REASON_COUNT = len(REASON_NAMES)

REASON_TEXT = {
    REASON_NONE: "",
    REASON_NO_COMMAND: "No command from the source in control yet.",
    REASON_FC_SILENT: "Flight controller not answering: check the MSP lead.",
    REASON_FC_DISARMED: "Radio not armed: ARM is off.",
    REASON_OVERRIDE_OFF: "MSP OVERRIDE is off on the radio.",
    REASON_OVERRIDE_UNKNOWN: "MSP OVERRIDE mode not found on the flight "
                             "controller: check its modes.",
    REASON_LATCHED: "Latched: ARM off, then on, before it will take off.",
    REASON_NOT_LEVEL: "Not level on the floor: set it flat and keep it "
                      "still.",
    REASON_ACC_NOT_LEARNED: "Accelerometer scale not learned: keep it still "
                            "for 1 s.",
    REASON_NO_HEIGHT: "No height from the range sensor.",
    REASON_TAKEOFF_ABORTED: "Take-off aborted: no height within 3 s.",
    REASON_LINK_LOST: "No valid command for 400 ms: holding, then landing.",
    REASON_FRAME_STALE: "Camera frame older than 150 ms: holding.",
    REASON_VISION_FAILSAFE: "Target lost: holding, then landing.",
    REASON_RELEASED: "The vision computer dropped ARM: landing.",
    REASON_HOLD_REQUESTED: "Hold gesture: holding.",
    REASON_LAND_REQUESTED: "Land gesture: landing.",
    REASON_BATTERY_CAP: "Battery low: throttle capped.",
    REASON_BATTERY_LAND: "Battery flat: landing.",
    REASON_TOF_BLIND: "A range sensor is silent: that side is blind, "
                      "arming held.",
    REASON_TOF_RANGE_SHORT: "Too bright for the range sensors to see far "
                            "enough: arming held.",
    REASON_KEEPOUT: "Something within 1.5 m in front: no forward command.",
    REASON_KEEPOUT_LAND: "Something within 1.2 m and nothing clear behind: "
                         "holding, then landing.",
    REASON_RANGE_LOST: "Height lost in flight: sinking, then landing.",
    REASON_TIPOVER: "Tipped over: motors stopped.",
    REASON_CONTACT: "Contact detected: landing.",
    REASON_PROFILE: "Flight controller not on PID and rate profile 0: "
                    "throttle refused.",
    REASON_GROUND_DISARM: "Landed and disarmed by the companion: ARM off, "
                          "then on, to fly again.",
    REASON_HANDBACK: "The pilot has the sticks.",
}
if sorted(REASON_NAMES) != list(range(REASON_COUNT)) \
        or sorted(REASON_TEXT) != sorted(REASON_NAMES):
    raise AssertionError("reason codes must run 0 to REASON_COUNT - 1, "
                         "each with a sentence")

# --- status bits (OnboardTelemetry.status) -----------------------------------
ST_FC_ARMED = 1 << 0        # Betaflight reports armed (MSP_STATUS)
ST_FC_OVERRIDE = 1 << 1     # MSP OVERRIDE mode active (the pilot's switch)
ST_FC_ALIVE = 1 << 2        # a reply from Betaflight within 150 ms
ST_FC_BOXES = 1 << 3        # MSP OVERRIDE's mode bit found through MSP_BOXIDS
ST_LATCHED = 1 << 4         # no thrust until the operator's ARM off, then on
ST_ACC_LEARNED = 1 << 5     # accelerometer counts per g learned
ST_HEIGHT_VALID = 1 << 6    # height_mm and vz_mms come from a valid range
ST_HEIGHT_RAW = 1 << 7      # the filter is rejecting samples: height is raw
ST_FLOW_VALID = 1 << 8      # vx_mms and vy_mms are measured (else both 0)
ST_ATT_VALID = 1 << 9       # roll, pitch and yaw are under 100 ms old
ST_VBAT_VALID = 1 << 10     # vbat_mv and ibat_ca are fresh (MSP_ANALOG)
ST_ARMING_HELD = 1 << 11    # the companion holds Betaflight's arming disabled
ST_WIFI_ON = 1 << 12        # the companion's access point is up
ST_BATT_CAP = 1 << 13       # throttle cap below 3.30 V is on
ST_BATT_LAND = 1 << 14      # battery landing below 3.15 V is on
ST_FRAME_STALE = 1 << 15    # the newest command's frame is over 150 ms old

STATUS_NAMES = {
    ST_FC_ARMED: "FC_ARMED", ST_FC_OVERRIDE: "FC_OVERRIDE",
    ST_FC_ALIVE: "FC_ALIVE", ST_FC_BOXES: "FC_BOXES", ST_LATCHED: "LATCHED",
    ST_ACC_LEARNED: "ACC_LEARNED", ST_HEIGHT_VALID: "HEIGHT_VALID",
    ST_HEIGHT_RAW: "HEIGHT_RAW", ST_FLOW_VALID: "FLOW_VALID",
    ST_ATT_VALID: "ATT_VALID", ST_VBAT_VALID: "VBAT_VALID",
    ST_ARMING_HELD: "ARMING_HELD", ST_WIFI_ON: "WIFI_ON",
    ST_BATT_CAP: "BATT_CAP", ST_BATT_LAND: "BATT_LAND",
    ST_FRAME_STALE: "FRAME_STALE",
}

STATUS_DOCS = {
    ST_FC_ARMED: "Betaflight reports armed (MSP_STATUS)",
    ST_FC_OVERRIDE: "MSP OVERRIDE mode active (the pilot's switch)",
    ST_FC_ALIVE: "a reply from Betaflight within 150 ms",
    ST_FC_BOXES: "MSP OVERRIDE's mode bit found through MSP_BOXIDS",
    ST_LATCHED: "no thrust until the operator's ARM off, then on",
    ST_ACC_LEARNED: "accelerometer counts per g learned",
    ST_HEIGHT_VALID: "height_mm and vz_mms come from a valid range",
    ST_HEIGHT_RAW: "the filter is rejecting samples: height is the raw range",
    ST_FLOW_VALID: "vx_mms and vy_mms are measured (else both 0)",
    ST_ATT_VALID: "roll, pitch and yaw are under 100 ms old",
    ST_VBAT_VALID: "vbat_mv and ibat_ca are fresh (MSP_ANALOG)",
    ST_ARMING_HELD: "the companion holds Betaflight's arming disabled",
    ST_WIFI_ON: "the companion's access point is up",
    ST_BATT_CAP: "throttle cap below 3.30 V is on",
    ST_BATT_LAND: "battery landing below 3.15 V is on",
    ST_FRAME_STALE: "the newest command's frame is over 150 ms old",
}

# --- shield bits (OnboardTelemetry.shield): what the shield did this pass ----
# The rules are FRONTIER section 2.5, item 5.
SHIELD_ACTIVE = 1 << 0      # it changed this pass's tilt command
SHIELD_SPEED_CAP = 1 << 1   # an approach speed is at v_max(d) for a sector
SHIELD_KEEPOUT = 1 << 2     # a counted return under 1.5 m in front: no forward
SHIELD_BACKING = 1 << 3     # under 1.2 m with the rear clear: backing away
SHIELD_HOLD_LAND = 1 << 4   # under 1.2 m, rear blocked, blind or absent
SHIELD_FRONT_BLIND = 1 << 5  # front sector blind: 0.3 m/s toward it
SHIELD_REAR_BLIND = 1 << 6  # rear blind or no rear sensor: never backs away
SHIELD_NO_FLOW = 1 << 7     # flow invalid: speed from the drag-model bound

SHIELD_NAMES = {
    SHIELD_ACTIVE: "ACTIVE", SHIELD_SPEED_CAP: "SPEED_CAP",
    SHIELD_KEEPOUT: "KEEPOUT", SHIELD_BACKING: "BACKING",
    SHIELD_HOLD_LAND: "HOLD_LAND", SHIELD_FRONT_BLIND: "FRONT_BLIND",
    SHIELD_REAR_BLIND: "REAR_BLIND", SHIELD_NO_FLOW: "NO_FLOW",
}

SHIELD_DOCS = {
    SHIELD_ACTIVE: "it changed this pass's tilt command",
    SHIELD_SPEED_CAP: "an approach speed is at v_max(d) for a sector",
    SHIELD_KEEPOUT: "a counted return under 1.5 m in front: no forward",
    SHIELD_BACKING: "under 1.2 m with the rear clear: backing away",
    SHIELD_HOLD_LAND: "under 1.2 m, rear blocked, blind or absent: hold, land",
    SHIELD_FRONT_BLIND: "front sector blind: 0.3 m/s toward it",
    SHIELD_REAR_BLIND: "rear blind or no rear sensor: never backs away",
    SHIELD_NO_FLOW: "flow invalid: speed from the drag-model bound",
}

# --- command source in control (OnboardTelemetry.source, INFO bits 0-1) -----
# Same numbers as CmdSource in firmware/src/companion/source_arbiter.h.
SRC_NONE, SRC_WIFI, SRC_UART = 0, 1, 2
SRC_NAMES = {SRC_NONE: "NONE", SRC_WIFI: "WIFI", SRC_UART: "UART"}
SRC_DOCS = {SRC_NONE: "no source yet", SRC_WIFI: "the laptop over Wi-Fi",
            SRC_UART: "the MaixCAM over the UART"}

# --- range zones -------------------------------------------------------------
# A zone word is one uint16: state in bits 15 to 13, millimetres in bits 12
# to 0 (0 to 8191 mm, saturating; both sensors are rated to 4 m, UM2884 and
# the VL53L1X datasheet, spec). The millimetres are the target's distance for
# VALID, FLOOR, MASKED and INVALID; for NO_RETURN the distance the shield
# counts that zone at (the sensor's guaranteed range at its ambient light,
# FRONTIER section 2.5: no return is an object there, not open space); 0 for
# BLIND and ABSENT.
ZONE_VALID = 0          # a target the shield counts (ST status 5; 6 and 9 if
                        # the companion counts them, UM2884 table 4)
ZONE_NO_RETURN = 1      # nothing detected
ZONE_FLOOR = 2          # a return the companion put on the floor from its
                        # height and attitude: ignored by the shield
ZONE_MASKED = 3         # masked on the bench (guard, prop, foot): ignored
ZONE_INVALID = 4        # a return with any other ST status: not trusted
ZONE_BLIND = 5          # no fresh data: no new frame for 80 ms (front) or
                        # 100 ms (rear), or a bus fault
ZONE_ABSENT = 6         # no sensor fitted (the rear is optional)
ZONE_RESERVED = 7       # never on the wire: a receiver drops the packet

ZONE_NAMES = {
    ZONE_VALID: "VALID", ZONE_NO_RETURN: "NO_RETURN", ZONE_FLOOR: "FLOOR",
    ZONE_MASKED: "MASKED", ZONE_INVALID: "INVALID", ZONE_BLIND: "BLIND",
    ZONE_ABSENT: "ABSENT",
}

ZONE_DOCS = {
    ZONE_VALID: "a target the shield counts",
    ZONE_NO_RETURN: "nothing detected; mm = the guaranteed range",
    ZONE_FLOOR: "put on the floor from height and attitude: ignored",
    ZONE_MASKED: "masked on the bench (guard, prop, foot): ignored",
    ZONE_INVALID: "a return with a status not trusted",
    ZONE_BLIND: "no fresh data (front 80 ms, rear 100 ms) or a bus fault; "
                "mm = 0",
    ZONE_ABSENT: "no sensor fitted; mm = 0",
}
ZONE_MM_MAX = 0x1FFF        # 8191
# The front VL53L5CX runs 4x4 in continuous mode at 30 Hz, not 8x8 at 15 Hz
# (DECISIONS_2026-11-22.md section 4 item 2): ST guarantees a 17 % grey
# target to 1.8 to 1.9 m in the dark in 4x4 (DS13754 minimums), past the
# companion's 1.5 m keep-out, and only 0.6 to 0.9 m in 8x8. 45 x 45 deg in
# 4 x 4 zones: 11.25 deg a zone (spec, calc).
TOF_ROWS = TOF_COLS = 4
# How far behind counts as clear to back away in (owner's decision, 30 Nov
# 2026): the one number the vision reverse gate (maixcam/uart_link.py) and the
# companion's shield (shield_rear_clear, TofConfig::rear_guard_mm) both use.
# 0.80 m is the VL53L1X's published minimum, and a guarantee only for the mode
# and the target of that table: long distance mode, 100 ms, a 17 % grey target
# that fills the field, in the dark (DS12385 Rev 8 Table 17). tof_hw.cpp runs
# short mode, 50 ms, which has no published minimum: not a guarantee there
# until the bench measures it. Never below the shield's own stop from its
# backing-away speed, 0.588 m (calc, 0.5 m/s). Not a wire field.
REAR_CLEAR_MM = 800
REAR_CLEAR_M = REAR_CLEAR_MM / 1000.0
TOF_ZONES = TOF_ROWS * TOF_COLS

# --- ToF frame flags ---------------------------------------------------------
TOF_FRONT_NEW = 1 << 0      # the front zones come from a sensor frame not sent before
TOF_REAR_NEW = 1 << 1       # the rear zone likewise
TOF_FLOOR_MASKED = 1 << 2   # floor masking ran (height and attitude were valid)
TOF_FLAGS_MASK = 0x07

TOF_FLAG_NAMES = {
    TOF_FRONT_NEW: "FRONT_NEW", TOF_REAR_NEW: "REAR_NEW",
    TOF_FLOOR_MASKED: "FLOOR_MASKED",
}

TOF_FLAG_DOCS = {
    TOF_FRONT_NEW: "front zones from a sensor frame not sent before",
    TOF_REAR_NEW: "rear zone likewise",
    TOF_FLOOR_MASKED: "floor masking ran (height and attitude valid)",
}

# --- "no value" codes ----------------------------------------------------------
LQ_UNKNOWN = 255            # telemetry.lq when the link quality is not read
LAND_IN_NONE = 255          # telemetry.land_in_ds when no landing countdown runs

# --- the line ------------------------------------------------------------------
UART_BAUD = 460800
UART_BITS_PER_BYTE = 10     # 8N1: start, 8 data, stop
ONBOARD_CMD_HZ = 30
ONBOARD_TELEM_HZ = 50
TOF_HZ = 30                 # one frame per front sensor frame (4x4, 30 Hz)
LINE_LOAD_LIMIT = 0.15      # of one direction's capacity

# --- the frame (uart_frame.h) --------------------------------------------------
FRAME_SYNC0 = 0xA5
FRAME_SYNC1 = 0x5A
FRAME_SYNC = bytes((FRAME_SYNC0, FRAME_SYNC1))
FRAME_HEADER = 4            # sync, sync, LEN, INFO
FRAME_TRAILER = 2           # FCRC lo, hi
INFO_SRC_MASK = 0x03        # companion -> MaixCAM: SRC_* in control
INFO_WIFI_ALIVE = 0x04      # a Wi-Fi command within the 400 ms link timeout
INFO_UART_ALIVE = 0x08      # a UART command within the link timeout


# --- field tables: the one description of the onboard payloads -----------------

class Field(NamedTuple):
    """One field of an onboard payload, in wire order."""
    name: str           # the C struct member
    code: str           # struct code: B b H h I i f
    unit: str           # unit and scale on the wire; "" for codes and counts
    doc: str            # what it is
    count: int = 1      # array length (only the ToF zones are an array)


C_TYPES = {"B": "uint8_t", "b": "int8_t", "H": "uint16_t", "h": "int16_t",
           "I": "uint32_t", "i": "int32_t", "f": "float"}


def format_of(fields) -> str:
    """The struct format string of a field table: little-endian, no padding."""
    return "<" + "".join(f"{f.count}{f.code}" if f.count > 1 else f.code
                         for f in fields)


ONBOARD_CMD_FIELDS = (
    Field("magic", "H", "", "PURSUIT_CMD_MAGIC, as the laptop command"),
    Field("version", "B", "", "PURSUIT_ONBOARD_VERSION"),
    Field("flags", "B", "", "PURSUIT_FLAG_*, bits 6 and 7 zero"),
    Field("seq", "I", "", "+1 per command, wraps"),
    Field("t_ms", "I", "ms", "MaixCAM clock at send; never 0"),
    Field("exposure_ms", "I", "ms", "MaixCAM clock at mid-exposure of the "
          "command's frame; not after t_ms"),
    Field("frame", "I", "", "camera frame counter of that frame, "
          "+1 per captured frame, wraps"),
    Field("roll", "f", "deg", "+ = right wing down"),
    Field("pitch", "f", "deg", "+ = nose down / forward"),
    Field("yaw_rate", "f", "deg/s", "+ = clockwise from above"),
    Field("alt_sp", "f", "m", "above the floor if ALT_HOLD, else "
          "throttle 0 to 1"),
    Field("light", "B", "", "PURSUIT_LIGHT_*: the vision computer's "
          "lock claim"),
    Field("light_r", "B", "", "target colour for LOCKED, 0,0,0 = default"),
    Field("light_g", "B", "", ""),
    Field("light_b", "B", "", ""),
    Field("crc", "H", "", "CRC-16/CCITT-FALSE over bytes [0, size-2)"),
)

ONBOARD_TELEM_FIELDS = (
    Field("magic", "H", "", "PURSUIT_TELEM_MAGIC"),
    Field("version", "B", "", "PURSUIT_ONBOARD_VERSION"),
    Field("mode", "B", "", "PURSUIT_MODE_*: the companion's mode"),
    Field("seq", "I", "", "+1 per telemetry packet, wraps"),
    Field("clock_ms", "I", "ms", "companion clock (millis) at this pass"),
    Field("echo_t_ms", "I", "ms", "t_ms of the last accepted onboard "
          "command, 0 before the first"),
    Field("echo_age_ms", "B", "ms", "from receiving that command to "
          "clock_ms, saturates at 255"),
    Field("reason", "B", "", "PURSUIT_REASON_*"),
    Field("height_mm", "h", "mm", "height above the floor, filtered; "
          "0 unless ST_HEIGHT_VALID"),
    Field("vz_mms", "h", "mm/s", "vertical speed, + up"),
    Field("vx_mms", "h", "mm/s", "flow ground speed, body x forward; "
          "0 unless ST_FLOW_VALID"),
    Field("vy_mms", "h", "mm/s", "flow ground speed, body y right; "
          "0 unless ST_FLOW_VALID"),
    Field("roll_cdeg", "h", "0.01 deg", "Betaflight attitude, "
          "+ = right wing down"),
    Field("pitch_cdeg", "h", "0.01 deg", "+ = nose down"),
    Field("yaw_cdeg", "H", "0.01 deg", "heading 0 to 35999, "
          "+ = clockwise from above"),
    Field("vbat_mv", "H", "mV", "cell voltage under load (MSP_ANALOG)"),
    Field("ibat_ca", "h", "0.01 A", "cell current (MSP_ANALOG)"),
    Field("throttle_pm", "H", "0.001", "the companion's throttle, "
          "0 to 1000"),
    Field("range_mm", "H", "mm", "raw 3901-L0X range, 0 when none"),
    Field("front", "H", "zone", "what the shield counts nearest in front"),
    Field("rear", "H", "zone", "the same behind; ABSENT with no rear "
          "sensor"),
    Field("status", "H", "", "PURSUIT_ST_* bits"),
    Field("shield", "B", "", "PURSUIT_SHIELD_* bits"),
    Field("source", "B", "", "PURSUIT_SRC_*: the command source in control"),
    Field("light", "B", "", "PURSUIT_SHOW_*: the pattern the strip shows"),
    Field("temp_c", "b", "deg C", "XIAO chip temperature, "
          "PURSUIT_TEMP_UNKNOWN if none"),
    Field("lq", "B", "%", "ELRS uplink link quality 0 to 100, "
          "PURSUIT_LQ_UNKNOWN if not read"),
    Field("land_in_ds", "B", "0.1 s", "until a committed landing starts, "
          "PURSUIT_LAND_IN_NONE if none"),
    Field("fc_hz", "B", "1/s", "Betaflight replies per second, "
          "saturates at 255"),
    Field("crc", "H", "", "CRC-16/CCITT-FALSE"),
)

TOF_FIELDS = (
    Field("magic", "H", "", "PURSUIT_TOF_MAGIC"),
    Field("version", "B", "", "PURSUIT_ONBOARD_VERSION"),
    Field("flags", "B", "", "PURSUIT_TOF_* bits, bits 3 to 7 zero"),
    Field("seq", "I", "", "+1 per ToF frame, wraps"),
    Field("clock_ms", "I", "ms", "companion clock when the front "
          "sensor's results were read"),
    Field("front_guard_mm", "H", "mm", "guaranteed range at this ambient: "
          "where no return counts"),
    Field("rear_guard_mm", "H", "mm", "the same for the rear, 0 with "
          "no rear sensor"),
    Field("front_ambient", "H", "kcps/SPAD", "ambient rate that guaranteed "
          "range came from"),
    Field("rear_ambient", "H", "kcps/SPAD", "the same for the rear"),
    Field("rear", "H", "zone", "the rear sensor's single zone"),
    Field("i2c_errors", "H", "", "ToF bus errors and recoveries since "
          "boot, wraps"),
    Field("front", "H", "zone", f"{TOF_ROWS} x {TOF_COLS} row-major: row 0 "
          "top of the view, column 0 aircraft's left", TOF_ZONES),
    Field("crc", "H", "", "CRC-16/CCITT-FALSE"),
)

ONBOARD_CMD_FORMAT = format_of(ONBOARD_CMD_FIELDS)
ONBOARD_TELEM_FORMAT = format_of(ONBOARD_TELEM_FIELDS)
TOF_FORMAT = format_of(TOF_FIELDS)

ONBOARD_CMD_SIZE = struct.calcsize(ONBOARD_CMD_FORMAT)        # 42
ONBOARD_TELEM_SIZE = struct.calcsize(ONBOARD_TELEM_FORMAT)    # 55
TOF_SIZE = struct.calcsize(TOF_FORMAT)                        # 58

# The payloads the onboard link's frame carries, by LEN.
FRAME_LENGTHS = (ONBOARD_CMD_SIZE, ONBOARD_TELEM_SIZE, TOF_SIZE)
FRAME_MAX_PAYLOAD = max(FRAME_LENGTHS)
FRAME_MAX = FRAME_HEADER + FRAME_MAX_PAYLOAD + FRAME_TRAILER

_ALL_LENGTHS = (CMD_SIZE, TELEM_SIZE) + FRAME_LENGTHS
if len(set(_ALL_LENGTHS)) != len(_ALL_LENGTHS) or FRAME_MAX_PAYLOAD > 255:
    raise AssertionError(f"payload lengths must be distinct and fit LEN: "
                         f"{_ALL_LENGTHS}")


# --- quantising, the same way the C helpers in pursuit_link.h do -------------

def _round_half_away(x: float) -> int:
    """Nearest integer, halves away from zero (C lroundf), exactly."""
    a = abs(x)
    f = math.floor(a)
    n = int(f) + (1 if a - f >= 0.5 else 0)
    return -n if x < 0 else n


def _quantise(value: float, lo: int, hi: int, name: str) -> int:
    v = _finite(value, name)
    if v >= hi:
        return hi
    if v <= lo:
        return lo
    return _round_half_away(v)


def _i16(value: float, name: str) -> int:
    return _quantise(value, -32768, 32767, name)


def _u16(value: float, name: str) -> int:
    return _quantise(value, 0, 65535, name)


def _clamp_int(value: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, int(value)))


def heading_cdeg(deg: float) -> int:
    """Heading in 0.01 deg, wrapped into 0 to 35999 (pursuit_heading_cdeg)."""
    d = math.fmod(_finite(deg, "yaw_deg"), 360.0)
    if d < 0.0:
        d += 360.0
    q = _u16(d * 100.0, "yaw_deg")
    return 0 if q >= 36000 else q


def land_in_ds(seconds: Optional[float]) -> int:
    """Countdown in 0.1 s, 0 to 254; None or negative is LAND_IN_NONE."""
    if seconds is None:
        return LAND_IN_NONE
    s = _finite(seconds, "land_in_s")
    if s < 0.0:
        return LAND_IN_NONE
    return min(254, _quantise(s * 10.0, 0, 255, "land_in_s"))


class Zone(NamedTuple):
    """One range zone: a ZONE_* state and millimetres (see ZONE_* above)."""
    state: int
    mm: int = 0

    @property
    def word(self) -> int:
        return zone_word(self.state, self.mm)

    @classmethod
    def from_word(cls, word: int) -> "Zone":
        return cls((word >> 13) & 0x7, word & ZONE_MM_MAX)

    @property
    def name(self) -> str:
        return ZONE_NAMES.get(self.state, f"?{self.state}")

    @property
    def metres(self) -> float:
        return self.mm / 1000.0


def zone_word(state: int, mm: int) -> int:
    """Pack a zone: state in bits 15 to 13, mm (saturated at 8191) below."""
    if state not in ZONE_NAMES:
        raise ProtocolError(f"zone state {state} is not a ZONE_* code")
    return (state << 13) | _clamp_int(mm, 0, ZONE_MM_MAX)


def _zone(word: int, name: str) -> Zone:
    z = Zone.from_word(word)
    if z.state not in ZONE_NAMES:
        raise ProtocolError(f"{name}: zone state {z.state} is reserved")
    return z


def bit_names(value: int, names: dict) -> List[str]:
    """The names of the bits set in `value`, lowest bit first."""
    return [names[b] for b in sorted(names) if value & b]


def _check_header(raw: bytes, size: int, magic: int, kind: str) -> None:
    if len(raw) != size:
        raise ProtocolError(f"{kind}: expected {size} bytes, got {len(raw)}")
    got_magic, ver = struct.unpack_from("<HB", raw)
    if got_magic != magic:
        raise ProtocolError(f"{kind}: bad magic 0x{got_magic:04X}")
    if ver != ONBOARD_VERSION:
        raise ProtocolError(f"{kind}: version {ver} != {ONBOARD_VERSION}")
    crc, = struct.unpack_from("<H", raw, size - 2)
    if crc != crc16_ccitt(raw[:-2]):
        raise ProtocolError(f"{kind}: CRC mismatch")


def _seal(fmt: str, *values) -> bytes:
    body = struct.pack(fmt[:-1], *values)
    return body + struct.pack("<H", crc16_ccitt(body))


@dataclass
class OnboardCommand:
    """MaixCAM -> companion: one per processed camera frame, up to 30 Hz.

    The fields shared with `Command` have the same names, types and meanings,
    and flag bits 0 to 3 are the same bits, so the setpoints the ported follow
    law produces go across unchanged (`from_command`)."""
    seq: int = 0
    t_ms: int = 0               # MaixCAM clock at send, ms
    exposure_ms: int = 0        # MaixCAM clock at the frame's exposure, ms
    frame: int = 0              # camera frame counter of that frame
    roll: float = 0.0           # deg
    pitch: float = 0.0          # deg
    yaw_rate: float = 0.0       # deg/s
    alt_sp: float = 0.0         # m if FLAG_ALT_HOLD, else throttle 0 to 1
    flags: int = 0
    light: int = LIGHT_NONE
    light_rgb: tuple = (0, 0, 0)

    @classmethod
    def from_command(cls, cmd: Command, *, exposure_ms: int, frame: int,
                     hold: bool = False, land: bool = False
                     ) -> "OnboardCommand":
        """The onboard command for a laptop-style `Command` from the frame
        stamped `exposure_ms` (gesture requests as `hold` and `land`)."""
        flags = cmd.flags | (FLAG_REQ_HOLD if hold else 0) \
            | (FLAG_REQ_LAND if land else 0)
        return cls(seq=cmd.seq, t_ms=cmd.t_ms, exposure_ms=exposure_ms,
                   frame=frame, roll=cmd.roll, pitch=cmd.pitch,
                   yaw_rate=cmd.yaw_rate, alt_sp=cmd.alt_sp, flags=flags,
                   light=cmd.light, light_rgb=tuple(cmd.light_rgb))

    def _check(self) -> None:
        if self.flags & ~ONBOARD_FLAGS_MASK & 0xFF:
            raise ProtocolError(f"flags 0x{self.flags:02X}: bits 6 and 7 "
                                f"are not defined")
        if self.light not in LIGHT_NAMES:
            raise ProtocolError(f"light {self.light} is not a LIGHT_* code")
        if ticks_diff(self.t_ms, self.exposure_ms) < 0:
            raise ProtocolError(f"exposure_ms {self.exposure_ms} is after "
                                f"t_ms {self.t_ms}")

    def pack(self) -> bytes:
        r, g, b = (int(v) & 0xFF for v in self.light_rgb)
        self._check()
        return _seal(
            ONBOARD_CMD_FORMAT,
            CMD_MAGIC, ONBOARD_VERSION, self.flags & 0xFF,
            self.seq & 0xFFFFFFFF, self.t_ms & 0xFFFFFFFF,
            self.exposure_ms & 0xFFFFFFFF, self.frame & 0xFFFFFFFF,
            _finite(self.roll, "roll"), _finite(self.pitch, "pitch"),
            _finite(self.yaw_rate, "yaw_rate"),
            _finite(self.alt_sp, "alt_sp"),
            self.light & 0xFF, r, g, b,
        )

    @classmethod
    def unpack(cls, raw: bytes) -> "OnboardCommand":
        _check_header(raw, ONBOARD_CMD_SIZE, CMD_MAGIC, "onboard command")
        (_, _, flags, seq, t_ms, exposure_ms, frame, roll, pitch, yaw, alt,
         light, r, g, b, _) = struct.unpack(ONBOARD_CMD_FORMAT, raw)
        for name, value in (("roll", roll), ("pitch", pitch),
                            ("yaw_rate", yaw), ("alt_sp", alt)):
            _finite(value, name)
        cmd = cls(seq=seq, t_ms=t_ms, exposure_ms=exposure_ms, frame=frame,
                  roll=roll, pitch=pitch, yaw_rate=yaw, alt_sp=alt,
                  flags=flags, light=light, light_rgb=(r, g, b))
        cmd._check()
        return cmd

    @property
    def frame_age_ms(self) -> int:
        """Age of the frame when the command was sent (t_ms - exposure_ms)."""
        return ticks_diff(self.t_ms, self.exposure_ms)

    @property
    def armed(self) -> bool:
        return bool(self.flags & FLAG_ARMED)

    @property
    def locked(self) -> bool:
        return bool(self.flags & FLAG_LOCKED)

    @property
    def alt_hold(self) -> bool:
        return bool(self.flags & FLAG_ALT_HOLD)

    @property
    def failsafe(self) -> bool:
        return bool(self.flags & FLAG_FAILSAFE)

    @property
    def hold_requested(self) -> bool:
        return bool(self.flags & FLAG_REQ_HOLD) and not self.land_requested

    @property
    def land_requested(self) -> bool:
        return bool(self.flags & FLAG_REQ_LAND)


@dataclass
class OnboardTelemetry:
    """Companion -> MaixCAM: one per companion pass, up to 50 Hz.

    The wire carries scaled integers (no float, so no NaN can cross); this
    class holds SI values. A quantity the companion does not have is sent as
    0 with its ST_* bit clear, never as a made-up number."""
    seq: int = 0
    clock_ms: int = 0           # companion clock at this pass, ms
    echo_t_ms: int = 0          # t_ms of the last accepted command, 0 if none
    echo_age_ms: int = 0        # companion ms since it received that command
    mode: int = MODE_IDLE
    reason: int = REASON_NONE
    height_m: float = 0.0       # m above the floor
    vz_mps: float = 0.0         # m/s, + up
    vx_mps: float = 0.0         # m/s, body x forward (flow)
    vy_mps: float = 0.0         # m/s, body y right (flow)
    roll_deg: float = 0.0       # + right wing down
    pitch_deg: float = 0.0      # + nose down
    yaw_deg: float = 0.0        # heading 0 to 360, + clockwise from above
    vbat_v: float = 0.0         # cell, under load
    ibat_a: float = 0.0         # cell current
    throttle: float = 0.0       # the companion's throttle, 0 to 1
    range_m: float = 0.0        # raw 3901-L0X range, 0 when none
    front: Zone = Zone(ZONE_BLIND, 0)
    rear: Zone = Zone(ZONE_ABSENT, 0)
    status: int = 0             # ST_* bits
    shield: int = 0             # SHIELD_* bits
    source: int = SRC_NONE
    light: int = SHOW_OFF
    temp_c: int = TEMP_UNKNOWN
    lq: int = LQ_UNKNOWN        # ELRS uplink link quality, %
    land_in_s: Optional[float] = None   # s until a committed landing starts
    fc_hz: int = 0              # Betaflight replies per second

    def _check(self) -> None:
        if self.mode not in MODE_NAMES:
            raise ProtocolError(f"mode {self.mode} is not a MODE_* code")
        if not 0 <= self.reason < REASON_COUNT:
            raise ProtocolError(f"reason {self.reason} is not a REASON_* code")
        if self.source not in SRC_NAMES:
            raise ProtocolError(f"source {self.source} is not a SRC_* code")
        if self.light not in SHOW_NAMES:
            raise ProtocolError(f"light {self.light} is not a SHOW_* code")
        if not (0 <= self.lq <= 100 or self.lq == LQ_UNKNOWN):
            raise ProtocolError(f"lq {self.lq} is not 0 to 100 or unknown")

    def pack(self) -> bytes:
        self._check()
        return _seal(
            ONBOARD_TELEM_FORMAT,
            TELEM_MAGIC, ONBOARD_VERSION, self.mode,
            self.seq & 0xFFFFFFFF, self.clock_ms & 0xFFFFFFFF,
            self.echo_t_ms & 0xFFFFFFFF, _clamp_int(self.echo_age_ms, 0, 255),
            self.reason,
            _i16(self.height_m * 1000.0, "height_m"),
            _i16(self.vz_mps * 1000.0, "vz_mps"),
            _i16(self.vx_mps * 1000.0, "vx_mps"),
            _i16(self.vy_mps * 1000.0, "vy_mps"),
            _i16(self.roll_deg * 100.0, "roll_deg"),
            _i16(self.pitch_deg * 100.0, "pitch_deg"),
            heading_cdeg(self.yaw_deg),
            _u16(self.vbat_v * 1000.0, "vbat_v"),
            _i16(self.ibat_a * 100.0, "ibat_a"),
            _quantise(self.throttle * 1000.0, 0, 1000, "throttle"),
            _u16(self.range_m * 1000.0, "range_m"),
            self.front.word, self.rear.word,
            self.status & 0xFFFF, self.shield & 0xFF, self.source,
            self.light, _clamp_int(self.temp_c, -128, 127), self.lq,
            land_in_ds(self.land_in_s), _clamp_int(self.fc_hz, 0, 255),
        )

    @classmethod
    def unpack(cls, raw: bytes) -> "OnboardTelemetry":
        _check_header(raw, ONBOARD_TELEM_SIZE, TELEM_MAGIC,
                      "onboard telemetry")
        (_, _, mode, seq, clock_ms, echo_t_ms, echo_age_ms, reason,
         height, vz, vx, vy, roll, pitch, yaw, vbat, ibat, throttle, rng,
         front, rear, status, shield, source, light, temp_c, lq, land_in,
         fc_hz, _) = struct.unpack(ONBOARD_TELEM_FORMAT, raw)
        if yaw >= 36000:
            raise ProtocolError(f"yaw_cdeg {yaw} is not 0 to 35999")
        if throttle > 1000:
            raise ProtocolError(f"throttle_pm {throttle} is over 1000")
        t = cls(seq=seq, clock_ms=clock_ms, echo_t_ms=echo_t_ms,
                echo_age_ms=echo_age_ms, mode=mode, reason=reason,
                height_m=height / 1000.0, vz_mps=vz / 1000.0,
                vx_mps=vx / 1000.0, vy_mps=vy / 1000.0,
                roll_deg=roll / 100.0, pitch_deg=pitch / 100.0,
                yaw_deg=yaw / 100.0, vbat_v=vbat / 1000.0,
                ibat_a=ibat / 100.0, throttle=throttle / 1000.0,
                range_m=rng / 1000.0, front=_zone(front, "front"),
                rear=_zone(rear, "rear"), status=status, shield=shield,
                source=source, light=light, temp_c=temp_c, lq=lq,
                land_in_s=None if land_in == LAND_IN_NONE else land_in / 10.0,
                fc_hz=fc_hz)
        t._check()
        return t

    # -- readings ---------------------------------------------------------------
    def has(self, bit: int) -> bool:
        return bool(self.status & bit)

    @property
    def mode_name(self) -> str:
        return MODE_NAMES.get(self.mode, f"?{self.mode}")

    @property
    def reason_name(self) -> str:
        return REASON_NAMES.get(self.reason, f"?{self.reason}")

    @property
    def reason_text(self) -> str:
        return REASON_TEXT.get(self.reason, "")

    @property
    def status_names(self) -> List[str]:
        return bit_names(self.status, STATUS_NAMES)

    @property
    def shield_names(self) -> List[str]:
        return bit_names(self.shield, SHIELD_NAMES)

    # -- the laptop Telemetry's names, for code ported from the laptop path ----
    @property
    def alt(self) -> float:
        return self.height_m

    @property
    def vbat(self) -> float:
        return self.vbat_v

    @property
    def roll(self) -> float:
        return self.roll_deg

    @property
    def pitch(self) -> float:
        return self.pitch_deg

    @property
    def yaw(self) -> float:
        return self.yaw_deg

    @property
    def loop_hz(self) -> int:
        return self.fc_hz

    @property
    def state(self) -> int:
        return MODE_TO_STATE.get(self.mode, STATE_BOOT)

    @property
    def state_name(self) -> str:
        return STATE_NAMES.get(self.state, f"?{self.state}")

    @property
    def light_name(self) -> str:
        return SHOW_NAMES.get(self.light, f"?{self.light}")

    @property
    def temp_known(self) -> bool:
        return self.temp_c != TEMP_UNKNOWN


def _no_zones() -> Tuple[Zone, ...]:
    return tuple(Zone(ZONE_BLIND, 0) for _ in range(TOF_ZONES))


@dataclass
class TofFrame:
    """Companion -> MaixCAM: one per front sensor frame, up to 30 Hz.

    The companion's summary of the range sensors for the MaixCAM's log and
    for the range to the person (the VALID zones under the person's box): one
    zone word per zone after the companion's own floor and bench masks, not
    ST's raw results.

    front[r * 4 + c] (TOF_COLS per row): row r = 0 is the top of the
    sensor's view, column c = 0 the aircraft's left, looking forward from
    behind it; 45 x 45 deg in all, 11.25 deg per zone (spec, calc). The ULD's
    zone 0 is the bottom left of the SPAD array, and the lens flips the image
    both ways (UM2884 section 2.2), so the companion reorders the ULD's zones
    into this order for the way the sensor is mounted, checked on the bench
    with a hand in one corner.
    """
    seq: int = 0
    clock_ms: int = 0
    flags: int = 0
    front_guard_mm: int = 0
    rear_guard_mm: int = 0
    front_ambient: int = 0      # kcps per SPAD
    rear_ambient: int = 0       # kcps per SPAD
    rear: Zone = Zone(ZONE_ABSENT, 0)
    i2c_errors: int = 0
    front: Tuple[Zone, ...] = field(default_factory=_no_zones)

    def _check(self) -> None:
        if self.flags & ~TOF_FLAGS_MASK & 0xFF:
            raise ProtocolError(f"flags 0x{self.flags:02X}: bits 3 to 7 "
                                f"are not defined")
        if len(self.front) != TOF_ZONES:
            raise ProtocolError(f"{len(self.front)} front zones, "
                                f"not {TOF_ZONES}")

    def pack(self) -> bytes:
        self._check()
        return _seal(
            TOF_FORMAT,
            TOF_MAGIC, ONBOARD_VERSION, self.flags & 0xFF,
            self.seq & 0xFFFFFFFF, self.clock_ms & 0xFFFFFFFF,
            _clamp_int(self.front_guard_mm, 0, 65535),
            _clamp_int(self.rear_guard_mm, 0, 65535),
            _clamp_int(self.front_ambient, 0, 65535),
            _clamp_int(self.rear_ambient, 0, 65535),
            self.rear.word, self.i2c_errors & 0xFFFF,
            *(z.word for z in self.front),
        )

    @classmethod
    def unpack(cls, raw: bytes) -> "TofFrame":
        _check_header(raw, TOF_SIZE, TOF_MAGIC, "ToF frame")
        values = struct.unpack(TOF_FORMAT, raw)
        (_, _, flags, seq, clock_ms, front_guard, rear_guard, front_amb,
         rear_amb, rear, i2c_errors) = values[:11]
        words = values[11:11 + TOF_ZONES]
        f = cls(seq=seq, clock_ms=clock_ms, flags=flags,
                front_guard_mm=front_guard, rear_guard_mm=rear_guard,
                front_ambient=front_amb, rear_ambient=rear_amb,
                rear=_zone(rear, "rear"), i2c_errors=i2c_errors,
                front=tuple(_zone(w, f"front[{i}]")
                            for i, w in enumerate(words)))
        f._check()
        return f

    def zone(self, row: int, col: int) -> Zone:
        if not (0 <= row < TOF_ROWS and 0 <= col < TOF_COLS):
            raise IndexError(f"zone ({row}, {col}) outside "
                             f"{TOF_ROWS} x {TOF_COLS}")
        return self.front[row * TOF_COLS + col]

    def nearest_front(self) -> Optional[Zone]:
        """The nearest VALID front zone, or None."""
        valid = [z for z in self.front if z.state == ZONE_VALID]
        return min(valid, key=lambda z: z.mm) if valid else None

    @property
    def flag_names(self) -> List[str]:
        return bit_names(self.flags, TOF_FLAG_NAMES)


# --- the frame -----------------------------------------------------------------

class Frame(NamedTuple):
    """One frame whose FCRC passed: LEN, INFO and the payload bytes."""
    length: int
    info: int
    payload: bytes


def encode_frame(payload: bytes, info: int = 0) -> bytes:
    """A5 5A | LEN | INFO | payload | FCRC, for an onboard payload."""
    n = len(payload)
    if n not in FRAME_LENGTHS:
        raise ProtocolError(f"no onboard payload is {n} bytes")
    body = bytes((n, info & 0xFF)) + bytes(payload)
    return FRAME_SYNC + body + struct.pack("<H", crc16_ccitt(body))


class Deframer:
    """Finds frames in a byte stream (the MaixCAM's receive side).

    The same rules as UartDeframer in uart_frame.cpp: a candidate is never
    trusted until its FCRC passes, and any rejection discards one byte and
    searches again, so a real frame behind noise, a truncated frame or a false
    sync word is still found. Unlike the C receiver it returns every frame
    the bytes complete, not one per byte, and it scans with bytes.find so the
    Python loop runs per frame rather than per byte."""

    def __init__(self, lengths=FRAME_LENGTHS):
        self._lengths = frozenset(lengths)
        self._buf = bytearray()
        self.frames = 0         # frames whose FCRC passed
        self.crc_errors = 0     # complete candidates whose FCRC failed
        self.bad_lengths = 0    # sync word followed by an unknown LEN
        self.skipped = 0        # bytes discarded while searching

    def feed(self, data: bytes) -> List[Frame]:
        buf = self._buf
        buf += data
        out: List[Frame] = []
        while buf:
            i = buf.find(FRAME_SYNC)
            if i < 0:
                keep = 1 if buf[-1] == FRAME_SYNC0 else 0
                self.skipped += len(buf) - keep
                del buf[:len(buf) - keep]
                break
            if i:
                self.skipped += i
                del buf[:i]
            if len(buf) < 3:
                break
            n = buf[2]
            if n not in self._lengths:
                self.bad_lengths += 1
                self.skipped += 1
                del buf[:1]
                continue
            total = FRAME_HEADER + n + FRAME_TRAILER
            if len(buf) < total:
                break
            got = buf[total - 2] | (buf[total - 1] << 8)
            if got != crc16_ccitt(bytes(buf[2:FRAME_HEADER + n])):
                self.crc_errors += 1
                self.skipped += 1
                del buf[:1]
                continue
            out.append(Frame(n, buf[3], bytes(buf[FRAME_HEADER:
                                                 FRAME_HEADER + n])))
            self.frames += 1
            del buf[:total]
        return out


def decode_onboard(payload: bytes):
    """The onboard payload in a frame, by its length: OnboardCommand,
    OnboardTelemetry or TofFrame. Raises ProtocolError like their unpack."""
    n = len(payload)
    if n == ONBOARD_CMD_SIZE:
        return OnboardCommand.unpack(payload)
    if n == ONBOARD_TELEM_SIZE:
        return OnboardTelemetry.unpack(payload)
    if n == TOF_SIZE:
        return TofFrame.unpack(payload)
    raise ProtocolError(f"no onboard payload is {n} bytes")


# --- line load -----------------------------------------------------------------

def frame_bytes(payload_size: int) -> int:
    return FRAME_HEADER + payload_size + FRAME_TRAILER


class LineLoad(NamedTuple):
    """Fractions of one direction's capacity (460800 baud, 8N1: 46080 B/s)."""
    to_companion: float     # MaixCAM -> companion: commands
    to_vision: float        # companion -> MaixCAM: telemetry and ToF frames
    both: float             # both directions added, the stricter reading


def line_load() -> LineLoad:
    cap = UART_BAUD / UART_BITS_PER_BYTE
    up = ONBOARD_CMD_HZ * frame_bytes(ONBOARD_CMD_SIZE)
    down = (ONBOARD_TELEM_HZ * frame_bytes(ONBOARD_TELEM_SIZE)
            + TOF_HZ * frame_bytes(TOF_SIZE))
    return LineLoad(up / cap, down / cap, (up + down) / cap)


def check_line_load() -> LineLoad:
    """The load, or AssertionError if any reading of it is over 15 %."""
    load = line_load()
    for name, value in zip(load._fields, load):
        if value > LINE_LOAD_LIMIT:
            raise AssertionError(f"line load {name} {value:.2%} is over "
                                 f"{LINE_LOAD_LIMIT:.0%}")
    return load
