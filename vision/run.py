#!/usr/bin/env python3
"""Run the follow-me pipeline.

    python run.py --target alex              # webcam, link off: the test rig
    python run.py --target alex --link       # send to the drone
    python run.py --source clip.mp4 --target alex
    python run.py --headless --target alex   # no window, prints setpoints

    python run.py --source fpv:1 --camera configs/c04.yaml --target alex --link
    python run.py --source fpv:1 --record runs/flight1.avi   # raw + .csv

With `--link` omitted nothing is transmitted: the pipeline runs, the HUD shows
exactly the setpoints it *would* send, and you can verify the whole loop on a
laptop with no aircraft in the room. That is the intended way to tune it.

Threads (2026-11-18). Nothing that can stall (a window
drag, a slow disk, a camera that blocks in read()) shares a thread with the
command path any more:

    capture   grab, stamp time.monotonic(), keep only the newest frame
    vision    health gate -> detect -> track -> lock -> control -> arbiter
              -> pump.submit()   (the pump sends at once, 30 Hz keepalive)
    recorder  raw frames + timestamp CSV to disk
    cmd-pump  link.CommandPump: a submitted command goes out at once (from
              the vision thread, under the pump's send lock); this thread
              sends the 30 Hz keepalive in between
    main      HUD drawing, imshow, waitKey (macOS requires the main thread)

Keys (the same everywhere unless noted):

    SPACE  deadman, HELD (autorepeat sustains it), never latched
    r      reset the lock          t   show or hide the other tracks
    f      full screen             h   spotlight on or off
    p      pause vision            x / Esc   quit
    q      quit, only when no keyboard pilot is active (it is yaw-left there)

With the keyboard pilot (--keyboard, or no gamepad found) w a s d, q e, i k
and 1 2 3 fly the aircraft (see pursuit/pilot.py), so no run.py key uses
them.

Arming is a HELD deadman, never a latch, and it starts SAFE. The flag rides in
every packet, so a firmware that respects it will not spin a motor because a
Python process was left running.
"""
from __future__ import annotations

import argparse
import os
import signal
import sys
import time

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import threading                                                # noqa: E402

from pursuit.arbiter import Arbiter, FlightMode                 # noqa: E402
from pursuit.config import Config                              # noqa: E402
from pursuit.frontend import (FileFrameSource, FrontEndConfig,  # noqa: E402
                              LatestFrameCapture, RawRecorder,
                              VideoStatus)
from pursuit.protocol import Command                            # noqa: E402
from pursuit.hud import Hud                                     # noqa: E402
from pursuit.link import CommandPump, DroneLink                 # noqa: E402
from pursuit.lock import LockState                              # noqa: E402
from pursuit.pilot import KeyboardPilot, make_pilot             # noqa: E402
from pursuit.pipeline import Pipeline                           # noqa: E402


def screen_aspect() -> float | None:
    """Width/height of the display, for padding a full-screen canvas.

    OpenCV cannot answer this and asking it is actively misleading:
    `getWindowImageRect` reports the IMAGE it was last given, not the window.
    Measured on this machine, a 1952x1268 image in a full-screen window
    reports back exactly (0, 0, 1952, 1268), so deriving the screen aspect
    from it is circular, hands back the aspect you already had, and the
    padding silently does nothing. That bug shipped once already.
    """
    import re
    import subprocess
    if sys.platform == "darwin":
        try:
            out = subprocess.run(["system_profiler", "SPDisplaysDataType"],
                                 capture_output=True, text=True,
                                 timeout=10).stdout
            # First match is the built-in panel on a laptop. Multi-monitor
            # setups should pass --aspect rather than hope.
            m = re.search(r"Resolution:\s*(\d+)\s*x\s*(\d+)", out)
            if m and int(m.group(2)):
                return int(m.group(1)) / int(m.group(2))
        except Exception:
            pass
    try:
        import tkinter
        root = tkinter.Tk()
        root.withdraw()
        a = root.winfo_screenwidth() / max(root.winfo_screenheight(), 1)
        root.destroy()
        return a
    except Exception:
        return None




def fourcc_str(value) -> str:
    """CAP_PROP_FOURCC comes back as a float holding four packed chars."""
    try:
        v = int(value)
    except (TypeError, ValueError):
        return "?"
    if v <= 0:
        return "?"
    chars = "".join(chr((v >> (8 * i)) & 0xFF) for i in range(4))
    return chars if chars.isprintable() else f"0x{v:08x}"


def configure_fpv(cap, fe: FrontEndConfig) -> str:
    """Ask a UVC receiver for the analog camera's mode, report what stuck.

    A receiver silently gives the nearest mode it has, so ASK is not GOT.
    YUYV first: uncompressed, so no MJPEG encoder in the receiver adding a
    frame of latency and blocking artefacts; MJPG as the fallback, which many
    cheap receivers only offer at full frame rate. The log line is the record
    of what the run actually used.
    """
    got_fourcc = "?"
    for code in fe.fpv_fourcc:
        try:
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*code))
        except Exception:
            pass
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, fe.fpv_width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, fe.fpv_height)
        cap.set(cv2.CAP_PROP_FPS, fe.fpv_fps)
        got_fourcc = fourcc_str(cap.get(cv2.CAP_PROP_FOURCC))
        if got_fourcc == code:
            break
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    got = f"{got_fourcc} {w}x{h} @{fps:.2f}fps"
    asked = (f"{'/'.join(fe.fpv_fourcc)} {fe.fpv_width}x{fe.fpv_height} "
             f"@{fe.fpv_fps}fps")
    return f"got {got}  (asked {asked})"


def open_source(cfg: Config, source: str | None,
                fe: FrontEndConfig | None = None):
    """Returns (cap, label, live, mirror).

    `mirror` is NOT the same question as `live`, and conflating them was a bug.
    A laptop webcam faces the operator, so mirroring it makes left/right read
    naturally while you test. The drone's camera faces AWAY from the operator
    and is already in the airframe's frame of reference -- mirroring that feed
    puts a target on the aircraft's left into the right of the image, and the
    control loop then steers away from the person it is trying to follow.

    Until 2026-08-20 the flip was gated on `live`, which is true for a network
    stream as well as a webcam, so pointing --source at the drone would have
    inverted every lateral correction. Never caught because the pipeline had
    only ever been run against a webcam.
    """
    fe = fe if fe is not None else FrontEndConfig()
    if source is None and cfg.source.url:
        source = cfg.source.url

    if source is None:
        cap = cv2.VideoCapture(cfg.source.camera)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, cfg.source.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg.source.height)
        cap.set(cv2.CAP_PROP_FPS, cfg.source.fps)
        # A camera silently gives you the nearest mode it has rather than
        # refusing, so ASK is not GOT.
        got_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        got_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        label = f"camera {cfg.source.camera}  {got_w}x{got_h}"
        if (got_w, got_h) != (cfg.source.width, cfg.source.height):
            label += (f"  (asked {cfg.source.width}x{cfg.source.height}, "
                      f"camera has no such mode)")
        live, mirror = True, cfg.source.flip
    elif source.startswith(("http://", "https://", "rtsp://", "udp://")):
        cap = cv2.VideoCapture(source)
        # A network stream buffers by default, which on a control loop means
        # steering on frames that are already a second old.
        try:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception:
            pass
        label, live, mirror = source, True, False
    elif source.startswith("fpv:") and source[4:].isdigit():
        # Analog FPV: the aircraft's camera arrives through a 5.8 GHz USB (UVC)
        # receiver, so it shows up as a LOCAL device index exactly like a
        # webcam -- but it is the aircraft's view, so it is never mirrored.
        cap = cv2.VideoCapture(int(source[4:]))
        try:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception:
            pass
        mode = configure_fpv(cap, fe)
        label, live, mirror = (f"fpv receiver {source[4:]}  {mode}",
                               True, False)
    elif source.isdigit():
        cap = cv2.VideoCapture(int(source))
        label, live, mirror = f"camera {source}", True, cfg.source.flip
    else:
        cap = cv2.VideoCapture(source)
        label, live, mirror = source, False, False

    if not cap.isOpened():
        raise SystemExit(f"could not open {label}")
    return cap, label, live, mirror


def is_analog(source: str | None) -> bool:
    return bool(source) and source.startswith("fpv:")


def check_camera_args(args) -> None:
    """Refuse to fly an analog camera with no lens model.

    The C04's wide lens is nothing like the default 65 degree pinhole the
    controller assumes, so every pixel-to-angle conversion (attitude
    compensation, range) would be wrong in a way the HUD cannot show. Bench
    runs without --link are allowed; transmitting is not.
    """
    if args.camera and not os.path.exists(args.camera):
        raise SystemExit(f"--camera: no such file: {args.camera}")
    if args.link and is_analog(args.source) and not args.camera:
        raise SystemExit(
            "refusing to start: --link with an analog fpv: source needs the "
            "lens model.\n"
            "  pass --camera PATH (a calibrated camera profile YAML for the "
            "BetaFPV C04),\n"
            "  or drop --link to run on the bench without transmitting.")


def is_loopback(host: str | None) -> bool:
    """True for this machine's own addresses (sim_drone.py listens there)."""
    import ipaddress
    if not host:
        return False
    if host.strip().lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host.strip()).is_loopback
    except ValueError:
        return False


def check_link_args(args, host: str, bench_only: bool = False) -> None:
    """What may transmit to an aircraft (review items 11 and 19).

    The old guard only looked for the text "fpv:", so a mirrored webcam, a
    recording or the laptop's own camera could steer a live aircraft open
    loop. Now, to any host that is not loopback:
      * vision may steer only from the aircraft's own camera: an fpv:N
        source (never mirrored) with a camera profile, and a --target;
      * --bench-source allows any picture for the stage-1 bench gates, but
        then vision can never command: FOLLOW is refused and only the pilot
        (MANUAL or ASSIST) flies;
      * a profile marked bench_only never transmits.
    To loopback (sim_drone.py) anything goes, so the bench rig keeps working.
    """
    if not getattr(args, "link", False):
        return
    bench = bool(getattr(args, "bench_source", False))
    if not getattr(args, "target", None) and not bench:
        raise SystemExit(
            "refusing to start: --link needs --target, the one enrolled "
            "person to follow (without it any enrolled face could be "
            "followed).")
    if is_loopback(host):
        return
    if bench_only:
        raise SystemExit("refusing to start: this --config is marked "
                         "bench_only and may not transmit to an aircraft.")
    if bench:
        return
    if not (is_analog(getattr(args, "source", None))
            and getattr(args, "camera", None)):
        raise SystemExit(
            f"refusing to start: --link to {host} needs the aircraft's own "
            f"camera (--source fpv:N with --camera PATH).\n"
            f"  a webcam, file or stream is not the aircraft's view and would "
            f"steer it open loop.\n"
            f"  for the pilot-only bench gates add --bench-source (vision "
            f"never commands), or send to 127.0.0.1 (sim_drone.py).")


def load_camera(cfg: Config, path: str | None) -> str:
    """Set cfg.camera_profile and validate it if the geometry module can."""
    if not path:
        return ""
    cfg.camera_profile = path
    try:
        from pursuit.geometry import CameraModel          # control-side API
    except ImportError:
        return f"{path} (not validated: geometry.CameraModel not present)"
    if not hasattr(CameraModel, "from_yaml"):
        return f"{path} (not validated: CameraModel.from_yaml not present)"
    try:
        model = CameraModel.from_yaml(path)
    except Exception as exc:
        raise SystemExit(f"--camera {path}: {exc}")
    cal = "calibrated" if getattr(model, "calibrated", False) else \
        "UNCALIBRATED (nominal numbers)"
    return f"{path}  {getattr(model, 'name', '') or ''}  {cal}".replace(
        "    ", "  ")


# Keys that act on run.py itself. None of them may collide with the keyboard
# pilot's flying keys (w a s d q e i k 1 2 3 SPACE), which is why the
# spotlight is on h, not s (s is pitch back).
KEY_ACTIONS = {
    ord("x"): "quit", 27: "quit",
    ord("r"): "reset", ord("t"): "tracks", ord("f"): "fullscreen",
    ord("h"): "spotlight", ord("p"): "pause",
}
PILOT_KEYS = frozenset(ord(c) for c in "wasdqeik123 ")


def key_action(key: int, keyboard_pilot: bool) -> str | None:
    """What a key press does in run.py ("quit", "reset", ...), or None.

    q quits only without a keyboard pilot: with one, q is yaw left, and a
    quit key under the pilot's left hand ends the session mid-turn."""
    if key == ord("q"):
        return None if keyboard_pilot else "quit"
    if key == ord(" "):
        return "deadman"
    return KEY_ACTIONS.get(key)


class FillAspect:
    """The full-screen canvas aspect, worked out the first time it is
    needed. --aspect wins; otherwise the screen is probed on the first
    full-screen request (at start with --fullscreen, or the first [f]), not
    once at start-up only, which left a window opened normally with no
    aspect for ever."""

    def __init__(self, forced: float | None = None, probe=None):
        self.forced = forced
        self.probe = probe if probe is not None else screen_aspect
        self._value: float | None = forced
        self._probed = forced is not None

    @property
    def probed(self) -> bool:
        return self._probed

    def get(self) -> float | None:
        if not self._probed:
            self._probed = True
            self._value = self.probe()
        return self._value


def front_summary(fe: FrontEndConfig, cfg: Config) -> str:
    """The `front:` start-up line. The latency shown is the one the
    controller actually subtracts (ControlConfig.video_latency_s), the only
    place it is applied."""
    return (f"front:  health gate {'on' if fe.health_gate else 'OFF'}"
            f"{' + frozen check' if fe.frozen_check else ''}"
            f"  latency {cfg.control.video_latency_s * 1e3:.0f}ms"
            f"{'  deinterlace' if fe.deinterlace else ''}"
            f"{'  clahe' if fe.clahe else ''}")


class Shared:
    """State crossing the vision / GUI boundary. Every field is a single
    reference assignment (atomic under the GIL); `actions` is the only path
    by which the GUI changes the pipeline, applied between frames."""

    def __init__(self):
        self.running = True
        self.armed = False
        self.paused = False
        self.actions: list[str] = []
        self.cond = threading.Condition()
        self.snapshot = None          # (result, outgoing, pilot_in, no_video)
        self.version = 0

    def publish(self, snap) -> None:
        with self.cond:
            self.snapshot = snap
            self.version += 1
            self.cond.notify_all()


class VisionLoop:
    """The vision thread: health gate, detector, tracker, lock, controller,
    arbiter, and the pump. One `step()` per frame or per empty tick.

    A class rather than a closure in main() so a test can drive it with fake
    sources, pilots and pumps."""

    def __init__(self, cfg: Config, fe: FrontEndConfig, src, pipe, link, pump,
                 sh: Shared, stats: dict, pilot=None, arbiter=None,
                 deadman=None, recorder=None, headless: bool = False,
                 max_frames: int = 0, clock=time.monotonic):
        self.cfg, self.fe, self.src, self.pipe = cfg, fe, src, pipe
        self.link, self.pump, self.sh, self.stats = link, pump, sh, stats
        self.pilot, self.arbiter, self.deadman = pilot, arbiter, deadman
        self.recorder = recorder
        self.headless, self.max_frames = headless, max_frames
        self.clock = clock
        t = clock()
        self.last_poll = self.last_arb = self.last_dm = t
        self.last_frame_t = t
        self.last_vision: tuple[Command, float] | None = None
        self.result = None
        self.pilot_in = None
        self.tick_s = 1.0 / max(cfg.link.send_hz, 1.0)

    # -- operator input -------------------------------------------------
    def arbitrate(self, vision_cmd):
        now = self.clock()
        self.pilot_in = self.pilot.poll(now, max(now - self.last_poll, 1e-3))
        self.last_poll = now
        # The measured height, so mode changes are bumpless (review item 42,
        # GS-07): the arbiter seeds its setpoint from it on every mode entry,
        # and the follow law's setpoint is held at it while not following.
        alt = None
        link = getattr(self, "link", None)
        if link is not None and link.enabled and link.link_up and \
                link.telemetry is not None:
            alt = float(link.telemetry.alt)
        flying = None
        if alt is not None:
            from pursuit.protocol import STATE_FLYING
            flying = link.telemetry.state == STATE_FLYING
        out = self.arbiter.update(self.pilot_in, vision_cmd,
                                  now - self.last_arb, measured_alt=alt,
                                  flying=flying)
        self.last_arb = now
        ctl = getattr(getattr(self, "pipe", None), "controller", None)
        if self.arbiter.mode.value != "FOLLOW" and \
                hasattr(ctl, "seed_altitude"):
            ctl.seed_altitude(alt)
        self.sh.armed = bool(self.pilot_in.deadman)
        return out

    def poll_deadman(self) -> bool:
        """--no-pilot arm state: the held SPACE deadman, polled every loop."""
        if self.deadman is None:
            return False
        now = self.clock()
        held = self.deadman.poll(now, max(now - self.last_dm, 1e-3)).deadman
        self.last_dm = now
        return bool(held)

    def push_arm(self) -> None:
        # Every loop, frame or not: a released deadman clears ARM on the very
        # next packet even while vision is stalled or paused.
        if self.pump is not None:
            self.pump.set_armed(bool(self.sh.armed))

    def recent_vision(self, now: float):
        """The last fresh vision command, while it is still young enough to
        act on. Older than the video-fail window it is not offered."""
        if self.last_vision is None:
            return None
        cmd, t_cmd = self.last_vision
        return cmd if (now - t_cmd) < self.fe.video_fail_s else None

    # -- one iteration --------------------------------------------------
    def step(self) -> bool:
        """One frame (or one empty tick). False when the loop should end."""
        sh, stats, pump, arbiter = self.sh, self.stats, self.pump, self.arbiter
        fr = self.src.get(timeout=self.tick_s)
        # Apply GUI actions between frames, never mid-frame.
        while sh.actions:
            act = sh.actions.pop(0)
            if act == "reset":
                self.pipe.reset()
                print("  lock reset")

        if fr is None:
            if self.src.eof:
                return False
            # No frame this tick. Keep the pilot path alive (manual flight
            # must not depend on video) and say when video is gone.
            now = self.clock()
            gone = now - self.last_frame_t
            if arbiter is not None:
                out = self.arbitrate(self.recent_vision(now))
                if pump is not None:
                    pump.submit(out)
                self.push_arm()
                if self.result is not None and gone >= self.fe.video_fail_s:
                    stats["no_video_ticks"] += 1
                    sh.publish((self.result, out, self.pilot_in, gone))
            else:
                sh.armed = self.poll_deadman()
                self.push_arm()
                if gone >= self.fe.video_fail_s:
                    stats["no_video_ticks"] += 1
                    if self.result is not None:
                        sh.publish((self.result, None, self.pilot_in, gone))
            return True
        self.last_frame_t = self.clock()

        if sh.paused:
            # Vision is paused; the operator is not. The deadman (or the
            # pilot, whose deadman it carries) is read on every frame, so a
            # release while paused clears ARM at once instead of leaving the
            # last held state latched until un-pause.
            out = None
            if arbiter is not None:
                out = self.arbitrate(None)
                if pump is not None:
                    pump.submit(out)
            else:
                sh.armed = self.poll_deadman()
            self.push_arm()
            if self.result is not None:
                sh.publish((self.result, out, self.pilot_in, 0.0))
            return True

        if arbiter is None:
            sh.armed = self.poll_deadman()

        link = self.link
        attitude = None
        if link.enabled and link.link_up and link.telemetry is not None:
            attitude = (link.telemetry.roll, link.telemetry.pitch)
            if link.stats.rtt_ms > 0.0 and hasattr(
                    self.pipe.controller, "set_measured_latency"):
                self.pipe.controller.set_measured_latency(link.stats.rtt_ms)

        try:
            result = self.pipe.process(fr.image, armed=sh.armed,
                                       attitude=attitude, t_frame=fr.t_frame)
        except Exception as exc:
            return self._frame_failed(exc)
        self.fail_run = 0
        self.result = result
        if result.fresh:
            self.last_vision = (result.command, fr.t_frame)

        # A rejected frame counts as missing: its repeated command is not
        # submitted. The arbiter still runs (the pilot must keep control)
        # and gets the last fresh proposal while it is young enough.
        outgoing = result.command if result.fresh else None
        if arbiter is not None:
            proposal = result.command if result.fresh else \
                self.recent_vision(fr.t_frame)
            outgoing = self.arbitrate(proposal)
        if pump is not None and outgoing is not None:
            pump.submit(outgoing)
        self.push_arm()

        if self.recorder is not None:
            self.recorder.put(fr, result.video.reason)
        sh.publish((result, outgoing, self.pilot_in, 0.0))
        self._count(result)
        return not (self.max_frames and stats["frames"] >= self.max_frames)

    # Review item 41 (GS-05): a fault in one frame costs that frame, not the
    # flight. The arbiter gets no vision (in FOLLOW that is an armed HOLD);
    # after FAIL_LIMIT failures in a row the session ends, sending unarmed
    # commands for 0.5 s first so the companion starts its descent at once.
    FAIL_LIMIT = 15

    def _frame_failed(self, exc: Exception) -> bool:
        import traceback
        self.fail_run = getattr(self, "fail_run", 0) + 1
        seen = self.__dict__.setdefault("fail_seen", set())
        kind = type(exc).__name__
        if kind not in seen:
            seen.add(kind)
            traceback.print_exception(exc)
        self.stats["frame_errors"] = self.stats.get("frame_errors", 0) + 1
        out = self.arbitrate(None) if self.arbiter is not None else None
        if self.pump is not None and out is not None:
            self.pump.submit(out)
        self.push_arm()
        if self.fail_run < self.FAIL_LIMIT:
            return True
        print(f"vision failed {self.fail_run} frames in a row: ending the "
              f"session, sending unarmed commands for 0.5 s")
        self.sh.armed = False
        if self.pump is not None:
            self.pump.set_armed(False)
            t_end = self.clock() + 0.5
            while self.clock() < t_end:
                time.sleep(0.02)
        return False

    def _count(self, result) -> None:
        stats = self.stats
        stats["frames"] += 1
        stats["n"] += 1
        stats["total"] += result.timings.total
        if not result.video.ok:
            k = result.video.reason
            stats["video"][k] = stats["video"].get(k, 0) + 1
        if result.timings.face_ran:
            stats["face_ms"] += result.timings.face
            stats["face_n"] += 1
        else:
            stats["noface_ms"] += result.timings.total
        st = result.lock.state.value
        stats["states"][st] = stats["states"].get(st, 0) + 1

        if self.headless and stats["frames"] % 17 == 0:
            c, lk, t = result.command, result.lock, result.timings
            vid = f"  [{result.video.text}]" if not result.video.ok else ""
            print(f"  {lk.state.value:9} {lk.source:9} "
                  f"conf {lk.confidence:4.2f}  "
                  f"yaw {c.yaw_rate:+6.1f}  pitch {c.pitch:+5.1f}  "
                  f"alt {c.alt_sp:4.2f}  |  "
                  f"this frame {t.total:5.1f}ms   "
                  f"mean {stats['total']/max(stats['n'],1):5.1f}ms  "
                  f"{t.fps:4.1f}fps{vid}")

    def run(self) -> None:
        try:
            while self.sh.running and self.step():
                pass
        finally:
            self.sh.running = False
            with self.sh.cond:
                self.sh.cond.notify_all()


def shutdown(sh: Shared, worker, src, recorder=None, hud_writer=None,
             show: bool = False, pump=None, link=None) -> None:
    """Stop everything in dependency order.

    1. the vision thread, so nothing new is computed or submitted;
    2. the frame source: its capture thread is stopped and joined BEFORE the
       device is released, and if a read() is still blocked the release is
       left to that thread (LatestFrameCapture.close), never done under it;
    3. the recorder, the HUD writer and the window;
    4. the pump, then the link."""
    sh.running = False
    with sh.cond:
        sh.cond.notify_all()
    if worker is not None:
        worker.join(timeout=2.0)
    src.close()
    if recorder is not None:
        recorder.close()
    if hud_writer is not None:
        hud_writer.release()
    if show:
        cv2.destroyAllWindows()
    if pump is not None:
        pump.stop()
    if link is not None:
        link.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="PURSUIT-1 follow-me vision")
    ap.add_argument("--target", help="enrolled identity to follow")
    ap.add_argument("--source", help="camera index (webcam, mirrored), fpv:N "
                    "(5.8 GHz USB receiver, never mirrored), video file, or "
                    "stream URL")
    ap.add_argument("--camera", metavar="PATH",
                    help="camera profile YAML (lens model). REQUIRED with "
                         "--link when --source is fpv:N")
    ap.add_argument("--config", help="YAML config override")
    ap.add_argument("--link", action="store_true",
                    help="actually transmit to the drone")
    ap.add_argument("--bench-source", action="store_true",
                    help="stage-1 bench gates: transmit pilot commands only "
                         "(MANUAL/ASSIST); vision never commands and FOLLOW "
                         "is refused, so any picture source is allowed")
    ap.add_argument("--host", help="drone IP (default %(default)s)",
                    default=None)
    ap.add_argument("--port", type=int, default=None)
    ap.add_argument("--headless", action="store_true", help="no preview window")
    ap.add_argument("--res", metavar="WxH",
                    help="webcam capture resolution, e.g. 1920x1080 (default "
                         "1280x720). The detector letterboxes to 480x640 "
                         "either way, so this buys a sharper PICTURE, not "
                         "better detection")
    ap.add_argument("--latency", type=float, default=None, metavar="S",
                    help="video latency in seconds (measured photon to grab), "
                         "subtracted once by the controller from the grab "
                         "time (default %.3f)" % Config().control.video_latency_s)
    ap.add_argument("--deinterlace", action="store_true",
                    help="detector input: keep one field, line-double it")
    ap.add_argument("--clahe", action="store_true",
                    help="detector input: CLAHE on L (never on face crops)")
    ap.add_argument("--no-health", action="store_true",
                    help="disable the frozen/blue/black/snow gate (bench only)")
    ap.add_argument("--fullscreen", action="store_true",
                    help="open the preview full screen ([f] toggles)")
    ap.add_argument("--aspect", metavar="W:H",
                    help="force the full-screen canvas aspect, e.g. 16:10. "
                         "Only needed when the screen is auto-detected wrong "
                         "(a second monitor, or a scaled resolution)")
    ap.add_argument("--record", metavar="PATH",
                    help="write the RAW frames (what the pipeline saw) plus "
                         "PATH.csv with capture timestamps, for offline "
                         "replay: --source PATH replays them. .avi = MJPG, "
                         ".mkv = FFV1 lossless, else mp4v")
    ap.add_argument("--record-hud", metavar="PATH",
                    help="also write the annotated HUD video")
    ap.add_argument("--max-frames", type=int, default=0,
                    help="stop after N frames (for scripted checks)")
    ap.add_argument("--no-pilot", action="store_true",
                    help="autonomous only, no manual control layer")
    ap.add_argument("--keyboard", action="store_true",
                    help="force the keyboard pilot even if a pad is present")
    args = ap.parse_args()

    check_camera_args(args)

    cfg = Config.load(args.config)
    camera_note = load_camera(cfg, args.camera)
    if args.host:
        cfg.link.host = args.host
    if args.port:
        cfg.link.port = args.port
    check_link_args(args, cfg.link.host, cfg.bench_only)
    cfg.link.enabled = args.link
    for line in cfg.non_defaults():
        print(f"config: {line}")
    if args.res:
        try:
            w_s, h_s = args.res.lower().split("x")
            cfg.source.width, cfg.source.height = int(w_s), int(h_s)
        except ValueError:
            raise SystemExit(f"--res wants WxH, e.g. 1920x1080 (got {args.res})")

    fe = FrontEndConfig()
    fe.frozen_check = is_analog(args.source)
    fe.health_gate = not args.no_health
    fe.deinterlace = bool(args.deinterlace)
    fe.clahe = bool(args.clahe)
    if args.latency is not None:
        cfg.control.video_latency_s = float(args.latency)

    cap, label, live, mirror = open_source(cfg, args.source, fe)
    pipe = Pipeline(cfg, target_name=args.target, frontend=fe)
    if live:
        src = LatestFrameCapture(cap, mirror).start()
    else:
        src = FileFrameSource(cap, path=args.source, mirror=mirror)

    link = DroneLink(cfg.link)
    # The pump sends each submitted command at once and keeps a 30 Hz
    # keepalive between (link.CommandPump, control side).
    pump = CommandPump(link, cfg.link.send_hz).start() if link.enabled \
        else None

    # Manual control sits BETWEEN vision and the link: the arbiter is the only
    # thing that authors what goes on the wire, so no code path can arm the
    # aircraft without going past the deadman check.
    pilot = None if args.no_pilot else make_pilot(
        prefer_gamepad=not args.keyboard)
    arbiter = Arbiter(cfg.control, allow_follow=not args.bench_source,
                      follow_needs_flying=bool(args.link)) \
        if pilot is not None else None
    if args.bench_source and pilot is None:
        raise SystemExit("--bench-source needs the pilot layer (drop "
                         "--no-pilot): vision may not command")
    show = not args.headless
    # --no-pilot still needs a deadman, and it must be HELD, never latched
    # (arbiter rule 1). SPACE feeds a KeyboardPilot used only for its deadman
    # logic, which handles the macOS key-repeat delay. Headless has no keys,
    # so a headless --no-pilot run is never armed.
    deadman = KeyboardPilot() if (pilot is None and show) else None
    if link.enabled and hasattr(pipe.controller, "attach_link"):
        # Telemetry history and one-way latency for the controller.
        pipe.controller.attach_link(link)
    hud = Hud(aim_bias=cfg.control.aim_y_bias) \
        if (show or args.record_hud) else None

    recorder = None
    if args.record:
        rec_fps = cap.get(cv2.CAP_PROP_FPS) or cfg.source.fps
        recorder = RawRecorder(args.record, fps=rec_fps)

    WINDOW = "PURSUIT-1"
    if show:
        # WINDOW_NORMAL so it can be resized and made full screen; no
        # KEEPRATIO, the HUD pads its own canvas to the screen aspect.
        cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
        if args.fullscreen:
            cv2.setWindowProperty(WINDOW, cv2.WND_PROP_FULLSCREEN,
                                  cv2.WINDOW_FULLSCREEN)

    fullscreen = bool(args.fullscreen)
    forced = None
    if args.aspect:
        try:
            a_w, a_h = args.aspect.replace("/", ":").split(":")
            forced = float(a_w) / float(a_h)
        except (ValueError, ZeroDivisionError):
            raise SystemExit(f"--aspect wants W:H, e.g. 16:10 (got {args.aspect})")
    fill = FillAspect(forced)

    def report_fill(value: float | None) -> None:
        print(f"screen:  {'%.4f' % value if value else 'unknown'} aspect"
              f"{'' if value else ' (pass --aspect W:H if a band shows)'}")
    if hud is not None and fullscreen:
        hud.fill_aspect = fill.get()
        report_fill(hud.fill_aspect)

    link_on = link.enabled          # link.close() clears it before the summary
    sh = Shared()
    stats = {"frames": 0, "n": 0, "total": 0.0, "face_ms": 0.0, "face_n": 0,
             "noface_ms": 0.0, "video": {}, "states": {}, "no_video_ticks": 0}
    t_start = time.monotonic()

    def stop(*_):
        sh.running = False
    signal.signal(signal.SIGINT, stop)

    print(f"source: {label}{'  [mirrored]' if mirror else ''}")
    print(f"camera: {camera_note or 'default pinhole (no --camera)'}")
    print(front_summary(fe, cfg))
    print(f"target: {args.target or 'none (vision never commands)'}")
    print(f"link:   {'ON -> %s:%d' % (cfg.link.host, cfg.link.port) if link.enabled else 'OFF (test mode, nothing transmitted)'}")
    if recorder is not None:
        print(f"record: raw -> {args.record} (+ .csv)")
    print(f"{'headless' if args.headless else 'press x or Esc to quit'}\n")

    # ------------------------------------------------------------ vision --
    loop = VisionLoop(cfg, fe, src, pipe, link, pump, sh, stats,
                      pilot=pilot, arbiter=arbiter, deadman=deadman,
                      recorder=recorder, headless=args.headless,
                      max_frames=args.max_frames)

    worker = threading.Thread(target=loop.run, name="vision", daemon=True)
    worker.start()

    # ------------------------------------------------- main thread: GUI --
    hud_writer = None
    seen = 0
    try:
        while sh.running and worker.is_alive():
            with sh.cond:
                if sh.version == seen:
                    sh.cond.wait(0.03)
                snap, ver = sh.snapshot, sh.version
            fresh_snap = snap is not None and ver != seen
            seen = ver
            if hud is None:
                continue
            if fresh_snap:
                result, outgoing, pilot_in, no_video = snap
                if no_video >= fe.video_fail_s and result.video.ok:
                    # Nothing is arriving at all: show it, without touching
                    # the result object the vision thread produced (a copy of
                    # every field, the controller diagnostics included).
                    result = result.with_video(
                        VideoStatus(False, "none", no_video, True),
                        fresh=False)
                view = hud.draw(result, link=link if link.enabled else None,
                                armed=sh.armed, paused=sh.paused,
                                arbiter=arbiter, pilot=pilot_in,
                                outgoing=outgoing)
                if args.record_hud:
                    if hud_writer is None:
                        h, w = view.shape[:2]
                        hud_writer = cv2.VideoWriter(
                            args.record_hud, cv2.VideoWriter_fourcc(*"mp4v"),
                            25.0, (w, h))
                    hud_writer.write(view)
                if show:
                    cv2.imshow(WINDOW, view)
            if not show:
                continue

            key = cv2.waitKey(1) & 0xFF
            if key == 0xFF:
                continue
            keyboard_pilot = isinstance(pilot, KeyboardPilot)
            # The keyboard pilot needs every key press, including SPACE (its
            # deadman) and 1/2/3 (mode), so feed it first.
            if keyboard_pilot:
                pilot.key(key)
            action = key_action(key, keyboard_pilot)
            if action == "quit":
                break
            if action == "deadman" and deadman is not None:
                # Held deadman, not a toggle: armed only while SPACE keeps
                # arriving (autorepeat), polled by the vision thread.
                deadman.key(key)
            elif action == "reset":
                sh.actions.append("reset")
            elif action == "tracks":
                hud.show_all_tracks = not hud.show_all_tracks
            elif action == "fullscreen":
                fullscreen = not fullscreen
                cv2.setWindowProperty(
                    WINDOW, cv2.WND_PROP_FULLSCREEN,
                    cv2.WINDOW_FULLSCREEN if fullscreen
                    else cv2.WINDOW_NORMAL)
                first = not fill.probed
                hud.fill_aspect = fill.get() if fullscreen else None
                if fullscreen and first:
                    report_fill(hud.fill_aspect)
            elif action == "spotlight":
                hud.spotlight = not hud.spotlight
            elif action == "pause":
                sh.paused = not sh.paused
    finally:
        shutdown(sh, worker, src, recorder=recorder, hud_writer=hud_writer,
                 show=show, pump=pump, link=link)

    elapsed = time.monotonic() - t_start
    frames = stats["frames"]
    print(f"\n{frames} frames in {elapsed:.1f}s "
          f"({frames/max(elapsed,1e-6):.1f} fps)")
    if live:
        print(f"capture: grabbed {src.grabbed}  dropped {src.dropped} "
              f"(newer frame arrived first)  read failures {src.failures}  "
              f"measured {src.measured_fps:.2f} fps")
    if stats["video"] or stats["no_video_ticks"]:
        bad = "  ".join(f"{k} {v}" for k, v in stats["video"].items())
        print(f"video:  rejected frames: {bad or 'none'}  "
              f"no-video ticks {stats['no_video_ticks']}")
    if stats["n"]:
        n = stats["n"]
        n_face, n_plain = stats["face_n"], n - stats["face_n"]
        print(f"mean {stats['total']/n:.1f}ms/frame")
        print(f"  with face stage    {n_face:4d} frames  "
              f"({100.0*n_face/n:.0f}%)  "
              f"face itself {stats['face_ms']/max(n_face,1):.1f}ms")
        if n_plain:
            print(f"  without            {n_plain:4d} frames  "
                  f"({100.0*n_plain/n:.0f}%)  "
                  f"{stats['noface_ms']/n_plain:.1f}ms total")
        states = stats["states"]
        total = sum(states.values()) or 1
        print("lock: " + "  ".join(f"{k} {v} ({100*v/total:.0f}%)"
                                   for k, v in sorted(states.items(),
                                                      key=lambda kv: -kv[1])))
    if link_on:
        s = link.stats
        print(f"link: tx {s.sent}  rx {s.received}  rejected {s.rejected}  "
              f"send errors {s.send_errors}")
        if pump is not None:
            print(f"      {getattr(pump, 'immediate', 0)} sent on submit, "
                  f"{pump.substituted} failsafe packets substituted for "
                  f"stale commands")
    if recorder is not None:
        print(f"recorded {recorder.written} raw frames -> {args.record} "
              f"(+ .csv), {recorder.dropped} dropped (disk too slow)")
        if recorder.error:
            print(f"RECORDING FAILED: {recorder.error}")
    if args.record_hud:
        print(f"recorded HUD -> {args.record_hud}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
