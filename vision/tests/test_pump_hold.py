"""A vision stall must command HOLD, never a disarm.


The companion (firmware/src/companion/companion.cpp) maps a valid command
WITHOUT the ARM flag to "operator released arm": a controlled DESCEND, and a
take-off abort into BLIND_LAND. With ARM and FAILSAFE it levels and holds. The
pump's stale-command substitute used to omit ARM, so every vision stall over
150 ms dipped the aircraft. Only the operator path may clear ARM.
"""
from __future__ import annotations

import socket
import time

from pursuit.config import LinkConfig
from pursuit.link import CommandPump, DroneLink
from pursuit.protocol import (FLAG_ALT_HOLD, FLAG_ARMED, FLAG_FAILSAFE,
                              Command)
from sim_drone import SimDrone


class _Link:
    enabled = True

    def __init__(self):
        self.sent = []

    def send(self, c):
        self.sent.append((time.monotonic(), c))
        return True


ARMED = FLAG_ARMED | FLAG_ALT_HOLD


def test_stall_substitute_keeps_arm_and_holds():
    pump = CommandPump(_Link(), 30.0, stale_ms=150.0)
    pump.submit(Command(seq=1, pitch=8.0, yaw_rate=30.0, alt_sp=1.6,
                        flags=ARMED))
    pump._cmd_at -= 1.0                          # vision stalled for 1 s
    p = pump._next_packet()
    assert p.flags & FLAG_FAILSAFE, "a stale command was repeated"
    assert p.flags & FLAG_ARMED, "stall dropped ARM: the companion descends"
    assert p.flags & FLAG_ALT_HOLD
    assert (p.pitch, p.roll, p.yaw_rate) == (0.0, 0.0, 0.0)
    assert p.alt_sp == 1.6, "HOLD must keep the last altitude setpoint"


def test_an_unarmed_operator_stays_unarmed_through_a_stall():
    pump = CommandPump(_Link(), 30.0)
    pump.submit(Command(seq=1, alt_sp=1.0, flags=FLAG_ALT_HOLD))
    pump._cmd_at -= 1.0
    p = pump._next_packet()
    assert not (p.flags & FLAG_ARMED), "the pump invented an ARM"


def test_deadman_release_clears_arm_during_a_stall():
    pump = CommandPump(_Link(), 30.0)
    pump.submit(Command(seq=1, alt_sp=1.2, flags=ARMED))
    pump._cmd_at -= 1.0
    assert pump._next_packet().flags & FLAG_ARMED
    pump.set_armed(False)                        # operator lets go
    p = pump._next_packet()
    assert not (p.flags & FLAG_ARMED)
    # set_armed(True) never adds ARM to a command that did not carry it.
    pump.set_armed(True)
    pump.submit(Command(seq=2, flags=FLAG_ALT_HOLD))
    assert not (pump._next_packet().flags & FLAG_ARMED)


def test_deadman_release_overrides_a_fresh_armed_command_too():
    pump = CommandPump(_Link(), 30.0)
    pump.submit(Command(seq=1, pitch=3.0, flags=ARMED))
    pump.set_armed(False)
    p = pump._next_packet()
    assert not (p.flags & FLAG_ARMED) and p.pitch == 3.0


def test_fresh_command_goes_out_on_submit_not_on_the_next_tick():
    """With a 1 Hz keepalive a fresh command must still leave at once."""
    link = _Link()
    pump = CommandPump(link, hz=1.0).start()
    try:
        time.sleep(0.05)
        t0 = time.monotonic()
        pump.submit(Command(seq=1, yaw_rate=12.0, flags=ARMED))
        assert link.sent, "submit() did not transmit"
        t_sent, c = link.sent[-1]
        assert t_sent - t0 < 0.01
        assert c.yaw_rate == 12.0
    finally:
        pump.stop()


def test_keepalive_continues_at_rate_after_an_immediate_send():
    link = _Link()
    pump = CommandPump(link, hz=50.0, stale_ms=1000.0).start()
    try:
        pump.submit(Command(seq=1, flags=ARMED))
        time.sleep(0.5)
    finally:
        pump.stop()
    n = len(link.sent)
    assert 15 <= n <= 40, f"{n} packets in 0.5 s at a 50 Hz keepalive"
    seqs = [c.seq for _, c in link.sent]
    assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs)


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_over_the_wire_a_stall_never_reaches_the_drone_unarmed():
    cmd_port, telem_port = _free_port(), _free_port()
    drone = SimDrone(cmd_port, telem_port, "127.0.0.1", 0.0, 0.0)
    link = DroneLink(LinkConfig(host="127.0.0.1", port=cmd_port,
                                telem_port=telem_port, enabled=True))
    seen = []
    orig = drone.apply

    def spy(cmd):
        seen.append(cmd)
        orig(cmd)
    drone.apply = spy
    pump = CommandPump(link, hz=60.0, stale_ms=40.0).start()
    try:
        pump.submit(Command(seq=1, yaw_rate=20.0, alt_sp=1.4, flags=ARMED))
        deadline = time.monotonic() + 0.4
        while time.monotonic() < deadline:
            drone.poll()
    finally:
        pump.stop()
        link.close()
        drone.close()
    held = [c for c in seen if c.flags & FLAG_FAILSAFE]
    assert held, "no HOLD substitute reached the drone"
    assert all(c.flags & FLAG_ARMED for c in seen)
