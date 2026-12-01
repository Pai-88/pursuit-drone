#!/usr/bin/env python3
"""A fake PURSUIT-1 on the other end of the UDP link.

    python sim_drone.py                    # listen, print, reply with telemetry
    python sim_drone.py --lossy 0.1        # drop 10% of packets
    python sim_drone.py --corrupt 0.05     # flip a bit in 5%: CRC must catch

Two jobs:

**Exercise the link before the aircraft exists.** Run this in one terminal and
`run.py --link --host 127.0.0.1` in another, and the whole transmit path gets
tested with no hardware: packing, CRC, sequencing, the pump's failsafe
substitution, telemetry decode, the HUD's link panel.

**Model the failures the real link will have.** WiFi drops and corrupts
packets. `--lossy` and `--corrupt` make that happen on demand, so the handling
is verified rather than assumed. A corrupted packet that gets *accepted* is the
serious bug, and the only way to know the CRC catches it is to corrupt some.

It also copies the companion's mode logic (firmware/src/companion/
companion.cpp), coarsely, because tests and the HUD lean on it:

  * boot latch: nothing flies until the operator has sent a command WITHOUT
    ARM and then one with it (the companion also needs the flight
    controller seen disarmed and in MSP override; the sim assumes both);
  * a command without ARM in the air is a controlled DESCEND (LANDING),
    never IDLE; on the ground it stays IDLE;
  * ARM + FAILSAFE is HOLD (state FAILSAFE: level, no yaw, the height it
    had), escalating to a committed landing after FAILSAFE_LAND_S;
  * link loss: HOLD after PURSUIT_LINK_TIMEOUT_MS, a committed landing
    HOLD_S later (link_policy.cpp);
  * landed (GROUNDED, reported as IDLE) latches again: another un-arm and
    re-arm before it flies;
  * altitude follows the setpoint only while FLYING, holds in HOLD, descends
    in LANDING, and does nothing on the ground.

Not modelled: the take-off ramp (the sim goes straight to FLYING), the boot
HANDBACK state, range loss, battery, low-height link-loss landing, flow.

Timing matches the real companion (firmware/src/companion/main_companion.cpp),
updated 2026-11-18: one 50 Hz loop that drains every
pending command at the top of a pass and sends telemetry at the bottom;
telemetry echoes the t_ms of the last ACCEPTED command; the attitude it
reports is the MSP_ATTITUDE reply requested on the PREVIOUS pass, and the yaw
is whole degrees 0..359 as MSP_ATTITUDE carries it. Roll and pitch follow the
command with Betaflight's ~0.1 s angle-mode lag, yaw integrates the commanded
rate. `run_pass()` is one companion loop; tests may still drive poll() and
send_telemetry() by hand.
"""
from __future__ import annotations

import argparse
import os
import random
import signal
import socket
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pursuit.protocol import (CMD_SIZE, ProtocolError, STATE_FAILSAFE,  # noqa: E402
                              STATE_FLYING, STATE_IDLE, STATE_LANDING,
                              LIGHT_LOCKED, LIGHT_NONE, LIGHT_PILOT,
                              LIGHT_SEARCHING, SHOW_ALERT, SHOW_GROUND,
                              SHOW_LOCKED, SHOW_PILOT, SHOW_SEARCHING,
                              SHOW_UNSURE, Command, Telemetry, is_newer)

TIMEOUT_MS = 400.0
LIGHT_FRESH_MS = 150.0    # firmware LIGHT_FRESH_S
SIM_TEMP_C = 45           # a plausible XIAO chip temperature
HOLD_S = 2.0              # link_policy.cpp: HOLD this long after link loss
LAND_AFTER_MS = TIMEOUT_MS + HOLD_S * 1000.0
FAILSAFE_LAND_S = 10.0    # CompanionConfig::failsafe_land_s (flow valid)
DESCEND_MPS = 0.6         # altitude hold slew while landing
LAND_HEIGHT_M = 0.05      # CompanionConfig::land_height_m
PERIOD_S = 0.020          # companion loop, and so the telemetry rate (50 Hz)
ANGLE_TAU_S = 0.10        # Betaflight angle-mode response


class SimDrone:
    """Just enough vehicle to make the link behave realistically."""

    def __init__(self, cmd_port: int, telem_port: int, host: str,
                 lossy: float, corrupt: float, seed: int = 0):
        self.rng = random.Random(seed)
        self.lossy = lossy
        self.corrupt = corrupt
        self.host = host
        self.telem_port = telem_port

        self.rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.rx.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.rx.bind(("0.0.0.0", cmd_port))
        self.rx.settimeout(0.05)
        self.tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        self.t0 = time.monotonic()
        self.last_cmd_at = 0.0
        self.last_cmd_t_ms = 0
        self.last_seq = -1
        self.state = STATE_IDLE
        self.seq = 0
        self.last_cmd: Command | None = None
        # Mode logic copied from the companion.
        self.latched = True          # boot latch: needs un-arm, then arm
        self.saw_unarmed = False
        self.committed_land = False  # a landing that finishes on the floor
        self.failsafe_s = 0.0        # time in vision FAILSAFE (HOLD)
        self.hold_alt = 0.0

        # Toy dynamics: enough that the HUD's telemetry panel shows plausible
        # numbers, altitude chases the setpoint, and the attitude the laptop
        # derotates with actually moves when it commands a turn.
        self.yaw = 0.0
        self.roll = 0.0
        self.pitch = 0.0
        self.alt = 0.0
        self.vbat = 4.05
        self.cmd_roll = self.cmd_pitch = self.cmd_yaw_rate = 0.0
        self.cmd_alt = 0.0
        # What the next telemetry packet reports: the attitude sampled on the
        # previous pass (the companion's MSP request/reply lag).
        self._reported = (0.0, 0.0, 0.0)

        self.accepted = self.dropped = self.bad_crc = self.stale = 0

    # ------------------------------------------------------------------ recv --
    def poll(self) -> None:
        try:
            raw, addr = self.rx.recvfrom(512)
        except (socket.timeout, BlockingIOError):
            return
        except OSError:
            return

        if self.lossy and self.rng.random() < self.lossy:
            self.dropped += 1
            return

        if self.corrupt and self.rng.random() < self.corrupt:
            buf = bytearray(raw)
            i = self.rng.randrange(len(buf))
            buf[i] ^= 1 << self.rng.randrange(8)
            raw = bytes(buf)

        if len(raw) != CMD_SIZE:
            self.bad_crc += 1
            return
        try:
            cmd = Command.unpack(raw)
        except ProtocolError:
            # This is the branch that must fire when --corrupt is on. If it
            # never does, the CRC is not doing its job.
            self.bad_crc += 1
            return

        if self.last_seq >= 0 and not is_newer(cmd.seq, self.last_seq):
            self.stale += 1
            return

        self.last_seq = cmd.seq
        self.last_cmd_at = time.monotonic()
        self.last_cmd_t_ms = cmd.t_ms
        self.last_cmd = cmd
        self.accepted += 1
        self.apply(cmd)

    # ----------------------------------------------------------------- model --
    @property
    def on_ground(self) -> bool:
        return self.state == STATE_IDLE

    def _neutral(self) -> None:
        self.cmd_roll = self.cmd_pitch = self.cmd_yaw_rate = 0.0

    def _hold(self) -> None:
        if self.state != STATE_FAILSAFE:
            self.hold_alt = self.alt
        self.state = STATE_FAILSAFE
        self._neutral()

    def _land(self, committed: bool) -> None:
        self.state = STATE_LANDING
        self.committed_land = self.committed_land or committed
        self._neutral()

    def apply(self, cmd: Command) -> None:
        """Take a command (companion.cpp's mode decision); `step` flies it."""
        self.vbat = max(3.30, self.vbat - 2.0e-5)
        armed = cmd.armed
        if self.latched:
            # GROUNDED (and boot) end only on an operator cycle: a command
            # without ARM, then one with it.
            if not armed:
                self.saw_unarmed = True
                return
            if not self.saw_unarmed:
                return
            self.latched = False
            self.saw_unarmed = False
        if self.committed_land:
            self._land(True)
            return
        if not armed:
            # Operator released arm: a controlled landing, never a cut.
            if not self.on_ground:
                self._land(False)
            self.failsafe_s = 0.0
            return
        if cmd.failsafe:
            if self.on_ground:
                return                    # vision gave up before take-off
            self._hold()
            return
        self.failsafe_s = 0.0
        self.state = STATE_FLYING
        self.cmd_roll, self.cmd_pitch = cmd.roll, cmd.pitch
        self.cmd_yaw_rate = cmd.yaw_rate
        if cmd.alt_hold:
            self.cmd_alt = cmd.alt_sp

    def step(self, dt: float) -> None:
        a = dt / (ANGLE_TAU_S + dt)
        self.roll += a * (self.cmd_roll - self.roll)
        self.pitch += a * (self.cmd_pitch - self.pitch)
        if self.state == STATE_FLYING:
            self.yaw = (self.yaw + self.cmd_yaw_rate * dt) % 360.0
            self.alt += (self.cmd_alt - self.alt) * min(1.0, 4.5 * dt)
        elif self.state == STATE_FAILSAFE:
            self.alt += (self.hold_alt - self.alt) * min(1.0, 4.5 * dt)
            silent_ms = (time.monotonic() - self.last_cmd_at) * 1000.0
            if silent_ms <= TIMEOUT_MS:   # vision FAILSAFE, not link loss
                self.failsafe_s += dt
                if self.failsafe_s >= FAILSAFE_LAND_S:
                    self._land(True)
        elif self.state == STATE_LANDING:
            self.alt = max(0.0, self.alt - DESCEND_MPS * dt)
            if self.alt <= LAND_HEIGHT_M:
                self._grounded()

    def _grounded(self) -> None:
        """Landed: throttle low, latched until the operator re-arms."""
        self.state = STATE_IDLE
        self.alt = 0.0
        self.committed_land = False
        self.failsafe_s = 0.0
        self.latched = True
        self.saw_unarmed = False
        self._neutral()

    def drain(self) -> None:
        """Every command waiting in the socket, as the companion's
        read_command() does once per pass."""
        self.rx.settimeout(0.0)
        try:
            while True:
                before = (self.accepted + self.dropped + self.bad_crc
                          + self.stale)
                self.poll()
                if self.accepted + self.dropped + self.bad_crc + self.stale \
                        == before:
                    break
        finally:
            self.rx.settimeout(0.05)

    def run_pass(self, dt: float = PERIOD_S) -> None:
        """One companion loop: commands in, dynamics, watchdog, telemetry out
        (carrying the attitude sampled on the previous pass)."""
        self.drain()
        self.step(dt)
        self.watchdog()
        self.send_telemetry()
        self._reported = (self.roll, self.pitch, self.yaw)

    def watchdog(self) -> None:
        """The behaviour the firmware must copy.

        Silence is not a reason to hold the last command: it is a reason to
        stop acting on it. Level off first, then descend, because a drone that
        keeps its last yaw rate after losing the link travels in a circle until
        it hits something.
        """
        if self.last_cmd_at == 0.0 or self.on_ground:
            return                        # lost on the ground: stay there
        silent_ms = (time.monotonic() - self.last_cmd_at) * 1000.0
        if silent_ms > LAND_AFTER_MS or self.committed_land:
            if silent_ms > TIMEOUT_MS:
                self._land(True)
        elif silent_ms > TIMEOUT_MS:
            self._hold()                  # an un-armed descent too (HOLD_S)

    def light(self) -> int:
        """What the status light would show (2026-11-18).

        A coarse copy of the companion's light_for
        (firmware/src/companion/status_light.cpp), enough for the HUD swatch
        and the link tests; the firmware is the authority. The rule that
        matters is the same: LOCKED only while FLYING on a command younger
        than 150 ms that has FLAG_LOCKED and says LOCKED."""
        cmd = self.last_cmd
        if self.state in (STATE_FAILSAFE, STATE_LANDING):
            return SHOW_ALERT
        if cmd is None or not cmd.armed:
            return SHOW_GROUND
        age_ms = (time.monotonic() - self.last_cmd_at) * 1000.0
        if age_ms >= TIMEOUT_MS:
            return SHOW_ALERT
        if cmd.light == LIGHT_PILOT:
            return SHOW_PILOT
        if cmd.light == LIGHT_LOCKED:
            if (self.state == STATE_FLYING and age_ms < LIGHT_FRESH_MS
                    and cmd.locked and not cmd.failsafe):
                return SHOW_LOCKED
            return SHOW_UNSURE
        if cmd.light in (LIGHT_NONE, LIGHT_SEARCHING):
            return SHOW_SEARCHING
        return SHOW_UNSURE

    # ------------------------------------------------------------------ send --
    def send_telemetry(self) -> None:
        self.seq += 1
        # Echo the last command's own timestamp, exactly as the firmware
        # does: the two ends share no clock, so an absolute local time is
        # useless to the laptop, but its own stamp back lets it measure a
        # true round trip for the lead compensation.
        roll, pitch, yaw = self._reported
        telem = Telemetry(
            seq=self.seq, t_ms=self.last_cmd_t_ms,
            vbat=self.vbat, alt=self.alt,
            roll=round(roll, 1), pitch=round(pitch, 1),
            yaw=float(int(round(yaw)) % 360),     # MSP_ATTITUDE: whole degrees
            loop_hz=int(round(1.0 / PERIOD_S)), state=self.state,
            light=self.light(), temp_c=SIM_TEMP_C)
        try:
            self.tx.sendto(telem.pack(), (self.host, self.telem_port))
        except OSError:
            pass

    def close(self) -> None:
        self.rx.close()
        self.tx.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Fake PURSUIT-1 for link testing")
    ap.add_argument("--port", type=int, default=14550)
    ap.add_argument("--telem-port", type=int, default=14551)
    ap.add_argument("--host", default="127.0.0.1",
                    help="where to send telemetry")
    ap.add_argument("--lossy", type=float, default=0.0,
                    help="fraction of commands to drop, 0..1")
    ap.add_argument("--corrupt", type=float, default=0.0,
                    help="fraction to bit-flip, 0..1")
    ap.add_argument("--seconds", type=float, default=0.0,
                    help="exit after N seconds (0 = run until Ctrl-C)")
    args = ap.parse_args()

    drone = SimDrone(args.port, args.telem_port, args.host,
                     args.lossy, args.corrupt)
    running = True

    def stop(*_):
        nonlocal running
        running = False
    signal.signal(signal.SIGINT, stop)

    print(f"sim drone listening on :{args.port}, "
          f"telemetry -> {args.host}:{args.telem_port}")
    if args.lossy or args.corrupt:
        print(f"  fault injection: drop {args.lossy:.0%}, "
              f"corrupt {args.corrupt:.0%}")
    print()

    t_start = time.monotonic()
    next_pass = time.monotonic()
    next_print = time.monotonic()

    try:
        while running:
            now = time.monotonic()
            if now >= next_pass:
                # Fixed-period passes like the companion's loop(), which
                # schedules `next += PERIOD_MS` rather than sleeping a period.
                drone.run_pass(PERIOD_S)
                next_pass += PERIOD_S
                if now - next_pass > 0.5:
                    next_pass = now

            if now >= next_print:
                next_print = now + 1.0
                from pursuit.protocol import SHOW_NAMES, STATE_NAMES
                print(f"  {STATE_NAMES.get(drone.state,'?'):9} "
                      f"light {SHOW_NAMES.get(drone.light(), '?'):9} "
                      f"alt {drone.alt:4.2f}m  yaw {drone.yaw:6.1f}  "
                      f"vbat {drone.vbat:.2f}V  |  "
                      f"ok {drone.accepted}  dropped {drone.dropped}  "
                      f"rejected {drone.bad_crc}  stale {drone.stale}")

            if args.seconds and (now - t_start) > args.seconds:
                break
            time.sleep(0.001)
    finally:
        drone.close()

    total = drone.accepted + drone.bad_crc + drone.stale
    print(f"\naccepted {drone.accepted}  rejected {drone.bad_crc}  "
          f"stale {drone.stale}  dropped-in-transit {drone.dropped}")
    if drone.corrupt and total:
        print(f"corruption was injected and {drone.bad_crc} packets were "
              f"rejected: CRC is doing its job")
    return 0


if __name__ == "__main__":
    sys.exit(main())
