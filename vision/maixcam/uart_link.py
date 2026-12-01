"""The MaixCAM side of the UART to the XIAO companion: protocol v3.

UART1 (A19 TX, A18 RX, /dev/ttyS1) at 460800 8N1, through the 1 kOhm series
resistors of the wiring sheet. UART0 is the Linux console and MaixPy's own
protocol port, so it is never used: boot messages would land in the
companion's receiver. Framing, payloads and checks are pursuit.protocol's
(the single description of the link); this file only moves bytes and keeps
time.

Clocks. Commands carry the MaixCAM's monotonic milliseconds (never 0). Each
telemetry packet echoes the last accepted command's t_ms and how long ago the
companion received it (echo_age_ms), so

    round trip = now - echo_t_ms - echo_age_ms

is the time the command and the reply spent on the line and in the queues,
without the companion's own wait for its next pass. The companion clock is
mapped onto ours with the smallest observed one-way delay (the least-delayed
packet is the truest), which is what the ToF frame's age needs.

Attitude. Telemetry attitude is kept in a pursuit.geometry.AttitudeHistory on
the MaixCAM clock (seconds), stamped at receive time minus the line time of
the packet, so the follow law can interpolate it at each frame's exposure,
exactly as the laptop path does with UDP telemetry.
"""
from __future__ import annotations

import time
from collections import deque

from pursuit.geometry import AttitudeHistory
from pursuit.protocol import (FRAME_HEADER, FRAME_TRAILER, MODE_FOLLOW,
                              MODE_GROUNDED, MODE_HANDBACK, MODE_IDLE,
                              ONBOARD_TELEM_SIZE, ST_ATT_VALID, ST_FC_ARMED,
                              ST_HEIGHT_VALID, UART_BAUD, UART_BITS_PER_BYTE,
                              REAR_CLEAR_M, ZONE_FLOOR, ZONE_NO_RETURN,
                              ZONE_VALID, Deframer,
                              OnboardCommand, OnboardTelemetry, ProtocolError,
                              TofFrame, decode_onboard, encode_frame,
                              ticks_diff)

LINE_S_PER_BYTE = UART_BITS_PER_BYTE / float(UART_BAUD)   # 21.7 us (calc)


def ms_of(t_s: float) -> int:
    """Monotonic seconds -> the wire's uint32 ms, never 0."""
    v = int(t_s * 1000.0) & 0xFFFFFFFF
    return v or 1


class UartLink:
    def __init__(self, port, clock=time.monotonic,
                 telemetry_max_age_s: float = 0.15):
        self.port = port
        self.clock = clock
        self.deframer = Deframer()
        self.telemetry: OnboardTelemetry | None = None
        self.telemetry_t: float | None = None        # our clock, received
        self.tof: TofFrame | None = None
        self.tof_t: float | None = None              # our clock, measured
        self.attitude_history = AttitudeHistory()
        self.telemetry_max_age_s = telemetry_max_age_s
        self.rtt_ms: float | None = None
        self._rtts: deque = deque(maxlen=64)
        self._offsets: deque = deque(maxlen=64)      # companion - ours, ms
        self.sent = 0
        self.send_errors = 0
        self.bad_payloads = 0
        self.telemetry_count = 0
        self.tof_count = 0
        self._telem_line_s = (FRAME_HEADER + ONBOARD_TELEM_SIZE
                              + FRAME_TRAILER) * LINE_S_PER_BYTE

    # ------------------------------------------------------------- sending --
    def send(self, cmd: OnboardCommand) -> bool:
        try:
            self.port.write(encode_frame(cmd.pack()))
        except (ProtocolError, OSError, ValueError) as exc:
            self.send_errors += 1
            self.last_error = str(exc)
            return False
        self.sent += 1
        return True

    # ----------------------------------------------------------- receiving --
    def poll(self) -> int:
        """Read whatever has arrived (never blocks); returns frames decoded."""
        try:
            data = self.port.read(-1, 0)
        except TypeError:                     # a port with read(len, timeout)
            data = self.port.read(len=-1, timeout=0)
        if not data:
            return 0
        now = self.clock()
        n = 0
        for fr in self.deframer.feed(bytes(data)):
            try:
                msg = decode_onboard(fr.payload)
            except ProtocolError:
                self.bad_payloads += 1
                continue
            n += 1
            if isinstance(msg, OnboardTelemetry):
                self._on_telemetry(msg, now)
            elif isinstance(msg, TofFrame):
                self._on_tof(msg, now)
            # An OnboardCommand echoed back is a wiring fault: ignored.
        return n

    def _on_telemetry(self, t: OnboardTelemetry, now: float) -> None:
        sent_at = now - self._telem_line_s          # when it left the XIAO
        self.telemetry, self.telemetry_t = t, now
        self.telemetry_count += 1
        self._offsets.append(ticks_diff(t.clock_ms, ms_of(sent_at)))
        if t.echo_t_ms:
            rtt = ticks_diff(ms_of(now), t.echo_t_ms) - t.echo_age_ms
            if 0 <= rtt < 1000:
                self._rtts.append(rtt)
                self.rtt_ms = float(sorted(self._rtts)[len(self._rtts) // 2])
        if t.has(ST_ATT_VALID):
            self.attitude_history.add(sent_at, t.roll_deg, t.pitch_deg,
                                      t.yaw_deg)

    def _on_tof(self, f: TofFrame, now: float) -> None:
        self.tof = f
        self.tof_count += 1
        off = self.clock_offset_ms
        self.tof_t = now
        if off is not None:
            # The front sensor's results were read at f.clock_ms (companion
            # clock); on ours that is clock_ms - offset, wrap-safe.
            ours = (f.clock_ms - int(round(off))) & 0xFFFFFFFF
            age_ms = ticks_diff(ms_of(now), ours)
            if 0 <= age_ms < 5000:
                self.tof_t = now - age_ms / 1000.0

    # ------------------------------------------------------------- reading --
    @property
    def clock_offset_ms(self) -> float | None:
        """Companion clock minus ours, from the least-delayed telemetry."""
        if not self._offsets:
            return None
        return float(max(self._offsets))

    @property
    def one_way_s(self) -> float:
        """What pursuit.control reads for its delay model."""
        return 0.5 * self.rtt_ms / 1000.0 if self.rtt_ms is not None else 0.0

    def telemetry_fresh(self, now: float | None = None) -> bool:
        if self.telemetry is None or self.telemetry_t is None:
            return False
        now = self.clock() if now is None else now
        return now - self.telemetry_t <= self.telemetry_max_age_s

    def tof_age_s(self, exposure_s: float) -> float:
        """Age of the newest ToF frame at a camera exposure (s, + = older)."""
        if self.tof_t is None:
            return float("inf")
        return float(exposure_s - self.tof_t)

    def mode(self) -> int | None:
        return self.telemetry.mode if self.telemetry_fresh() else None

    def fc_armed(self) -> bool:
        t = self.telemetry
        return bool(t is not None and self.telemetry_fresh()
                    and t.has(ST_FC_ARMED))

    def on_ground(self) -> bool:
        """On the floor with Betaflight disarmed, by fresh telemetry. No
        telemetry is NOT the ground: the binding then waits."""
        t = self.telemetry
        if t is None or not self.telemetry_fresh():
            return False
        return t.mode in (MODE_IDLE, MODE_GROUNDED) and not t.has(ST_FC_ARMED)

    def following(self) -> bool:
        return self.mode() == MODE_FOLLOW

    def resting(self) -> bool:
        """Grounded, idle or handed back: the gesture latches reset."""
        return self.mode() in (MODE_IDLE, MODE_GROUNDED, MODE_HANDBACK)

    def height_m(self) -> float | None:
        t = self.telemetry
        if t is None or not self.telemetry_fresh() or \
                not t.has(ST_HEIGHT_VALID):
            return None
        return float(t.height_m)

    def rear_clear(self) -> bool:
        """True only when a rear sensor reports nothing nearer than
        REAR_CLEAR_M (protocol.py, the companion's number too). The same rule
        as the companion's shield_rear_clear: a NO_RETURN counts at its
        guaranteed range; a FLOOR is a return at its own distance, and the
        companion only calls one that at or past the guaranteed range.
        ABSENT, BLIND, INVALID and MASKED are not clear: with no rear sensor
        it never backs away."""
        t = self.telemetry
        if t is None or not self.telemetry_fresh():
            return False
        z = t.rear
        return z.state in (ZONE_VALID, ZONE_NO_RETURN, ZONE_FLOOR) and \
            z.metres >= REAR_CLEAR_M

    def stats(self) -> dict:
        d = self.deframer
        return {"sent": self.sent, "send_errors": self.send_errors,
                "frames": d.frames, "crc_errors": d.crc_errors,
                "bad_lengths": d.bad_lengths, "bad_payloads": self.bad_payloads,
                "telemetry": self.telemetry_count, "tof": self.tof_count,
                "rtt_ms": self.rtt_ms}
