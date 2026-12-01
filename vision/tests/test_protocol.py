"""The wire format is the one place a bug reaches the aircraft directly."""
from __future__ import annotations

import os
import random
import struct
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pursuit.protocol import (CMD_MAGIC, CMD_SIZE, FLAG_ALT_HOLD, FLAG_ARMED,
                              FLAG_FAILSAFE, FLAG_LOCKED, PROTOCOL_VERSION,
                              TELEM_SIZE, Command, ProtocolError, Telemetry,
                              crc16_ccitt, is_newer)


def test_sizes_are_fixed():
    # The C header asserts these exact numbers; drifting silently would shift
    # every field past the change on the firmware side.
    assert CMD_SIZE == 34
    assert TELEM_SIZE == 38


def test_command_round_trip():
    cmd = Command(seq=1234, t_ms=99, roll=1.5, pitch=-2.25, yaw_rate=45.0,
                  alt_sp=1.25,
                  flags=FLAG_ARMED | FLAG_LOCKED | FLAG_ALT_HOLD)
    out = Command.unpack(cmd.pack())
    assert out.seq == cmd.seq
    # float32 on the wire, so exact equality is the wrong assertion.
    assert out.roll == pytest.approx(cmd.roll, abs=1e-6)
    assert out.yaw_rate == pytest.approx(cmd.yaw_rate, abs=1e-6)
    assert out.armed and out.locked and out.alt_hold
    assert not out.failsafe


def test_telemetry_round_trip():
    tel = Telemetry(seq=9, vbat=3.72, alt=1.4, yaw=270.0, loop_hz=980, state=3)
    out = Telemetry.unpack(tel.pack())
    assert out.vbat == pytest.approx(3.72, abs=1e-6)
    assert out.loop_hz == 980
    assert out.state_name == "FLYING"


def test_every_single_bit_flip_is_caught():
    """A CRC that catches most corruption is not good enough.

    Exhaustive rather than sampled: flip each of the 240 bits of a command in
    turn and require every one to be rejected. A single accepted corruption is
    a setpoint the drone acts on.
    """
    raw = Command(seq=7, roll=3.0, pitch=-4.0, yaw_rate=90.0,
                  alt_sp=1.5, flags=FLAG_ARMED).pack()
    escaped = []
    for byte in range(len(raw)):
        for bit in range(8):
            bad = bytearray(raw)
            bad[byte] ^= 1 << bit
            try:
                Command.unpack(bytes(bad))
            except ProtocolError:
                continue
            escaped.append((byte, bit))
    assert not escaped, f"corruption accepted at {escaped}"


def test_random_multi_bit_corruption():
    rng = random.Random(20260805)
    base = Command(seq=11, yaw_rate=33.0, alt_sp=1.1).pack()
    escaped = 0
    for _ in range(4000):
        bad = bytearray(base)
        for _ in range(rng.randint(1, 4)):
            bad[rng.randrange(len(bad))] ^= 1 << rng.randrange(8)
        if bytes(bad) == base:
            continue
        try:
            Command.unpack(bytes(bad))
            escaped += 1
        except ProtocolError:
            pass
    # CRC-16 admits a ~1/65536 residual for multi-bit bursts; anything much
    # above that means the check is not covering the whole packet.
    assert escaped <= 1, f"{escaped} corrupted packets accepted"


def test_wrong_magic_and_version_rejected():
    raw = bytearray(Command(seq=1).pack())
    raw[0:2] = struct.pack("<H", 0x1234)
    raw[-2:] = struct.pack("<H", crc16_ccitt(bytes(raw[:-2])))
    with pytest.raises(ProtocolError, match="magic"):
        Command.unpack(bytes(raw))

    raw = bytearray(Command(seq=1).pack())
    raw[2] = PROTOCOL_VERSION + 1
    raw[-2:] = struct.pack("<H", crc16_ccitt(bytes(raw[:-2])))
    with pytest.raises(ProtocolError, match="version"):
        Command.unpack(bytes(raw))


def test_truncated_packet_rejected():
    raw = Command(seq=1).pack()
    for n in (0, 1, CMD_SIZE - 1, CMD_SIZE + 1):
        with pytest.raises(ProtocolError):
            Command.unpack(raw[:n] if n <= CMD_SIZE else raw + b"\x00")


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_setpoints_refused(bad):
    """NaN is the dangerous one: it survives naive clamps and range checks."""
    with pytest.raises(ProtocolError):
        Command(roll=bad).pack()
    with pytest.raises(ProtocolError):
        Command(yaw_rate=bad).pack()


def test_nan_on_the_wire_is_rejected_on_receipt():
    # A sender that skipped validation, or memory corruption in flight.
    body = struct.pack("<HBBIIffff", CMD_MAGIC, PROTOCOL_VERSION, 0, 1, 0,
                       float("nan"), 0.0, 0.0, 0.0)
    raw = body + struct.pack("<H", crc16_ccitt(body))
    with pytest.raises(ProtocolError):
        Command.unpack(raw)


def test_crc_known_answer():
    # Pins the polynomial/init/reflection choice so a "harmless" refactor of
    # crc16_ccitt cannot silently desync from the C implementation.
    assert crc16_ccitt(b"123456789") == 0x29B1


def test_sequence_wraparound():
    assert is_newer(5, 4)
    assert not is_newer(4, 5)
    assert is_newer(0, 0xFFFFFFFF)          # wrapped, still newer
    assert not is_newer(0xFFFFFFFF, 0)


def test_an_exact_duplicate_is_not_newer():
    """Strictness matters: the link sends each command several times so a
    burst of packet loss cannot gap it, and a non-strict comparison would
    treat every copy as fresh and re-apply the same setpoint."""
    assert not is_newer(5, 5)
    assert not is_newer(0, 0)
    assert not is_newer(0xFFFFFFFF, 0xFFFFFFFF)


def test_failsafe_flag_survives():
    cmd = Command(flags=FLAG_ALT_HOLD | FLAG_FAILSAFE, alt_sp=1.0)
    out = Command.unpack(cmd.pack())
    assert out.failsafe and out.alt_hold and not out.armed


# =============================================================================
# The onboard link (protocol version 3): MaixCAM <-> companion over the UART
# =============================================================================

import importlib.util                                               # noqa: E402

from pursuit import protocol as P                                   # noqa: E402
from pursuit.protocol import (Deframer, OnboardCommand,             # noqa: E402
                              OnboardTelemetry, TofFrame, Zone,
                              decode_onboard, encode_frame)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
FLY = FLAG_ARMED | FLAG_ALT_HOLD


def _cmd(**kw) -> OnboardCommand:
    base = dict(seq=101, t_ms=60000, exposure_ms=59955, frame=1800,
                roll=1.5, pitch=-2.25, yaw_rate=45.0, alt_sp=0.8,
                flags=FLY | FLAG_LOCKED, light=P.LIGHT_LOCKED,
                light_rgb=(0x12, 0xC8, 0x7F))
    base.update(kw)
    return OnboardCommand(**base)


def _telem(**kw) -> OnboardTelemetry:
    base = dict(seq=2048, clock_ms=61234, echo_t_ms=60000, echo_age_ms=7,
                mode=P.MODE_FOLLOW, height_m=0.61, vz_mps=-0.045,
                vx_mps=1.234, vy_mps=-0.087, roll_deg=1.5, pitch_deg=6.4,
                yaw_deg=12.25, vbat_v=3.874, ibat_a=8.42, throttle=0.512,
                range_m=0.627, front=Zone(P.ZONE_VALID, 3020),
                rear=Zone(P.ZONE_ABSENT, 0),
                status=P.ST_FC_ARMED | P.ST_FLOW_VALID | P.ST_HEIGHT_VALID,
                shield=P.SHIELD_REAR_BLIND, source=P.SRC_UART,
                light=P.SHOW_LOCKED, temp_c=52, lq=99, fc_hz=50)
    base.update(kw)
    return OnboardTelemetry(**base)


def _zones():
    return tuple(Zone(P.ZONE_VALID, 1000 + 10 * i) if i % 5 else
                 Zone(P.ZONE_NO_RETURN, 2600) for i in range(P.TOF_ZONES))


def _tof(**kw) -> TofFrame:
    base = dict(seq=900, clock_ms=61200,
                flags=P.TOF_FRONT_NEW | P.TOF_FLOOR_MASKED,
                front_guard_mm=2600, front_ambient=12,
                rear=Zone(P.ZONE_ABSENT, 0), i2c_errors=3, front=_zones())
    base.update(kw)
    return TofFrame(**base)


def _reseal(raw: bytes) -> bytes:
    """Recompute the payload CRC after a deliberate edit."""
    return raw[:-2] + struct.pack("<H", crc16_ccitt(raw[:-2]))


# ------------------------------------------------------------ layout --

def test_onboard_sizes_are_fixed():
    # The C header asserts these numbers; the frame's LEN byte names them.
    assert P.ONBOARD_CMD_SIZE == 42
    assert P.ONBOARD_TELEM_SIZE == 55
    assert P.TOF_SIZE == 58             # 16 zones: the front sensor runs 4x4
    assert (P.TOF_ROWS, P.TOF_COLS, P.TOF_ZONES) == (4, 4, 16)
    assert P.FRAME_LENGTHS == (42, 55, 58)
    assert P.FRAME_MAX == 64


def test_every_payload_length_is_distinct_and_fits_the_length_byte():
    lengths = (CMD_SIZE, TELEM_SIZE) + P.FRAME_LENGTHS
    assert len(set(lengths)) == len(lengths)
    assert max(lengths) <= 255


@pytest.mark.parametrize("fields,fmt", [
    (P.ONBOARD_CMD_FIELDS, P.ONBOARD_CMD_FORMAT),
    (P.ONBOARD_TELEM_FIELDS, P.ONBOARD_TELEM_FORMAT),
    (P.TOF_FIELDS, P.TOF_FORMAT),
])
def test_onboard_formats_come_from_the_field_tables(fields, fmt):
    assert P.format_of(fields) == fmt
    assert [f.name for f in fields[:2]] == ["magic", "version"]
    assert fields[-1].name == "crc"
    names = [f.name for f in fields]
    assert len(set(names)) == len(names)
    assert all(f.code in P.C_TYPES for f in fields)


def test_onboard_command_keeps_the_laptop_fields_in_the_laptop_order():
    # The shared fields have the laptop command's names and types, so the
    # companion can fill its existing command from an onboard one field by
    # field; flag bits 0 to 3 are the same bits.
    shared = ["seq", "t_ms", "roll", "pitch", "yaw_rate", "alt_sp", "light",
              "light_r", "light_g", "light_b"]
    onboard = [f.name for f in P.ONBOARD_CMD_FIELDS if f.name in shared]
    assert onboard == shared
    assert P.ONBOARD_FLAGS_MASK == 0x3F
    assert (FLAG_ARMED, FLAG_LOCKED, FLAG_ALT_HOLD, FLAG_FAILSAFE,
            P.FLAG_REQ_HOLD, P.FLAG_REQ_LAND) == (1, 2, 4, 8, 16, 32)


# ----------------------------------------------------------- command --

def test_onboard_command_round_trip():
    cmd = _cmd()
    out = OnboardCommand.unpack(cmd.pack())
    assert (out.seq, out.t_ms, out.exposure_ms, out.frame) == \
        (101, 60000, 59955, 1800)
    assert out.roll == pytest.approx(1.5, abs=1e-6)
    assert out.alt_sp == pytest.approx(0.8, abs=1e-6)
    assert out.light_rgb == (0x12, 0xC8, 0x7F)
    assert out.armed and out.locked and out.alt_hold and not out.failsafe
    assert out.frame_age_ms == 45


def test_onboard_command_from_a_laptop_command():
    lap = Command(seq=7, t_ms=1234, roll=-3.0, pitch=4.5, yaw_rate=-12.0,
                  alt_sp=0.7, flags=FLY | FLAG_FAILSAFE,
                  light=P.LIGHT_UNSURE)
    cmd = OnboardCommand.from_command(lap, exposure_ms=1190, frame=55,
                                      hold=True)
    assert (cmd.seq, cmd.t_ms, cmd.roll, cmd.pitch, cmd.yaw_rate,
            cmd.alt_sp, cmd.light) == (7, 1234, -3.0, 4.5, -12.0, 0.7,
                                       P.LIGHT_UNSURE)
    assert cmd.flags == FLY | FLAG_FAILSAFE | P.FLAG_REQ_HOLD
    assert cmd.hold_requested and not cmd.land_requested
    assert OnboardCommand.unpack(cmd.pack()).frame_age_ms == 44


def test_land_request_wins_over_hold():
    both = _cmd(flags=FLY | P.FLAG_REQ_HOLD | P.FLAG_REQ_LAND)
    out = OnboardCommand.unpack(both.pack())
    assert out.land_requested and not out.hold_requested


def test_frame_age_is_send_minus_exposure_across_the_clock_wrap():
    cmd = _cmd(t_ms=20, exposure_ms=0xFFFFFFF0, frame=0xFFFFFFFF)
    out = OnboardCommand.unpack(cmd.pack())
    assert out.frame_age_ms == 36
    assert P.ticks_diff(20, 0xFFFFFFF0) == 36
    assert P.ticks_diff(0xFFFFFFF0, 20) == -36


def test_a_stale_frame_is_still_a_well_formed_command():
    # 180 ms old: the companion holds on it (FRONTIER 2.5 item 4), but the
    # packet itself is valid, so its sequence still counts as alive.
    out = OnboardCommand.unpack(_cmd(t_ms=60300, exposure_ms=60120).pack())
    assert out.frame_age_ms == 180 > P.FRAME_AGE_MAX_MS


def test_exposure_after_send_is_refused():
    with pytest.raises(ProtocolError, match="after"):
        _cmd(t_ms=1000, exposure_ms=1001).pack()
    raw = bytearray(_cmd().pack())
    struct.pack_into("<I", raw, 12, 60001)        # exposure_ms past t_ms
    with pytest.raises(ProtocolError, match="after"):
        OnboardCommand.unpack(_reseal(bytes(raw)))


def test_undefined_flag_bits_and_light_codes_are_refused():
    for bit in (1 << 6, 1 << 7):
        with pytest.raises(ProtocolError, match="flags"):
            _cmd(flags=FLY | bit).pack()
        raw = bytearray(_cmd().pack())
        raw[3] |= bit
        with pytest.raises(ProtocolError, match="flags"):
            OnboardCommand.unpack(_reseal(bytes(raw)))
    with pytest.raises(ProtocolError, match="light"):
        _cmd(light=5).pack()
    raw = bytearray(_cmd().pack())
    raw[36] = 5
    with pytest.raises(ProtocolError, match="light"):
        OnboardCommand.unpack(_reseal(bytes(raw)))


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_onboard_non_finite_setpoints_refused(bad):
    with pytest.raises(ProtocolError):
        _cmd(pitch=bad).pack()
    raw = bytearray(_cmd().pack())
    struct.pack_into("<f", raw, 20, bad)          # roll
    with pytest.raises(ProtocolError, match="roll"):
        OnboardCommand.unpack(_reseal(bytes(raw)))


# --------------------------------------------------------- telemetry --

def test_onboard_telemetry_round_trip_within_one_wire_unit():
    t = _telem(land_in_s=1.6)
    out = OnboardTelemetry.unpack(t.pack())
    assert (out.seq, out.clock_ms, out.echo_t_ms, out.echo_age_ms) == \
        (2048, 61234, 60000, 7)
    for name, unit in (("height_m", 1e-3), ("vz_mps", 1e-3),
                       ("vx_mps", 1e-3), ("vy_mps", 1e-3),
                       ("roll_deg", 1e-2), ("pitch_deg", 1e-2),
                       ("yaw_deg", 1e-2), ("vbat_v", 1e-3),
                       ("ibat_a", 1e-2), ("throttle", 1e-3),
                       ("range_m", 1e-3)):
        assert getattr(out, name) == pytest.approx(getattr(t, name),
                                                   abs=unit / 2 + 1e-12), name
    assert out.front == Zone(P.ZONE_VALID, 3020)
    assert out.rear == Zone(P.ZONE_ABSENT, 0)
    assert out.land_in_s == pytest.approx(1.6)
    assert out.has(P.ST_FLOW_VALID) and not out.has(P.ST_WIFI_ON)
    assert out.mode_name == "FOLLOW" and out.light_name == "LOCKED"
    assert out.status_names == ["FC_ARMED", "HEIGHT_VALID", "FLOW_VALID"]


def test_onboard_telemetry_reads_like_laptop_telemetry():
    # Code ported from the laptop path reads alt, roll, pitch, yaw, vbat,
    # loop_hz, state and the light the same way.
    out = OnboardTelemetry.unpack(_telem().pack())
    assert out.alt == pytest.approx(0.61) and out.vbat == pytest.approx(3.874)
    assert out.roll == pytest.approx(1.5) and out.yaw == pytest.approx(12.25)
    assert out.loop_hz == 50 and out.state_name == "FLYING"
    assert out.temp_known


@pytest.mark.parametrize("mode,state", [
    (P.MODE_IDLE, P.STATE_IDLE), (P.MODE_FOLLOW, P.STATE_FLYING),
    (P.MODE_HOLD, P.STATE_FAILSAFE), (P.MODE_DESCEND, P.STATE_LANDING),
    (P.MODE_GROUNDED, P.STATE_IDLE), (P.MODE_HANDBACK, P.STATE_HANDBACK),
    (P.MODE_TAKEOFF, P.STATE_ARMED), (P.MODE_BLIND_LAND, P.STATE_LANDING),
])
def test_every_mode_is_on_the_wire_and_maps_to_the_laptop_state(mode, state):
    # GROUNDED and TAKEOFF travel as themselves (review items 15 and 38);
    # state is only the laptop path's coarser name for them.
    out = OnboardTelemetry.unpack(_telem(mode=mode).pack())
    assert out.mode == mode and out.state == state


def test_telemetry_saturates_rather_than_wraps():
    t = _telem(height_m=40.0, vz_mps=-50.0, vx_mps=99.0, vy_mps=-99.0,
               roll_deg=400.0, pitch_deg=-400.0, vbat_v=70.0, ibat_a=-400.0,
               throttle=1.7, range_m=80.0, land_in_s=99.0, echo_age_ms=900,
               fc_hz=300, temp_c=200)
    names = [f.name for f in P.ONBOARD_TELEM_FIELDS]
    w = dict(zip(names, struct.unpack(P.ONBOARD_TELEM_FORMAT, t.pack())))
    assert (w["height_mm"], w["vz_mms"], w["vx_mms"], w["vy_mms"]) == \
        (32767, -32768, 32767, -32768)
    assert (w["roll_cdeg"], w["pitch_cdeg"]) == (32767, -32768)
    assert (w["vbat_mv"], w["ibat_ca"], w["throttle_pm"], w["range_mm"]) == \
        (65535, -32768, 1000, 65535)
    assert (w["land_in_ds"], w["echo_age_ms"], w["fc_hz"], w["temp_c"]) == \
        (254, 255, 255, 127)


def test_rounding_is_nearest_with_halves_away_from_zero():
    # The C side rounds with lroundf; Python's round() would send 2 for 2.5.
    for x, n in ((2.5, 3), (-2.5, -3), (0.5, 1), (-0.5, -1), (1.4999999, 1),
                 (-1.4999999, -1), (0.49999999999999994, 0), (7.0, 7)):
        assert P._round_half_away(x) == n, x
    names = [f.name for f in P.ONBOARD_TELEM_FIELDS]
    w = dict(zip(names, struct.unpack(P.ONBOARD_TELEM_FORMAT,
                                      _telem(roll_deg=-0.125,
                                             pitch_deg=0.125).pack())))
    assert (w["roll_cdeg"], w["pitch_cdeg"]) == (-13, 13)


def test_heading_wraps_into_0_to_35999():
    for deg, cdeg in ((0.0, 0), (271.5, 27150), (-90.0, 27000),
                      (360.0, 0), (725.0, 500), (359.996, 0), (-0.001, 0)):
        assert P.heading_cdeg(deg) == cdeg, deg
        assert OnboardTelemetry.unpack(_telem(yaw_deg=deg).pack()).yaw_deg \
            == pytest.approx(cdeg / 100.0)


def test_land_countdown_encoding():
    assert P.land_in_ds(None) == P.LAND_IN_NONE == 255
    assert P.land_in_ds(-1.0) == 255
    assert P.land_in_ds(1.6) == 16
    assert P.land_in_ds(0.0) == 0
    assert P.land_in_ds(99.0) == 254
    assert OnboardTelemetry.unpack(_telem(land_in_s=None).pack()).land_in_s \
        is None


@pytest.mark.parametrize("field_name", ["height_m", "vz_mps", "vx_mps",
                                        "roll_deg", "yaw_deg", "vbat_v",
                                        "throttle", "land_in_s"])
def test_telemetry_refuses_nan_at_the_sender(field_name):
    with pytest.raises(ProtocolError):
        _telem(**{field_name: float("nan")}).pack()


@pytest.mark.parametrize("offset,value,what", [
    (3, len(P.MODE_NAMES), "mode"),
    (17, P.REASON_COUNT, "reason"),
    (47, 3, "source"),
    (48, 9, "light"),
    (50, 101, "lq"),
])
def test_telemetry_unknown_codes_are_refused_on_receipt(offset, value, what):
    raw = bytearray(_telem().pack())
    raw[offset] = value
    with pytest.raises(ProtocolError, match=what):
        OnboardTelemetry.unpack(_reseal(bytes(raw)))


@pytest.mark.parametrize("offset,value,what", [
    (30, 36000, "yaw"), (36, 1001, "throttle"),
    (40, 0xE000, "front"), (42, 0xFFFF, "rear"),
])
def test_telemetry_out_of_range_words_are_refused(offset, value, what):
    raw = bytearray(_telem().pack())
    struct.pack_into("<H", raw, offset, value)
    with pytest.raises(ProtocolError, match=what):
        OnboardTelemetry.unpack(_reseal(bytes(raw)))


def test_telemetry_unknown_lq_is_its_own_code():
    assert OnboardTelemetry.unpack(_telem(lq=P.LQ_UNKNOWN).pack()).lq == 255
    with pytest.raises(ProtocolError, match="lq"):
        _telem(lq=150).pack()


def test_telemetry_offsets_match_the_field_table():
    # The offsets used above, from the table rather than by hand.
    offs, at = {}, 0
    for f in P.ONBOARD_TELEM_FIELDS:
        offs[f.name] = at
        at += struct.calcsize("<" + f.code) * f.count
    assert (offs["mode"], offs["reason"], offs["yaw_cdeg"],
            offs["throttle_pm"], offs["front"], offs["rear"],
            offs["source"], offs["light"], offs["lq"]) == \
        (3, 17, 30, 36, 40, 42, 47, 48, 50)


def test_reason_codes_are_dense_and_each_has_a_sentence():
    assert sorted(P.REASON_NAMES) == list(range(P.REASON_COUNT))
    assert set(P.REASON_TEXT) == set(P.REASON_NAMES)
    assert all(P.REASON_TEXT[c] for c in P.REASON_NAMES if c != P.REASON_NONE)
    out = OnboardTelemetry.unpack(
        _telem(reason=P.REASON_KEEPOUT_LAND).pack())
    assert out.reason_name == "KEEPOUT_LAND"
    assert "1.2 m" in out.reason_text
    assert all(ord(ch) < 128 for text in P.REASON_TEXT.values()
               for ch in text)


@pytest.mark.parametrize("names", [P.STATUS_NAMES, P.SHIELD_NAMES,
                                   P.TOF_FLAG_NAMES])
def test_bit_tables_are_single_distinct_bits(names):
    bits = list(names)
    assert all(b > 0 and b & (b - 1) == 0 for b in bits)
    assert len(set(bits)) == len(bits)


def test_status_fills_sixteen_bits_and_shield_eight():
    assert sum(P.STATUS_NAMES) == 0xFFFF
    assert sum(P.SHIELD_NAMES) == 0xFF


# ------------------------------------------------------------- zones --

def test_zone_words_pack_state_above_millimetres():
    assert P.zone_word(P.ZONE_VALID, 3020) == 3020
    assert P.zone_word(P.ZONE_NO_RETURN, 2600) == (1 << 13) | 2600
    assert P.zone_word(P.ZONE_ABSENT, 0) == 6 << 13
    assert P.zone_word(P.ZONE_VALID, 9000) == 8191        # saturates
    assert P.zone_word(P.ZONE_VALID, -5) == 0
    assert Zone.from_word((4 << 13) | 3480) == Zone(P.ZONE_INVALID, 3480)
    with pytest.raises(ProtocolError):
        P.zone_word(P.ZONE_RESERVED, 10)


# --------------------------------------------------------------- ToF --

def test_tof_round_trip_and_zone_order():
    zones = list(_zones())
    zones[1 * 4 + 2] = Zone(P.ZONE_VALID, 777)       # row 1, column 2
    f = _tof(front=tuple(zones), rear=Zone(P.ZONE_VALID, 2200),
             rear_guard_mm=1300, rear_ambient=40)
    out = TofFrame.unpack(f.pack())
    assert out.front == tuple(zones)
    assert out.zone(1, 2) == Zone(P.ZONE_VALID, 777)
    assert out.zone(0, 0) == zones[0]
    assert out.nearest_front() == Zone(P.ZONE_VALID, 777)
    assert out.rear == Zone(P.ZONE_VALID, 2200)
    assert (out.seq, out.clock_ms, out.front_guard_mm, out.rear_guard_mm,
            out.front_ambient, out.rear_ambient, out.i2c_errors) == \
        (900, 61200, 2600, 1300, 12, 40, 3)
    assert out.flag_names == ["FRONT_NEW", "FLOOR_MASKED"]
    with pytest.raises(IndexError):
        out.zone(4, 0)
    with pytest.raises(IndexError):
        out.zone(0, 4)


def test_tof_reserved_zone_state_is_refused():
    raw = bytearray(_tof().pack())
    struct.pack_into("<H", raw, 24 + 2 * 13, 0xE000 | 100)   # zone 13
    with pytest.raises(ProtocolError, match="front"):
        TofFrame.unpack(_reseal(bytes(raw)))


def test_tof_undefined_flag_bits_are_refused():
    with pytest.raises(ProtocolError, match="flags"):
        _tof(flags=1 << 3).pack()
    raw = bytearray(_tof().pack())
    raw[3] |= 0x80
    with pytest.raises(ProtocolError, match="flags"):
        TofFrame.unpack(_reseal(bytes(raw)))


def test_tof_needs_all_16_zones():
    with pytest.raises(ProtocolError):
        _tof(front=_zones()[:15]).pack()
    with pytest.raises(ProtocolError):           # the 8x8 frame of before 22 Nov
        _tof(front=tuple(Zone(P.ZONE_VALID, 3000) for _ in range(64))).pack()


# --------------------------------------------- corruption, every payload --

@pytest.mark.parametrize("make,decode", [
    (lambda: _cmd().pack(), OnboardCommand.unpack),
    (lambda: _telem().pack(), OnboardTelemetry.unpack),
    (lambda: _tof().pack(), TofFrame.unpack),
])
def test_every_single_bit_flip_in_each_onboard_payload_is_caught(make,
                                                                 decode):
    raw = make()
    escaped = []
    for byte in range(len(raw)):
        for bit in range(8):
            bad = bytearray(raw)
            bad[byte] ^= 1 << bit
            try:
                decode(bytes(bad))
            except ProtocolError:
                continue
            escaped.append((byte, bit))
    assert not escaped, f"corruption accepted at {escaped}"


@pytest.mark.parametrize("make,decode,size", [
    (lambda: _cmd().pack(), OnboardCommand.unpack, 42),
    (lambda: _telem().pack(), OnboardTelemetry.unpack, 55),
    (lambda: _tof().pack(), TofFrame.unpack, 58),
])
def test_onboard_wrong_magic_version_or_length_rejected(make, decode, size):
    raw = make()
    with pytest.raises(ProtocolError, match="magic"):
        decode(_reseal(struct.pack("<H", 0x1234) + raw[2:]))
    with pytest.raises(ProtocolError, match="version"):
        decode(_reseal(raw[:2] + bytes([2]) + raw[3:]))
    for n in (0, size - 1, size + 1):
        with pytest.raises(ProtocolError, match="bytes"):
            decode((raw + b"\x00")[:n])


def test_onboard_and_laptop_packets_never_cross():
    laptop_cmd = Command(seq=1, alt_sp=1.0, flags=FLY).pack()
    laptop_tel = Telemetry(seq=1, vbat=3.9).pack()
    for raw in (laptop_cmd, laptop_tel):
        for decode in (OnboardCommand.unpack, OnboardTelemetry.unpack,
                       TofFrame.unpack):
            with pytest.raises(ProtocolError):
                decode(raw)
    for raw in (_cmd().pack(), _telem().pack(), _tof().pack()):
        with pytest.raises(ProtocolError):
            Command.unpack(raw)
        with pytest.raises(ProtocolError):
            Telemetry.unpack(raw)


# ------------------------------------------------------------- frame --

def test_frame_layout():
    payload = _cmd().pack()
    f = encode_frame(payload, info=0)
    assert f[:2] == b"\xA5\x5A"
    assert f[2] == 42 and f[3] == 0
    assert f[4:-2] == payload
    assert struct.unpack("<H", f[-2:])[0] == crc16_ccitt(f[2:-2])
    assert len(f) == P.frame_bytes(42) == 48
    t = encode_frame(_telem().pack(), info=P.SRC_UART | P.INFO_UART_ALIVE)
    assert t[3] == 0x0A and len(t) == 61


def test_frame_encode_refuses_lengths_the_link_does_not_carry():
    for n in (0, 34, 38, 43, 57, 153, 154, 255):
        with pytest.raises(ProtocolError):
            encode_frame(bytes(n))


def _stream():
    payloads = [_cmd(seq=k, frame=1800 + k).pack() for k in range(1, 4)]
    payloads += [_telem(seq=k).pack() for k in range(1, 4)]
    payloads += [_tof(seq=k).pack() for k in range(1, 3)]
    return payloads


def test_deframer_finds_every_frame_in_a_clean_stream_in_any_chunking():
    payloads = _stream()
    stream = b"".join(encode_frame(p, i % 16) for i, p in enumerate(payloads))
    for chunk in (1, 2, 7, 64, len(stream)):
        d = Deframer()
        got = []
        for i in range(0, len(stream), chunk):
            got += d.feed(stream[i:i + chunk])
        assert [g.payload for g in got] == payloads, chunk
        assert [g.info for g in got] == [i % 16 for i in range(len(payloads))]
        assert d.frames == len(payloads) and d.crc_errors == 0


def test_deframer_resyncs_after_random_noise():
    # Noise can end in a false header claiming up to 58 bytes; the real
    # frames behind it are held until that candidate fails, so an idle line
    # after them lets everything out. Nothing in the noise is a frame.
    rng = random.Random(20261122)
    for _ in range(200):
        d = Deframer()
        got = d.feed(bytes(rng.randrange(256) for _ in range(300)))
        got += d.feed(encode_frame(_cmd(seq=7).pack()))
        got += d.feed(encode_frame(_cmd(seq=8).pack()))
        got += d.feed(b"\xFF" * P.FRAME_MAX)
        assert [OnboardCommand.unpack(g.payload).seq for g in got] == [7, 8]


def test_deframer_false_sync_with_valid_length_does_not_hide_the_next_frame():
    d = Deframer()
    assert d.feed(bytes([0xA5, 0x5A, P.TOF_SIZE, 0x00, 0x11, 0x22])) == []
    got = d.feed(encode_frame(_cmd(seq=99).pack()))
    got += d.feed(encode_frame(_telem(seq=5).pack()))
    got += d.feed(encode_frame(_tof(seq=6).pack()))
    got += d.feed(b"\xFF" * P.FRAME_MAX)                 # idle line
    seqs = [decode_onboard(g.payload).seq for g in got]
    assert seqs == [99, 5, 6]
    assert d.crc_errors > 0


def test_deframer_truncated_frame_then_good_frame():
    d = Deframer()
    f = encode_frame(_telem(seq=1).pack())
    assert d.feed(f[:-9]) == []
    got = d.feed(encode_frame(_telem(seq=2).pack()))
    got += d.feed(b"\xFF" * P.FRAME_MAX)
    assert [decode_onboard(g.payload).seq for g in got] == [2]


def test_deframer_every_single_bit_error_is_rejected_and_the_next_survives():
    good = encode_frame(_cmd(seq=500).pack())
    nxt = encode_frame(_cmd(seq=501).pack())
    for byte in range(2, len(good)):
        for bit in range(8):
            bad = bytearray(good)
            bad[byte] ^= 1 << bit
            d = Deframer()
            got = d.feed(bytes(bad)) + d.feed(nxt)
            got += d.feed(b"\xFF" * P.FRAME_MAX)
            payloads = [g.payload for g in got]
            assert payloads == [_cmd(seq=501).pack()], (byte, bit)


def test_deframer_long_noisy_stream_recovers_every_frame_and_invents_none():
    rng = random.Random(1122)
    d = Deframer()
    want, seen = [], []
    for k in range(1, 1501):
        burst = bytes((0xA5, 0x5A, 42, 55, P.TOF_SIZE, rng.randrange(256))[
            rng.randrange(6)] for _ in range(rng.randrange(24)))
        seen += d.feed(burst)
        p = [_cmd(seq=k, frame=k).pack(), _telem(seq=k).pack(),
             _tof(seq=k).pack()][k % 3]
        want.append(p)
        seen += d.feed(encode_frame(p))
    seen += d.feed(b"\xFF" * P.FRAME_MAX)
    assert [s.payload for s in seen] == want


def test_decode_onboard_dispatches_by_length():
    assert isinstance(decode_onboard(_cmd().pack()), OnboardCommand)
    assert isinstance(decode_onboard(_telem().pack()), OnboardTelemetry)
    assert isinstance(decode_onboard(_tof().pack()), TofFrame)
    with pytest.raises(ProtocolError):
        decode_onboard(Command(seq=1).pack())


def test_crc_table_matches_the_bitwise_definition():
    # The table-driven Python CRC must stay the C header's bitwise one.
    def bitwise(data):
        crc = 0xFFFF
        for byte in data:
            crc ^= byte << 8
            for _ in range(8):
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 \
                    else (crc << 1) & 0xFFFF
        return crc
    rng = random.Random(3)
    for n in (0, 1, 2, 42, 55, 58, 154, 157):
        data = bytes(rng.randrange(256) for _ in range(n))
        assert crc16_ccitt(data) == bitwise(data)


# --------------------------------------------------------- line load --

def test_line_load_numbers():
    load = P.line_load()
    assert load.to_companion == pytest.approx(30 * 48 / 46080)
    assert load.to_vision == pytest.approx((50 * 61 + 30 * 64) / 46080)
    assert load.both == pytest.approx(6410 / 46080)     # 13.9 %: every 30 Hz
                                                        # 4x4 frame fits


def test_line_load_each_direction_is_at_most_15_percent():
    load = P.check_line_load()
    assert load.to_companion <= 0.15 and load.to_vision <= 0.15


def test_line_load_both_directions_together_is_at_most_15_percent():
    # The stricter reading of the 15 % budget: the two directions added
    # against one direction's capacity.
    assert P.line_load().both <= 0.15


# ------------------------------------------------- generated files --

def _module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_generated_header_is_current():
    gen = _module(os.path.join(ROOT, "vision", "gen_protocol_header.py"),
                  "gen_protocol_header_under_test")
    with open(gen.DEFAULT_OUT) as fh:
        assert fh.read() == gen.render(), \
            "pursuit_link.h is stale: run vision/gen_protocol_header.py"


def test_interop_vectors_are_current():
    gen = _module(os.path.join(ROOT, "tools", "gen_interop_vectors.py"),
                  "gen_interop_vectors_under_test")
    with open(gen.OUT) as fh:
        assert fh.read() == gen.render(), \
            "interop_vectors.h is stale: run tools/gen_interop_vectors.py"


def test_generated_files_are_ascii():
    for path in (os.path.join(ROOT, "firmware", "include", "pursuit_link.h"),
                 os.path.join(ROOT, "firmware", "test", "test_interop",
                              "interop_vectors.h")):
        with open(path, "rb") as fh:
            data = fh.read()
        assert all(b < 128 for b in data), path
