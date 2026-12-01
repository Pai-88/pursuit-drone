"""Link timing: RTT from the companion's echo, telemetry history, and
a simulator that times things like the real companion.

"""
from __future__ import annotations

import socket
import time

import pytest

from pursuit.config import LinkConfig
from pursuit.link import (ATTITUDE_AGE_AT_SEND_S, COMPANION_PERIOD_S,
                          DroneLink, current_link)
from pursuit.protocol import FLAG_ALT_HOLD, FLAG_ARMED, Command, Telemetry
from sim_drone import PERIOD_S, SimDrone


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def link():
    port, telem = free_port(), free_port()
    lk = DroneLink(LinkConfig(host="127.0.0.1", port=port, telem_port=telem,
                              enabled=True))
    tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def telemetry(seq, t_ms, roll=0.0, pitch=0.0, yaw=0.0):
        tx.sendto(Telemetry(seq=seq, t_ms=t_ms, roll=roll, pitch=pitch,
                            yaw=yaw, vbat=4.0).pack(), ("127.0.0.1", telem))

    yield lk, telemetry
    tx.close()
    lk.close()


def _wait(pred, timeout=1.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if pred():
            return True
        time.sleep(0.002)
    return False


def test_an_echo_of_a_stamp_we_never_sent_is_not_a_round_trip(link):
    """After a laptop restart the companion echoes the previous session's
    last stamp. Against a fresh clock it can land inside the plausible window;
    it must be ignored, not averaged in."""
    lk, telemetry = link
    time.sleep(0.03)
    telemetry(1, 12)                      # 12 ms: plausible, but not ours
    assert _wait(lambda: lk.stats.received == 1)
    assert lk.stats.rtt_ms == 0.0
    assert lk.stats.rtt_unmatched == 1


def test_a_matched_echo_measures_the_round_trip(link):
    lk, telemetry = link
    cmd = Command(seq=1, flags=FLAG_ARMED | FLAG_ALT_HOLD)
    lk.send(cmd)
    time.sleep(0.03)
    telemetry(1, cmd.t_ms)
    assert _wait(lambda: lk.stats.rtt_samples == 1)
    assert 25.0 <= lk.stats.rtt_ms < 80.0
    # The same stamp again is a gap, not a second sample.
    time.sleep(0.05)
    telemetry(2, cmd.t_ms)
    assert _wait(lambda: lk.stats.received == 2)
    assert lk.stats.rtt_samples == 1


def test_one_way_removes_the_companion_wait_and_halves():
    lk = DroneLink(LinkConfig(enabled=False))
    lk.stats.rtt_ms = 30.0
    assert lk.one_way_s == pytest.approx((0.030 - COMPANION_PERIOD_S / 2) / 2)
    assert lk.telemetry_age_s == pytest.approx(lk.one_way_s
                                               + ATTITUDE_AGE_AT_SEND_S)
    lk.stats.rtt_ms = 0.0
    assert lk.one_way_s == 0.0


def test_telemetry_attitude_is_recorded_at_its_sample_time(link):
    lk, telemetry = link
    before = time.monotonic()
    telemetry(1, 0, roll=3.0, pitch=-2.0, yaw=359.0)
    telemetry(2, 0, roll=4.0, pitch=-1.0, yaw=1.0)
    assert _wait(lambda: len(lk.attitude_history) == 2)
    t_s, r, p, y = lk.attitude_history.newest
    assert r == 4.0 and p == -1.0
    assert y == pytest.approx(361.0)              # unwrapped across north
    assert t_s <= time.monotonic() - ATTITUDE_AGE_AT_SEND_S + 1e-6
    assert t_s >= before - ATTITUDE_AGE_AT_SEND_S - 0.05


def test_the_open_link_is_discoverable_and_forgotten_on_close():
    port, telem = free_port(), free_port()
    lk = DroneLink(LinkConfig(host="127.0.0.1", port=port, telem_port=telem,
                              enabled=True))
    assert current_link() is lk
    lk.close()
    assert current_link() is None


# ----------------------------------------------------------- simulator --
def test_sim_times_like_the_companion():
    """50 Hz passes, the echo of the last ACCEPTED stamp, attitude one pass
    old, yaw in whole degrees."""
    port, telem = free_port(), free_port()
    drone = SimDrone(port, telem, "127.0.0.1", 0.0, 0.0)
    lk = DroneLink(LinkConfig(host="127.0.0.1", port=port, telem_port=telem,
                              enabled=True))
    try:
        assert PERIOD_S == pytest.approx(0.020)
        # The operator's un-arm first: the companion latches until it sees one.
        lk.send(Command(seq=1, flags=FLAG_ALT_HOLD))
        time.sleep(0.01)
        drone.drain()
        cmd = Command(seq=2, roll=10.0, yaw_rate=50.0, alt_sp=1.0,
                      flags=FLAG_ARMED | FLAG_ALT_HOLD)
        lk.send(cmd)
        time.sleep(0.01)
        drone.run_pass()                         # accepts, steps, reports
        assert _wait(lambda: lk.telemetry is not None)
        first = lk.telemetry
        assert first.t_ms == cmd.t_ms            # echo of OUR stamp
        assert first.roll == 0.0                 # attitude one pass old
        for i in range(25):
            drone.run_pass()
        assert _wait(lambda: lk.telemetry.seq >= 26)
        last = lk.telemetry
        assert last.roll > 8.0                   # followed with ~0.1 s lag
        assert last.yaw == float(int(last.yaw))  # MSP whole degrees
        assert 15.0 <= last.yaw <= 30.0          # 50 deg/s for ~0.5 s
        assert lk.stats.rtt_samples == 1 and lk.stats.rtt_ms > 0.0
    finally:
        lk.close()
        drone.close()
