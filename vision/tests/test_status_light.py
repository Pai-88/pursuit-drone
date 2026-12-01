"""The status light, laptop side (pursuit/status_light.py and its callers).

The firmware decides what the strip shows (host tests in
firmware/test/test_status_light). These pin the laptop's half: the wire
fields, the claim made from a lock, that no HOLD the laptop invents ever
claims LOCKED, the per-person colour in the gallery, and that the HUD swatch
mirrors the companion's report rather than the laptop's request.
"""
from __future__ import annotations

import os
import struct
import sys
import time
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pursuit.arbiter import Arbiter, FlightMode                  # noqa: E402
from pursuit.config import Config, ControlConfig                  # noqa: E402
from pursuit.gallery import Gallery                               # noqa: E402
from pursuit.link import CommandPump                              # noqa: E402
from pursuit.lock import LockResult, LockState                    # noqa: E402
from pursuit.pilot import PilotInput                              # noqa: E402
from pursuit.pipeline import Pipeline                             # noqa: E402
from pursuit.protocol import (CMD_FORMAT, CMD_MAGIC, CMD_SIZE,    # noqa: E402
                              FLAG_ALT_HOLD, FLAG_ARMED, FLAG_FAILSAFE,
                              FLAG_LOCKED, LIGHT_LOCKED, LIGHT_NONE,
                              LIGHT_PILOT, LIGHT_SEARCHING, LIGHT_UNSURE,
                              PROTOCOL_VERSION, SHOW_ALERT, SHOW_GROUND,
                              SHOW_LOCKED, SHOW_PILOT, SHOW_SEARCHING,
                              SHOW_UNSURE, STATE_FLYING, TEMP_UNKNOWN,
                              Command, ProtocolError, Telemetry, crc16_ccitt)
from pursuit.status_light import (DEFAULT_RGB, held_light,       # noqa: E402
                                  light_from_lock, parse_colour, swatch,
                                  with_light)

LOCKED_FLY = FLAG_ARMED | FLAG_ALT_HOLD | FLAG_LOCKED


# ------------------------------------------------------------------ wire --

def test_protocol_is_version_2_with_the_light_fields():
    assert PROTOCOL_VERSION == 2
    c = Command(seq=5, alt_sp=1.0, flags=LOCKED_FLY, light=LIGHT_LOCKED,
                light_rgb=(1, 2, 3))
    raw = c.pack()
    assert len(raw) == CMD_SIZE == 34
    # light, r, g, b sit right before the CRC, in that order
    assert raw[-6:-2] == bytes([LIGHT_LOCKED, 1, 2, 3])
    back = Command.unpack(raw)
    assert (back.light, back.light_rgb) == (LIGHT_LOCKED, (1, 2, 3))


def test_a_version_1_packet_is_refused():
    body = struct.pack("<HBBIIffff", CMD_MAGIC, 1, 0, 1, 0, 0, 0, 0, 0)
    raw = body + struct.pack("<H", crc16_ccitt(body))
    with pytest.raises(ProtocolError):
        Command.unpack(raw)            # wrong length, before anything else
    body = struct.pack(CMD_FORMAT[:-1], CMD_MAGIC, 1, 0, 1, 0, 0, 0, 0, 0,
                       0, 0, 0, 0)
    with pytest.raises(ProtocolError):
        Command.unpack(body + struct.pack("<H", crc16_ccitt(body)))


def test_telemetry_carries_the_shown_light_and_temperature():
    t = Telemetry(seq=1, state=STATE_FLYING, light=SHOW_LOCKED, temp_c=47)
    back = Telemetry.unpack(t.pack())
    assert (back.light, back.temp_c) == (SHOW_LOCKED, 47)
    assert back.light_name == "LOCKED" and back.temp_known
    cold = Telemetry.unpack(Telemetry(temp_c=-20).pack())
    assert cold.temp_c == -20
    unknown = Telemetry.unpack(Telemetry().pack())
    assert unknown.temp_c == TEMP_UNKNOWN and not unknown.temp_known


# ------------------------------------------------------------- the claim --

@pytest.mark.parametrize("state,ambiguous,want", [
    (LockState.LOCKED, False, LIGHT_LOCKED),
    (LockState.LOCKED, True, LIGHT_UNSURE),
    (LockState.COASTING, False, LIGHT_UNSURE),
    (LockState.COASTING, True, LIGHT_UNSURE),
    (LockState.LOST, False, LIGHT_SEARCHING),
    (LockState.SEARCHING, False, LIGHT_SEARCHING),
])
def test_light_from_lock(state, ambiguous, want):
    assert light_from_lock(LockResult(state, ambiguous=ambiguous)) == want


def test_no_lock_is_searching():
    assert light_from_lock(None) == LIGHT_SEARCHING


def test_with_light_refuses_locked_without_the_locked_flag():
    c = with_light(Command(flags=FLAG_ARMED), LIGHT_LOCKED, (0, 255, 0))
    assert c.light == LIGHT_UNSURE
    assert c.light_rgb == (0, 0, 0)
    c = with_light(Command(flags=LOCKED_FLY), LIGHT_LOCKED, (0, 255, 0))
    assert (c.light, c.light_rgb) == (LIGHT_LOCKED, (0, 255, 0))


def test_held_light_is_never_locked():
    for light in range(256):
        assert held_light(light) != LIGHT_LOCKED
    assert held_light(LIGHT_SEARCHING) == LIGHT_SEARCHING
    assert held_light(LIGHT_NONE) == LIGHT_SEARCHING
    assert held_light(LIGHT_LOCKED) == LIGHT_UNSURE
    assert held_light(LIGHT_PILOT) == LIGHT_UNSURE


# ------------------------------------------------------------- the pump --

class _Link:
    enabled = True

    def send(self, c):
        return True


def test_pump_forwards_the_light_while_fresh():
    pump = CommandPump(_Link(), 30.0, stale_ms=150.0)
    pump.submit(Command(seq=1, alt_sp=1.0, flags=LOCKED_FLY,
                        light=LIGHT_LOCKED, light_rgb=(0, 200, 255)))
    p = pump._next_packet()
    assert (p.light, p.light_rgb) == (LIGHT_LOCKED, (0, 200, 255))


@pytest.mark.parametrize("light,want", [
    (LIGHT_LOCKED, LIGHT_UNSURE), (LIGHT_UNSURE, LIGHT_UNSURE),
    (LIGHT_SEARCHING, LIGHT_SEARCHING), (LIGHT_PILOT, LIGHT_UNSURE),
])
def test_pump_hold_substitute_never_claims_locked(light, want):
    pump = CommandPump(_Link(), 30.0, stale_ms=150.0)
    pump.submit(Command(seq=1, alt_sp=1.0, flags=LOCKED_FLY, light=light,
                        light_rgb=(0, 200, 255)))
    pump._cmd_at -= 1.0                          # vision stalled
    p = pump._next_packet()
    assert p.flags & FLAG_FAILSAFE
    assert not (p.flags & FLAG_LOCKED)
    assert p.light == want
    assert p.light_rgb == (0, 0, 0)


# ---------------------------------------------------------- the arbiter --

def _held(**kw):
    kw.setdefault("deadman", True)
    return PilotInput(connected=True, **kw)


def test_arbiter_follow_carries_the_vision_claim():
    arb = Arbiter(ControlConfig())
    arb.request_mode(FlightMode.FOLLOW)
    v = Command(seq=9, alt_sp=1.2, flags=FLAG_ALT_HOLD | FLAG_LOCKED,
                light=LIGHT_LOCKED, light_rgb=(140, 0, 255))
    out = arb.update(_held(), v, 1 / 30)
    assert (out.light, out.light_rgb) == (LIGHT_LOCKED, (140, 0, 255))
    out = arb.update(_held(), None, 1 / 30)       # vision produced nothing
    assert out.light == LIGHT_UNSURE


@pytest.mark.parametrize("mode", [FlightMode.MANUAL, FlightMode.ASSIST])
def test_arbiter_operator_steering_is_pilot(mode):
    arb = Arbiter(ControlConfig())
    arb.request_mode(mode)
    v = Command(seq=9, flags=LOCKED_FLY, light=LIGHT_LOCKED)
    assert arb.update(_held(), v, 1 / 30).light == LIGHT_PILOT


def test_arbiter_deadman_released_is_searching():
    arb = Arbiter(ControlConfig())
    out = arb.update(PilotInput(deadman=False, connected=True),
                     Command(flags=LOCKED_FLY, light=LIGHT_LOCKED), 1 / 30)
    assert out.light == LIGHT_SEARCHING


def test_pipeline_hold_after_a_locked_frame_is_not_locked():
    pipe = Pipeline.__new__(Pipeline)
    pipe.cfg = Config()
    pipe._last_result = SimpleNamespace(command=Command(
        seq=4, alt_sp=1.3, flags=LOCKED_FLY, light=LIGHT_LOCKED,
        light_rgb=(0, 255, 0)))
    hold = pipe._hold_command(armed=True)
    assert hold.light == LIGHT_UNSURE
    assert not (hold.flags & FLAG_LOCKED)


def test_pipeline_colour_comes_from_the_gallery():
    pipe = Pipeline.__new__(Pipeline)
    pipe.gallery = SimpleNamespace(
        colour_of=lambda n: (0, 255, 0) if n == "person2" else DEFAULT_RGB)
    assert pipe._light_rgb(SimpleNamespace(target_name="person2")) == (0, 255, 0)
    assert pipe._light_rgb(SimpleNamespace(target_name=None)) == DEFAULT_RGB
    pipe.gallery = None
    assert pipe._light_rgb(SimpleNamespace(target_name="person2")) == DEFAULT_RGB


# -------------------------------------------------------------- colours --

def test_parse_colour_accepts_names_and_hex():
    assert parse_colour("cyan") == (0, 255, 255)
    assert parse_colour("#00FF00") == (0, 255, 0)
    assert parse_colour("8c00ff") == (140, 0, 255)
    assert parse_colour((0, 64, 255)) == (0, 64, 255)


@pytest.mark.parametrize("bad", [
    "red", "#FF0000", "#FF6E00",       # trouble, unsure
    "#FFFFFF", "#C0C0C0",              # searching / ground
    "#000010",                         # too dark
    "#12345", "nope", (1, 2), (0, 300, 0),
])
def test_parse_colour_refuses_reserved_and_malformed(bad):
    with pytest.raises(ValueError):
        parse_colour(bad)


def test_gallery_stores_the_colour_and_defaults_to_cyan(tmp_path):
    g = Gallery(str(tmp_path))
    v = np.eye(4, 8, dtype=np.float32)
    g.save("ann", v)
    g.save("ben", v, light_rgb="green")
    g2 = Gallery(str(tmp_path))
    g2.load_all()
    assert g2.colour_of("ann") == DEFAULT_RGB
    assert g2.colour_of("ben") == (0, 255, 0)
    assert g2.colour_of("nobody") == DEFAULT_RGB
    assert g2.colour_of(None) == DEFAULT_RGB
    # appending samples keeps the colour; set_colour changes only the colour
    g2.append("ben", v[:1], "fpv")
    g2.set_colour("ann", "#8C00FF")
    g3 = Gallery(str(tmp_path))
    g3.load_all()
    assert g3.colour_of("ben") == (0, 255, 0)
    assert g3.colour_of("ann") == (140, 0, 255)
    assert len(g3.identities["ben"]) == 5
    with pytest.raises(ValueError):
        g3.save("cat", v, light_rgb="red")


# ------------------------------------------------------------------- HUD --

def test_swatch_mirrors_the_report_not_the_request():
    bgr, label = swatch(None, (0, 255, 0))
    assert bgr == (60, 60, 60) and "UNKNOWN" in label
    bgr, label = swatch(SHOW_LOCKED, (0, 255, 0))
    assert bgr == (0, 255, 0) and label.startswith("LOCKED")
    bgr, _ = swatch(SHOW_LOCKED, (255, 0, 140))
    assert bgr == (140, 0, 255)                   # BGR for OpenCV
    bgr, _ = swatch(SHOW_UNSURE)
    assert bgr == (0, 110, 255)
    for show in (SHOW_GROUND, SHOW_SEARCHING, SHOW_PILOT, SHOW_ALERT):
        assert swatch(show)[1].split()[0] in ("GROUND", "SEARCHING", "PILOT",
                                              "ALERT")
    a = swatch(SHOW_SEARCHING, t=0.0)[0]
    b = swatch(SHOW_SEARCHING, t=1.5)[0]
    assert a != b                                 # it breathes


def test_hud_draws_the_swatch_from_telemetry():
    from test_hud import _Arbiter, _Link as HudLink, _Pilot, _result
    from pursuit.hud import Hud, HEAD_H
    link = HudLink()
    link.telemetry = Telemetry(state=STATE_FLYING, light=SHOW_LOCKED,
                               temp_c=52, vbat=3.9)
    r = _result(LockState.LOCKED)
    out = Command(flags=LOCKED_FLY, light=LIGHT_LOCKED, light_rgb=(0, 255, 0))
    view = Hud().draw(r, link=link, arbiter=_Arbiter(), pilot=_Pilot(),
                      outgoing=out)
    cw = view.shape[1] // 4
    px = view[HEAD_H + 720 + 16, 2 * cw + 111]
    assert tuple(int(c) for c in px) == (0, 255, 0)
    link.link_up = False                          # stale telemetry: grey
    view = Hud().draw(r, link=link, arbiter=_Arbiter(), pilot=_Pilot(),
                      outgoing=out)
    px = view[HEAD_H + 720 + 16, 2 * cw + 111]
    assert tuple(int(c) for c in px) == (60, 60, 60)


# ------------------------------------------------------------- sim drone --

def test_sim_drone_light_follows_the_same_rules():
    from sim_drone import SimDrone
    from test_link import free_port
    d = SimDrone(free_port(), free_port(), "127.0.0.1", 0.0, 0.0)
    try:
        assert d.light() == SHOW_GROUND
        d.last_cmd = Command(flags=LOCKED_FLY, light=LIGHT_LOCKED)
        d.last_cmd_at = time.monotonic()
        d.state = STATE_FLYING
        assert d.light() == SHOW_LOCKED
        d.last_cmd_at = time.monotonic() - 0.2    # stale: not LOCKED
        assert d.light() == SHOW_UNSURE
        d.last_cmd_at = time.monotonic() - 0.5    # link timeout
        assert d.light() == SHOW_ALERT
        d.last_cmd_at = time.monotonic()
        d.last_cmd = Command(flags=FLAG_ARMED, light=LIGHT_LOCKED)
        assert d.light() == SHOW_UNSURE           # claim without the flag
        d.last_cmd = Command(flags=FLAG_ARMED, light=LIGHT_PILOT)
        assert d.light() == SHOW_PILOT
        d.last_cmd = Command(flags=FLAG_ARMED, light=LIGHT_SEARCHING)
        assert d.light() == SHOW_SEARCHING
        t = Telemetry.unpack(_one_telemetry(d))
        assert t.light == SHOW_SEARCHING and t.temp_known
    finally:
        d.close()


def _one_telemetry(drone) -> bytes:
    import socket
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    rx.bind(("127.0.0.1", 0))
    rx.settimeout(1.0)
    drone.telem_port = rx.getsockname()[1]
    try:
        drone.send_telemetry()
        return rx.recvfrom(512)[0]
    finally:
        rx.close()
