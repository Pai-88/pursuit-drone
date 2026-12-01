"""UDP transport to the drone, with a watchdog in both directions.

Two independent failure modes, two independent guards:

  laptop stops sending   the *firmware* must notice and level off. That guard
                         lives on the ESP32; nothing here can help once the
                         laptop is wedged. What this module guarantees is that
                         packets keep flowing at a steady rate whether or not
                         vision is producing anything, so silence genuinely
                         means "the sender died" and not "no target visible".

  drone stops replying   this module notices (`link_up` goes false) and the
                         HUD says so. The drone is still flying on its own
                         watchdog; the operator needs to know they are blind.

Sending never blocks and never raises. A vision pipeline that stalls because
the drone was switched off is worse than useless: errors are counted and
surfaced, not propagated.
"""
from __future__ import annotations

import socket
import threading
import time
import weakref
from collections import OrderedDict

from .config import LinkConfig
from .geometry import AttitudeHistory
from .protocol import (FLAG_ALT_HOLD, FLAG_ARMED, FLAG_FAILSAFE, Command,
                       ProtocolError,
                       TELEM_SIZE, Telemetry, is_newer)
from .status_light import held_light


# A round trip over a SoftAP on the same desk is single-digit
# milliseconds. This is the ceiling past which a sample is a command
# gap rather than a latency measurement.
RTT_PLAUSIBLE_MS = 250.0

# The companion (firmware/src/companion/main_companion.cpp) runs one 50 Hz
# loop: it drains every pending command at the top of a pass and sends
# telemetry at the bottom. So (2026-11-18, review H3):
#   * an accepted command's stamp comes back in the telemetry of the pass that
#     accepted it, after waiting 0..20 ms (mean 10) for that pass to start;
#   * the attitude in a telemetry packet is the MSP_ATTITUDE reply requested at
#     the end of the PREVIOUS pass, about one period old when it is sent.
COMPANION_PERIOD_S = 0.020
ATTITUDE_AGE_AT_SEND_S = COMPANION_PERIOD_S

_current: "weakref.ref[DroneLink] | None" = None


def current_link() -> "DroneLink | None":
    """The most recently opened, still-open DroneLink in this process.

    Lets the controller find the telemetry history when the caller passes a
    frame timestamp but never attached a link explicitly
    (FollowController.attach_link is the explicit route)."""
    link = _current() if _current is not None else None
    if link is None or not link.enabled:
        return None
    return link


class LinkStats:
    __slots__ = ("sent", "send_errors", "received", "rejected", "stale",
                 "last_rx_ms", "last_tx_ms", "rtt_ms", "rtt_samples",
                 "rtt_unmatched")

    def __init__(self):
        self.sent = 0
        self.send_errors = 0
        self.received = 0
        self.rejected = 0        # bad magic / version / CRC
        self.stale = 0           # arrived out of order
        self.last_rx_ms = 0.0
        self.last_tx_ms = 0.0
        self.rtt_ms = 0.0
        self.rtt_samples = 0     # echoes that produced a round-trip sample
        self.rtt_unmatched = 0   # echoed stamps this link never sent


class DroneLink:
    def __init__(self, cfg: LinkConfig):
        self.cfg = cfg
        self.stats = LinkStats()
        self.telemetry: Telemetry | None = None

        self._sock: socket.socket | None = None
        self._rx: socket.socket | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._last_seq = -1
        self._last_rx_t: float | None = None   # monotonic, last accepted packet
        self.restarts = 0        # telemetry sessions restarted after silence
        self._t0 = time.monotonic()
        # Stamp -> monotonic send time, for every stamp this link put on the
        # wire. An echo is only a round trip if it is one of OUR stamps: after
        # a laptop restart the companion keeps echoing the previous session's
        # last stamp, and against a fresh clock that number can land inside
        # the plausible window and poison the estimate.
        self._sent_stamps: "OrderedDict[int, float]" = OrderedDict()
        # The last echoed command stamp already counted toward RTT.
        self._last_rtt_stamp: int = 0
        # Telemetry attitude keyed by the laptop time the SAMPLE was taken,
        # for interpolating at a frame's exposure time.
        self.attitude_history = AttitudeHistory()

        if cfg.enabled:
            self._open()

    # ----------------------------------------------------------------- setup --
    def _open(self) -> None:
        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self._sock.setblocking(False)

            self._rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self._rx.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._rx.bind(("0.0.0.0", self.cfg.telem_port))
            self._rx.settimeout(0.2)

            self._thread = threading.Thread(target=self._rx_loop,
                                            name="telemetry", daemon=True)
            self._thread.start()
            global _current
            _current = weakref.ref(self)
        except OSError as exc:                            # pragma: no cover
            print(f"  link: could not open sockets ({exc}): running offline")
            self.close()

    # ------------------------------------------------------------------ send --
    def send(self, cmd: Command) -> bool:
        if self._sock is None:
            return False
        # Stamp t_ms HERE, with this link's clock, overwriting whatever the
        # controller wrote. The drone echoes this stamp back in telemetry and
        # the round-trip is computed against the same clock that wrote it:
        # any other arrangement compares two unrelated epochs and produces a
        # number that is silently filtered as implausible, which is exactly
        # what the e2e loop caught: rtt stuck at 0.0 and the lead
        # compensation never calibrating.
        # +1: stamp 0 is what the companion echoes before it has accepted
        # anything, so a command sent in this link's first millisecond must
        # not carry it.
        cmd.t_ms = (int(self._now_ms()) + 1) & 0xFFFFFFFF
        try:
            raw = cmd.pack()
        except ProtocolError as exc:
            # A non-finite setpoint reached the packer. Dropping the packet is
            # correct: the firmware's watchdog handles the gap, whereas a
            # corrupt command would be acted on.
            self.stats.send_errors += 1
            print(f"  link: refusing to send malformed command: {exc}")
            return False

        # One copy. Back-to-back copies used to be sent here, but they left
        # within microseconds of each other and so fell inside the same WiFi
        # loss burst; the CommandPump's keepalive is what spreads packets out
        # in time.
        try:
            self._sock.sendto(raw, (self.cfg.host, self.cfg.port))
        except OSError:
            # Host unreachable is the normal state when the drone is off.
            self.stats.send_errors += 1
            return False

        self.stats.sent += 1
        self.stats.last_tx_ms = self._now_ms()
        with self._lock:
            # Two sends within one millisecond share a stamp; keep the FIRST
            # send time, which is what the earliest-accepted packet carried.
            self._sent_stamps.setdefault(cmd.t_ms, time.monotonic())
            while len(self._sent_stamps) > 512:
                self._sent_stamps.popitem(last=False)
        return True

    # -------------------------------------------------------------- receive --
    def _rx_loop(self) -> None:
        while not self._stop.is_set():
            try:
                raw, _addr = self._rx.recvfrom(512)
            except socket.timeout:
                continue
            except OSError:
                break

            self._handle(raw, time.monotonic())

    def _handle(self, raw: bytes, rx_t: float) -> bool:
        """One received datagram. True if it was accepted as telemetry."""
        if len(raw) != TELEM_SIZE:
            self.stats.rejected += 1
            return False
        try:
            telem = Telemetry.unpack(raw)
        except ProtocolError:
            self.stats.rejected += 1
            return False

        with self._lock:
            # After a silence longer than the link timeout the companion
            # may have rebooted and restarted its telemetry seq from 1.
            # Without this, every packet of the new session would be
            # "older" than the last one seen and the link would stay down
            # until the counter climbed past the old value. The echoed
            # stamps of the old session mean nothing either, so the
            # round-trip estimate starts again.
            silent_ms = (rx_t - self._last_rx_t) * 1000.0 \
                if self._last_rx_t is not None else 0.0
            if self._last_seq >= 0 and silent_ms > self.cfg.timeout_ms:
                self._last_seq = -1
                self._last_rtt_stamp = 0
                self.stats.rtt_ms = 0.0
                self.restarts += 1
            if self._last_seq >= 0 and not is_newer(telem.seq,
                                                    self._last_seq):
                self.stats.stale += 1
                return False
            self._last_seq = telem.seq
            self._last_rx_t = rx_t
            self.telemetry = telem
            self.stats.received += 1
            self.stats.last_rx_ms = self._now_ms()

            # The companion echoes the t_ms of the last command it
            # ACCEPTED (main_companion.cpp: t.t_ms = last_cmd_t_ms), so
            # matching it to the moment WE sent that stamp is a true round
            # trip on one clock.
            #
            # Each echoed stamp is usable ONCE. Telemetry flows at 50 Hz
            # whether or not new commands arrive, so a repeated stamp does
            # not mean a slow round trip: it means nothing new has been
            # accepted, and its age is the length of the gap. Measured on
            # hardware: six seconds of commands then five of silence
            # reported rtt 1641 ms on a link that pings in 3.2 ms.
            stamp = telem.t_ms
            if stamp and stamp != self._last_rtt_stamp:
                self._last_rtt_stamp = stamp
                sent_at = self._sent_stamps.get(stamp)
                if sent_at is None:
                    self.stats.rtt_unmatched += 1
                else:
                    rtt = (rx_t - sent_at) * 1000.0
                    # A real round trip over a SoftAP is tens of ms at
                    # worst. Anything past this is a gap, not a latency.
                    if 0.0 <= rtt < RTT_PLAUSIBLE_MS:
                        self.stats.rtt_samples += 1
                        self.stats.rtt_ms = (
                            rtt if self.stats.rtt_ms == 0.0
                            else 0.85 * self.stats.rtt_ms + 0.15 * rtt)

        # Attitude, stamped with when it was SAMPLED on our clock: the
        # downlink one-way plus the companion's one-loop MSP lag.
        self.attitude_history.add(rx_t - self.telemetry_age_s,
                                  telem.roll, telem.pitch, telem.yaw)
        return True

    # ------------------------------------------------------------------ state --
    def _now_ms(self) -> float:
        return (time.monotonic() - self._t0) * 1000.0

    @property
    def one_way_s(self) -> float:
        """Estimated one-way link latency, seconds.

        RTT/2 overstates it: the round trip also contains the wait for the
        companion's next 50 Hz pass (uniform 0..20 ms) before the echo can go
        out. Remove its mean, then halve. 0 until a round trip is measured."""
        rtt_s = self.stats.rtt_ms * 1e-3
        if rtt_s <= 0.0:
            return 0.0
        return max(0.0, (rtt_s - 0.5 * COMPANION_PERIOD_S) * 0.5)

    @property
    def telemetry_age_s(self) -> float:
        """How old the attitude in a telemetry packet is when it arrives."""
        return self.one_way_s + ATTITUDE_AGE_AT_SEND_S

    @property
    def link_up(self) -> bool:
        if self.stats.received == 0:
            return False
        return (self._now_ms() - self.stats.last_rx_ms) < self.cfg.timeout_ms

    @property
    def enabled(self) -> bool:
        return self._sock is not None

    def close(self) -> None:
        global _current
        if _current is not None and _current() is self:
            _current = None
        self._stop.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=0.5)
        for sock in (self._sock, self._rx):
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
        self._sock = self._rx = self._thread = None

    def __enter__(self) -> "DroneLink":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


class RateLimiter:
    """Fixed-rate gate for the send loop.

    Vision runs at whatever the detector manages; the control link must run at
    a constant rate regardless, because the firmware infers link health from
    packet arrival timing.
    """

    def __init__(self, hz: float):
        self.period = 1.0 / max(hz, 1e-3)
        self._next = time.monotonic()

    def ready(self) -> bool:
        now = time.monotonic()
        if now < self._next:
            return False
        # Skip missed slots rather than bursting to catch up after a stall.
        self._next = max(now, self._next + self.period)
        return True


class CommandPump:
    """Send at a constant rate, independent of how fast vision runs.

    This exists to make the drone able to tell three situations apart, because
    each one wants a different response:

      fresh commands arriving   follow them
      link alive, FAILSAFE set  laptop is fine, it just cannot see the target
                                -- hold position and wait
      nothing arriving at all   the laptop or the WiFi is gone -- land

    Without a pump the second and third cases look identical from the ESP32,
    and the only safe reading of "silence" is the pessimistic one, so the drone
    would land every time the subject stepped behind a sofa.

    Critically, a command older than `stale_ms` is NOT repeated. Re-sending a
    stale hard-left yaw at 30Hz would fly the aircraft into a wall at constant
    speed while looking, from the firmware's side, like a perfectly healthy
    link. Past that age the pump substitutes a neutral HOLD command.

    HOLD keeps ARM (2026-11-18, electronics review). The
    companion (firmware/src/companion/companion.cpp) reads a valid command
    WITHOUT the ARM flag as "operator released arm" and starts a controlled
    DESCEND (and aborts a take-off into BLIND_LAND); with ARM and FAILSAFE it
    levels and holds the height it had. The substitute used to carry only
    ALT_HOLD|FAILSAFE, so every vision stall over 150 ms dipped the aircraft
    and it climbed back when vision returned. The substitute now copies ARM
    (and ALT_HOLD) from the last command the operator's side submitted. Only
    the operator path clears ARM: `submit()` of an unarmed command, or
    `set_armed(False)` from the deadman/arm input, which takes effect on the
    very next packet even while vision is stalled.

    Fresh commands go out IMMEDIATELY on `submit()` (no wait for the next
    keepalive slot, which cost up to one 33 ms period of latency); the
    keepalive thread then sends at `hz` whenever nothing fresher has been sent
    for one period.
    """

    def __init__(self, link: "DroneLink", hz: float, stale_ms: float = 150.0):
        self.link = link
        self.period = 1.0 / max(hz, 1e-3)
        self.stale_s = stale_ms / 1000.0
        self.substituted = 0
        self.immediate = 0           # packets sent from submit()

        self._cmd: Command | None = None
        self._cmd_at = 0.0
        self._seq = 0
        # Operator arm override: None = follow the submitted command's ARM.
        self._armed_override: bool | None = None
        self._lock = threading.Lock()
        self._send_lock = threading.Lock()
        self._last_send = 0.0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def submit(self, cmd: Command) -> None:
        with self._lock:
            self._cmd = cmd
            self._cmd_at = time.monotonic()
            # A fresh operator-side command restates the arm state itself.
            self._armed_override = None
        if self._thread is not None:
            self._send_now()
            self.immediate += 1

    def set_armed(self, armed: bool) -> None:
        """Deadman / arm input. False clears ARM on the next packet, fresh or
        substituted, without waiting for vision. True only re-allows the ARM
        the submitted command carries; it never adds ARM by itself."""
        with self._lock:
            self._armed_override = bool(armed)

    def _arm_bit(self, cmd: Command) -> int:
        armed = bool(cmd.flags & FLAG_ARMED)
        if self._armed_override is False:
            armed = False
        return FLAG_ARMED if armed else 0

    def _next_packet(self) -> Command | None:
        # The pump owns the wire sequence: every packet it emits, fresh or substituted, takes the next number
        # from ONE counter. Before 2026-11-18 a substituted failsafe advanced the pump's counter while the
        # vision's own commands kept their lower numbers, so after any stall the aircraft (which accepts only
        # strictly newer sequence numbers) rejected about 2 s of fresh commands, read that as a dead link and
        # committed to a landing on a healthy link. Test: tests/test_pump_sequence.py.
        with self._lock:
            cmd, age_at = self._cmd, self._cmd_at
            if cmd is None:
                return None
            self._seq = (self._seq + 1) & 0xFFFFFFFF
            arm = self._arm_bit(cmd)
            if (time.monotonic() - age_at) <= self.stale_s:
                flags = (cmd.flags & ~FLAG_ARMED) | arm
                return Command(seq=self._seq, t_ms=cmd.t_ms, roll=cmd.roll, pitch=cmd.pitch,
                               yaw_rate=cmd.yaw_rate, alt_sp=cmd.alt_sp, flags=flags,
                               light=cmd.light, light_rgb=cmd.light_rgb)
            self.substituted += 1
            # HOLD: level, no yaw, last altitude setpoint, FAILSAFE flagged,
            # ARM and ALT_HOLD as the operator side last stated them. The
            # status light never says LOCKED on a substitute: the laptop has
            # stopped looking (held_light: SEARCHING stays, else UNSURE).
            return Command(seq=self._seq, t_ms=cmd.t_ms,
                           roll=0.0, pitch=0.0, yaw_rate=0.0,
                           alt_sp=cmd.alt_sp,
                           flags=(cmd.flags & FLAG_ALT_HOLD) | FLAG_FAILSAFE | arm,
                           light=held_light(cmd.light))

    def _send_now(self) -> None:
        with self._send_lock:
            packet = self._next_packet()
            if packet is not None:
                self.link.send(packet)
                self._last_send = time.monotonic()

    def _loop(self) -> None:
        while not self._stop.is_set():
            if time.monotonic() - self._last_send >= self.period:
                self._send_now()
            self._stop.wait(self.period * 0.25)

    def start(self) -> "CommandPump":
        if self._thread is None and self.link.enabled:
            self._thread = threading.Thread(target=self._loop,
                                            name="cmd-pump", daemon=True)
            self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=0.5)
            self._thread = None
