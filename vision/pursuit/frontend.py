"""Video front end: everything between the receiver and the detector.

The aircraft's camera is an analog 5.8 GHz camera (BetaFPV C04, wide lens)
arriving through a USB UVC receiver. That link fails in ways a webcam never
does, and the failures look like valid frames:

  frozen   many receivers repeat the last good frame when the signal drops
  blue     others switch to a flat blue (or black) "no signal" screen
  snow     a weak or absent carrier digitises as full-frame white noise

A detector run on a frozen frame returns the same box forever, so the control
loop keeps steering on a picture that stopped updating. `FrameHealth` catches
all three on a 64x48 grey thumbnail (well under a millisecond) and
`VideoWatchdog` turns "bad for 150 ms" into a FAILSAFE hold.

The other pieces exist so the 30 Hz command stream never waits on the camera,
the window or the disk:

  LatestFrameCapture  grab thread, keeps only the newest frame, stamps it with
                      time.monotonic() right after grab (minus a configured
                      video latency)
  RawRecorder         writes the RAW frames plus a timestamp CSV on its own
                      thread, so a disk stall drops recorded frames, not
                      commands

Tunables live in `FrontEndConfig` (config.py belongs to the control side).
Every threshold below was set from measurement; see the comments.
"""
from __future__ import annotations

import csv
import os
import queue
import sys
import threading
import time
from dataclasses import dataclass
from typing import NamedTuple

import cv2
import numpy as np


# ------------------------------------------------------------------ config --

@dataclass
class FrontEndConfig:
    # --- capture ---------------------------------------------------------
    # The video latency (photons to grab) is NOT here: frames are stamped
    # with the grab time and the controller subtracts
    # ControlConfig.video_latency_s exactly once (run.py --latency).
    # What to ask an fpv:N receiver for. The C04 is NTSC/PAL 4:3; receivers
    # digitise to 640x480 (some 720x480). YUYV is uncompressed, so it avoids
    # the receiver's MJPEG encoder (its blocking and its latency); MJPG is the
    # fallback many cheap receivers only offer at full frame rate.
    fpv_width: int = 640
    fpv_height: int = 480
    fpv_fps: int = 30
    fpv_fourcc: tuple[str, ...] = ("YUYV", "MJPG")

    # --- detector --------------------------------------------------------
    # Fixed (H, W) input for the detector graph. 480x640 is the analog
    # camera's native 4:3, so its frames letterbox with no padding. A 16:9
    # webcam frame gets the same 640x360 content as a square 640 input did.
    # None keeps the configured (dynamic, CPU-only) graph.
    detector_hw: tuple[int, int] | None = (480, 640)

    # --- frame health gate ------------------------------------------
    health_gate: bool = True
    # Frozen check only makes sense on an analog source, where sensor plus
    # link noise means two real frames are never identical. A webcam looking
    # at a still room can legitimately deliver near-identical frames.
    frozen_check: bool = False
    # Mean |diff| of two nearest-sampled 64x48 grey thumbnails. Measured
    # (zidane/camera_test at 640x480): real frames with only sigma 0.5 noise
    # give 0.40 to 0.44; the same frame JPEG-recompressed gives 0.05.
    frozen_diff: float = 0.15
    # "Flat" means no picture: std of the area-averaged thumbnail. A real
    # very dark webcam frame that still detected a person measured 4.3.
    flat_std: float = 1.5
    black_mean: float = 16.0
    # Blue "no signal" screen: blue channel well above red and green.
    blue_margin: float = 60.0
    blue_flat_std: float = 6.0
    # Snow: adjacent-pixel difference relative to the overall spread
    # (white noise ~1.15, real scenes 0.16 to 0.69 even with sigma 50 noise
    # added), with almost no large-scale structure left after averaging.
    snow_hf_ratio: float = 0.9
    snow_structure: float = 0.25
    snow_min_std: float = 12.0
    # Bad frames count as missing; after this long the pipeline sends a
    # FAILSAFE hold. Matches the pump's stale-command limit.
    video_fail_s: float = 0.150

    # --- tracks handed to the lock ------------------------------------
    # Lost tracks younger than this (seconds) go to the lock marked
    # predicted=True. None means "the lock's own coast window"
    # (lock.coast_frames at the nominal 30 fps).
    predict_max_s: float | None = None

    # --- analog preprocessing, detector input ONLY ------------------------
    # Never applied to the frame used for face detection or embedding crops:
    # the ArcFace thresholds were measured on unprocessed faces.
    deinterlace: bool = False
    deinterlace_field: int = 0       # 0 = keep even lines, 1 = odd
    clahe: bool = False
    clahe_clip: float = 2.0
    clahe_tile: int = 8


# ------------------------------------------------------------- frame health --

class Health(NamedTuple):
    ok: bool
    reason: str          # "" | "frozen" | "black" | "blue" | "flat" | "snow"


class FrameHealth:
    """Per-frame "is this a real picture" check. ~0.3 ms at 640x480."""

    W, H = 64, 48

    def __init__(self, cfg: FrontEndConfig):
        self.cfg = cfg
        self._prev: np.ndarray | None = None
        self.last_stats: dict = {}

    def reset(self) -> None:
        self._prev = None

    def check(self, frame: np.ndarray) -> Health:
        cfg = self.cfg
        if frame is None or frame.size == 0:
            return Health(False, "empty")
        grey = (cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                if frame.ndim == 3 else frame)
        near = cv2.resize(grey, (self.W, self.H),
                          interpolation=cv2.INTER_NEAREST).astype(np.float32)
        area = cv2.resize(grey, (self.W, self.H),
                          interpolation=cv2.INTER_AREA).astype(np.float32)

        diff = None
        if self._prev is not None and self._prev.shape == near.shape:
            diff = float(np.mean(np.abs(near - self._prev)))
        self._prev = near

        mean = float(area.mean())
        structure = float(area.std())
        sample = cv2.resize(grey, (160, 120),
                            interpolation=cv2.INTER_NEAREST).astype(np.float32)
        spread = float(sample.std())
        hf = float(np.mean(np.abs(np.diff(sample, axis=1))))
        self.last_stats = dict(mean=mean, structure=structure, spread=spread,
                               hf_ratio=hf / max(spread, 1e-6), diff=diff)

        if frame.ndim == 3:
            b, g, r = (float(v) for v in cv2.mean(
                cv2.resize(frame, (self.W, self.H),
                           interpolation=cv2.INTER_AREA))[:3])
            if (b - max(g, r) > cfg.blue_margin
                    and structure < cfg.blue_flat_std):
                return Health(False, "blue")
        if structure < cfg.flat_std:
            return Health(False, "black" if mean < cfg.black_mean else "flat")
        if (spread > cfg.snow_min_std
                and hf / max(spread, 1e-6) > cfg.snow_hf_ratio
                and structure / max(spread, 1e-6) < cfg.snow_structure):
            return Health(False, "snow")
        if cfg.frozen_check and diff is not None and diff < cfg.frozen_diff:
            return Health(False, "frozen")
        return Health(True, "")


class VideoStatus(NamedTuple):
    ok: bool
    reason: str
    bad_for_s: float
    failsafe: bool

    @property
    def text(self) -> str:
        if self.ok:
            return ""
        tail = "  FAILSAFE HOLD" if self.failsafe else ""
        return f"VIDEO {self.reason.upper()} {self.bad_for_s * 1e3:.0f}ms{tail}"


class VideoWatchdog:
    """Turns per-frame health into "keep going / skip / failsafe".

    Bad duration is measured on the frame clock from the last good frame, so
    a pipeline running slower than the camera does not stretch the window.
    """

    def __init__(self, fail_s: float = 0.150):
        self.fail_s = fail_s
        self._last_good: float | None = None
        self._first_bad: float | None = None

    def reset(self) -> None:
        self._last_good = self._first_bad = None

    def update(self, health: Health, t: float) -> VideoStatus:
        if health.ok:
            self._last_good, self._first_bad = t, None
            return VideoStatus(True, "", 0.0, False)
        if self._first_bad is None:
            self._first_bad = t
        since = self._last_good if self._last_good is not None \
            else self._first_bad
        bad_for = max(0.0, t - since)
        return VideoStatus(False, health.reason, bad_for,
                           bad_for >= self.fail_s)


# ----------------------------------------------------------- preprocessing --

class DetectorPreproc:
    """Optional analog clean-up applied to the DETECTOR input only."""

    def __init__(self, cfg: FrontEndConfig):
        self.cfg = cfg
        self._clahe = (cv2.createCLAHE(clipLimit=cfg.clahe_clip,
                                       tileGridSize=(cfg.clahe_tile,
                                                     cfg.clahe_tile))
                       if cfg.clahe else None)

    @property
    def active(self) -> bool:
        return bool(self.cfg.deinterlace or self.cfg.clahe)

    def __call__(self, frame: np.ndarray) -> np.ndarray:
        out = frame
        if self.cfg.deinterlace:
            out = deinterlace_field(out, self.cfg.deinterlace_field)
        if self._clahe is not None:
            lab = cv2.cvtColor(out, cv2.COLOR_BGR2LAB)
            lab[:, :, 0] = self._clahe.apply(lab[:, :, 0])
            out = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        return out


def deinterlace_field(frame: np.ndarray, field: int = 0) -> np.ndarray:
    """Keep one field and line-double it. Same size out, so boxes map 1:1.

    An analog frame is two fields 1/60 s apart; anything moving shows comb
    teeth. One field has no comb, at half the vertical resolution.
    """
    h = frame.shape[0]
    return np.repeat(frame[field & 1::2], 2, axis=0)[:h]


# ----------------------------------------------------------------- capture --

class Frame(NamedTuple):
    image: np.ndarray
    # Monotonic capture time: the grab, on this process's clock (a replayed
    # recording is shifted onto it, see FileFrameSource). The controller
    # subtracts ControlConfig.video_latency_s from it to get the exposure.
    t_frame: float
    t_grab: float        # monotonic, right after grab
    index: int


class LatestFrameCapture:
    """Grab on a thread, keep only the newest frame.

    The main loop asks for "the newest frame I have not seen yet". Anything it
    was too slow to take is dropped (counted in `dropped`) rather than queued,
    because steering on a backlog is steering on the past.
    """

    def __init__(self, cap, mirror: bool = False, name: str = "capture"):
        self.cap = cap
        self.mirror = mirror
        self.grabbed = 0
        self.dropped = 0
        self.failures = 0
        self.eof = False
        self._cond = threading.Condition()
        self._latest: Frame | None = None
        self._taken = -1
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, name=name,
                                        daemon=True)
        self._t_first: float | None = None
        self._t_last: float | None = None
        self._release_lock = threading.Lock()
        self._release_pending = False
        self.released = False

    def start(self) -> "LatestFrameCapture":
        self._thread.start()
        return self

    def _loop(self) -> None:
        try:
            self._grab_loop()
        finally:
            # If close() gave up waiting while read() was blocked, the device
            # is released here, by the only thread that was using it.
            with self._release_lock:
                if self._release_pending:
                    self._release()

    def _grab_loop(self) -> None:
        while not self._stop.is_set():
            ok, img = self.cap.read()
            t_grab = time.monotonic()
            if not ok or img is None:
                self.failures += 1
                # A live device that hiccups: back off briefly, keep trying.
                self._stop.wait(0.005)
                continue
            if self.mirror:
                img = cv2.flip(img, 1)
            with self._cond:
                if self._latest is not None and self._latest.index != self._taken:
                    self.dropped += 1
                self._latest = Frame(img, t_grab, t_grab, self.grabbed)
                self.grabbed += 1
                if self._t_first is None:
                    self._t_first = t_grab
                self._t_last = t_grab
                self._cond.notify_all()

    def get(self, timeout: float | None = None) -> Frame | None:
        """Newest unseen frame, or None if none arrived within `timeout`."""
        deadline = None if timeout is None else time.monotonic() + timeout
        with self._cond:
            while self._latest is None or self._latest.index == self._taken:
                remaining = None if deadline is None else \
                    deadline - time.monotonic()
                if remaining is not None and remaining <= 0:
                    return None
                self._cond.wait(remaining)
            self._taken = self._latest.index
            return self._latest

    @property
    def measured_fps(self) -> float:
        if self._t_first is None or self._t_last is None or self.grabbed < 2:
            return 0.0
        span = self._t_last - self._t_first
        return (self.grabbed - 1) / span if span > 0 else 0.0

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=1.0)

    def _release(self) -> None:
        if not self.released:
            self.released = True
            try:
                self.cap.release()
            except Exception:                             # pragma: no cover
                pass

    def close(self, timeout: float = 1.0) -> bool:
        """Stop grabbing and release the device, in that order.

        `cap.release()` must not run while the capture thread is still inside
        `cap.read()`: a receiver that has stopped delivering can block read()
        for seconds, and releasing underneath it crashes some backends. If
        the thread has not finished within `timeout`, the release is left to
        the thread itself, which does it as it exits. True if released now."""
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=timeout)
        with self._release_lock:
            if self._thread.is_alive():
                self._release_pending = True
                return False
            self._release()
            return True


class FileFrameSource:
    """Sequential reader for a recorded file: no frame is ever dropped.

    If the file has a sidecar `<path>.csv` written by RawRecorder, the
    recorded capture times are replayed, SHIFTED onto this process's
    monotonic clock and PACED at the recorded rate. The controller measures
    frame age as time.monotonic() minus t_frame, so a timestamp from the
    recording's own epoch (another boot, hours ago) would read as a frame
    hours old and wreck the lead and the horizon. Shifted and paced, a
    replay sees the same dt and the same frame age as the live run did. When
    processing falls behind the recording the shift is moved forward rather
    than letting the frames age without limit, as a live capture would drop
    frames. `realtime=False` replays as fast as possible, still shifted.
    """

    def __init__(self, cap, path: str | None = None, mirror: bool = False,
                 realtime: bool = True, max_lag_s: float = 0.1):
        self.cap = cap
        self.mirror = mirror
        self.realtime = realtime
        self.max_lag_s = max_lag_s
        self.grabbed = self.dropped = self.failures = 0
        self.eof = False
        self.times: list[tuple[float, float]] | None = None
        self._offset: float | None = None
        if path:
            self.times = read_sidecar(path)

    def start(self) -> "FileFrameSource":
        return self

    def get(self, timeout: float | None = None) -> Frame | None:
        ok, img = self.cap.read()
        if not ok or img is None:
            self.eof = True
            return None
        if self.mirror:
            img = cv2.flip(img, 1)
        i = self.grabbed
        self.grabbed += 1
        if self.times is None or i >= len(self.times):
            t = time.monotonic()
            return Frame(img, t, t, i)
        t_frame, t_grab = self.times[i]
        now = time.monotonic()
        if self._offset is None:
            self._offset = now - t_grab
        due = t_grab + self._offset
        if self.realtime:
            if due > now:
                time.sleep(due - now)
            elif now - due > self.max_lag_s:
                self._offset += now - due      # fell behind: re-anchor
        return Frame(img, t_frame + self._offset, t_grab + self._offset, i)

    @property
    def measured_fps(self) -> float:
        return 0.0

    def stop(self) -> None:
        pass

    def close(self, timeout: float = 1.0) -> bool:
        try:
            self.cap.release()
        except Exception:                                 # pragma: no cover
            pass
        return True


def sidecar_path(video_path: str) -> str:
    return video_path + ".csv"


def read_sidecar(video_path: str) -> list[tuple[float, float]] | None:
    """[(t_frame, t_grab)] per frame from RawRecorder's CSV, or None."""
    path = sidecar_path(video_path)
    if not os.path.exists(path):
        return None
    out = []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            try:
                t_frame = float(row["t_frame_s"])
                t_grab = float(row.get("t_grab_s") or t_frame)
            except (KeyError, ValueError):
                return None
            out.append((t_frame, t_grab))
    return out


def read_sidecar_times(video_path: str) -> list[float] | None:
    rows = read_sidecar(video_path)
    return None if rows is None else [t for t, _ in rows]


# --------------------------------------------------------------- recording --

def _fourcc_for(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    return {".avi": "MJPG", ".mkv": "FFV1"}.get(ext, "mp4v")


class RawRecorder:
    """RAW frames to a video file plus `<path>.csv` with per-frame times.

    Runs on its own thread with a bounded queue. If the disk stalls the queue
    fills and further frames are dropped and counted (`dropped`), never
    blocking the caller. CSV columns:

        frame, t_frame_s, t_grab_s, video

    A writer that cannot be opened (no codec for the extension, a directory
    that does not exist) is reported at once on stderr and kept in `error`;
    OpenCV would otherwise accept every write() and leave an empty file.
    Recording is not allowed to stop the flight loop, so put() keeps
    returning; run.py prints `error` again in its summary.
    """

    def __init__(self, path: str, fps: float = 30.0, queue_len: int = 90):
        self.path = path
        self.fps = float(fps) if fps and fps > 0 else 30.0
        self.written = 0
        self.dropped = 0
        self.error: str | None = None
        self._q: queue.Queue = queue.Queue(maxsize=queue_len)
        self._abort = threading.Event()
        self._writer = None
        self._csv_fh = open(sidecar_path(path), "w", newline="")
        self._csv = csv.writer(self._csv_fh)
        self._csv.writerow(["frame", "t_frame_s", "t_grab_s", "video"])
        self._thread = threading.Thread(target=self._loop, name="recorder",
                                        daemon=True)
        self._thread.start()

    @property
    def ok(self) -> bool:
        return self.error is None

    def put(self, frame: Frame, video_reason: str = "") -> None:
        if self.error is not None:
            self.dropped += 1
            return
        try:
            self._q.put_nowait((frame, video_reason))
        except queue.Full:
            self.dropped += 1

    def _fail(self, message: str) -> None:
        self.error = message
        print(f"RECORDING FAILED: {message}", file=sys.stderr, flush=True)

    def _loop(self) -> None:
        try:
            while not self._abort.is_set():
                item = self._q.get()
                if item is None or self._abort.is_set():
                    break
                if self.error is not None:
                    continue
                frame, reason = item
                img = frame.image
                if self._writer is None:
                    h, w = img.shape[:2]
                    self._writer = cv2.VideoWriter(
                        self.path,
                        cv2.VideoWriter_fourcc(*_fourcc_for(self.path)),
                        self.fps, (w, h))
                    if not self._writer.isOpened():
                        self._fail(f"could not open a {_fourcc_for(self.path)} "
                                   f"writer for {self.path} ({w}x{h})")
                        continue
                self._writer.write(img)
                self._csv.writerow([self.written, f"{frame.t_frame:.6f}",
                                    f"{frame.t_grab:.6f}", reason or "ok"])
                self.written += 1
        finally:
            # Released here, by the thread that writes, never underneath a
            # write() still in progress on a stalled disk.
            if self._writer is not None:
                self._writer.release()
            self._csv_fh.close()

    def close(self, timeout: float = 5.0) -> bool:
        """Flush what is queued and close the files, waiting at most about
        `timeout` seconds. True if everything was written and closed; False
        if the disk was too slow, in which case the rest of the queue is
        abandoned and the thread closes the files when its current write
        returns."""
        deadline = time.monotonic() + timeout
        try:
            self._q.put(None, timeout=timeout)
        except queue.Full:
            self._abort.set()
        self._thread.join(max(0.0, deadline - time.monotonic()))
        if self._thread.is_alive():
            self._abort.set()
            return False
        return True
