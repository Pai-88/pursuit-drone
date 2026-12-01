"""The GC4653 in portrait: a 30 fps detection stream and full-resolution
face crops of the target only.

The sensor is 2560 x 1440 at up to 30 fps (spec, MaixPy camera docs) behind a
3.05 mm F2.5 lens of about 81 x 51 deg (spec). It is mounted on its side, so
the aircraft sees 51 deg across and 81 deg up and down, which keeps a standing
person and raised arms in frame through the 12 deg follow pitch (FRONTIER
section 2.2). Two pictures are taken from each sensor frame:

  detection  a 320 x 180 channel (sensor orientation), turned upright to
             180 x 320 and given to YOLO11n at 224 x 320 (portrait input)
             every frame;
  face crop  the target's head region cut from the full 2560 x 1440 frame at
             5 Hz, turned upright, for the face detector and embedder. A
             0.15 m face is about 75 px wide at 3 m there (calc, f about
             1499 px) against about 9 px in the detection channel.

Coordinates. "Portrait" is the upright picture; "sensor" is the raw channel.
`rotate_deg` is the anticlockwise turn (MaixPy's Image.rotate convention)
that makes the sensor picture upright: 90 or 270, set by how the camera sits
in its adapter and checked on the bench (README, step 3). PortraitMap does
every conversion, in continuous pixel coordinates (box edges), and is
host-tested against numpy's rot90, which turns the same way.

Exposure stamp. MaixPy returns a frame without a capture time, so the stamp
is the read time minus `capture_latency_ms`: about 30 ms or more (the MaixPy
camera docs give that as the minimum capture latency, spec) until the
light-flash test measures it (FRONTIER step 11).
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass

from . import hal


@dataclass
class CameraSettings:
    sensor_w: int = 2560            # GC4653 full resolution (spec)
    sensor_h: int = 1440
    fps: int = 30
    det_w: int = 320                # detection channel, sensor orientation
    det_h: int = 180
    rotate_deg: int = 90            # anticlockwise to upright; 90 or 270
    # Full-resolution source for face crops: "main" reads the full channel
    # only on a face frame; at 1920 x 1080 if the 2560 x 1440 channel does
    # not fit beside detection and recording (FRONTIER risk 6).
    full_w: int = 2560
    full_h: int = 1440
    face_hz: float = 5.0
    capture_latency_ms: float = 35.0    # est until the light-flash test
    det_format: str = "FMT_RGB888"
    full_format: str = "FMT_RGB888"
    buff_num: int = 2


class PortraitMap:
    """Sensor <-> portrait coordinates for one channel size."""

    def __init__(self, sensor_w: int, sensor_h: int, rotate_deg: int):
        if rotate_deg not in (90, 270):
            raise ValueError("rotate_deg must be 90 or 270 (anticlockwise)")
        self.sw, self.sh = int(sensor_w), int(sensor_h)
        self.rot = int(rotate_deg)

    @property
    def portrait_size(self) -> tuple[int, int]:
        return self.sh, self.sw            # (width, height) upright

    def to_portrait(self, x: float, y: float) -> tuple[float, float]:
        if self.rot == 90:                 # as np.rot90(a, 1)
            return y, self.sw - x
        return self.sh - y, x              # as np.rot90(a, 3)

    def to_sensor(self, u: float, v: float) -> tuple[float, float]:
        if self.rot == 90:
            return self.sw - v, u
        return v, self.sh - u

    def box_to_portrait(self, box) -> tuple[float, float, float, float]:
        x1, y1, x2, y2 = (float(b) for b in box)
        u_a, v_a = self.to_portrait(x1, y1)
        u_b, v_b = self.to_portrait(x2, y2)
        return min(u_a, u_b), min(v_a, v_b), max(u_a, u_b), max(v_a, v_b)

    def box_to_sensor(self, box) -> tuple[float, float, float, float]:
        u1, v1, u2, v2 = (float(b) for b in box)
        x_a, y_a = self.to_sensor(u1, v1)
        x_b, y_b = self.to_sensor(u2, v2)
        return min(x_a, x_b), min(y_a, y_b), max(x_a, x_b), max(y_a, y_b)


def head_roi(box, frame_w: float, frame_h: float, pad: float = 0.35
             ) -> tuple[float, float, float, float]:
    """Upright head region of an upright person box (the same proportions as
    the laptop's FaceAnalyzer.head_roi): the top of the box, widened."""
    x1, y1, x2, y2 = (float(b) for b in box)
    bw, bh = max(x2 - x1, 1.0), max(y2 - y1, 1.0)
    side = max(bw * (1.0 + pad), bh * 0.30)
    cx = (x1 + x2) * 0.5
    top = y1 - bh * 0.05
    rx1, ry1 = max(0.0, cx - side * 0.5), max(0.0, top)
    rx2, ry2 = min(frame_w, cx + side * 0.5), min(frame_h, top + side)
    return rx1, ry1, rx2, ry2


@dataclass
class PortraitFrame:
    """One detection frame, upright."""
    index: int                      # +1 per frame read, wraps at 2^32
    exposure_s: float               # monotonic seconds at mid-exposure (est)
    image: object                   # the maix Image, upright (for the NPU)
    bgr: object                     # the same as a numpy BGR array
    width: int
    height: int


@dataclass
class FaceCrop:
    """The target's head region at full resolution, upright."""
    image: object                   # maix Image, upright
    bgr: object                     # numpy BGR
    det_box: tuple                  # the region in detection-portrait px
    scale: float                    # full-resolution px per detection px


class FaceScheduler:
    """At most `hz` face crops per second, of one person."""

    def __init__(self, hz: float):
        self.period = 1.0 / max(float(hz), 0.1)
        self._last: float | None = None

    def due(self, now: float) -> bool:
        if self._last is None or now - self._last >= self.period - 1e-6:
            return True
        return False

    def took(self, now: float) -> None:
        self._last = now


class PortraitCamera:
    """The two channels of the GC4653 through the HAL."""

    def __init__(self, s: CameraSettings | None = None, clock=time.monotonic):
        self.s = s or CameraSettings()
        s = self.s
        if abs(s.det_w * s.full_h - s.det_h * s.full_w) > s.full_w:
            raise ValueError("detection and full channels must share the "
                             "sensor's aspect ratio")
        self.clock = clock
        self.det_map = PortraitMap(s.det_w, s.det_h, s.rotate_deg)
        self.full_map = PortraitMap(s.full_w, s.full_h, s.rotate_deg)
        self.scale = s.full_w / float(s.det_w)
        self.main = hal.open_camera(s.full_w, s.full_h, s.full_format, s.fps,
                                    s.buff_num)
        self.det = hal.add_channel(self.main, s.det_w, s.det_h, s.det_format,
                                   s.fps, s.buff_num)
        self.faces = FaceScheduler(s.face_hz)
        self.index = 0

    @property
    def portrait_size(self) -> tuple[int, int]:
        return self.det_map.portrait_size

    def read(self) -> PortraitFrame:
        img = self.det.read()
        t_read = self.clock()
        up = hal.rotate(img, self.s.rotate_deg)
        self.index = (self.index + 1) & 0xFFFFFFFF
        w, h = hal.size_of(up)
        return PortraitFrame(self.index,
                             t_read - self.s.capture_latency_ms * 1e-3,
                             up, hal.to_bgr(up), w, h)

    def face_crop(self, det_box, now: float) -> FaceCrop | None:
        """Head crop of `det_box` (detection-portrait px) from the full
        channel, if the 5 Hz schedule allows; None otherwise."""
        if not self.faces.due(now):
            return None
        pw, ph = self.det_map.portrait_size
        roi = head_roi(det_box, pw, ph)
        if roi[2] - roi[0] < 2 or roi[3] - roi[1] < 2:
            return None
        k = self.scale
        full_roi = tuple(v * k for v in roi)                 # full portrait
        sx1, sy1, sx2, sy2 = self.full_map.box_to_sensor(full_roi)
        x, y = int(math.floor(sx1)), int(math.floor(sy1))
        w = max(2, int(math.ceil(sx2)) - x)
        h = max(2, int(math.ceil(sy2)) - y)
        x, y = max(0, x), max(0, y)
        w, h = min(w, self.s.full_w - x), min(h, self.s.full_h - y)
        full = self.main.read()
        cut = hal.crop(full, x, y, w, h)
        up = hal.rotate(cut, self.s.rotate_deg)
        self.faces.took(now)
        # Where the cut, as rounded, sits upright in detection-portrait px.
        p = self.full_map.box_to_portrait((x, y, x + w, y + h))
        return FaceCrop(up, hal.to_bgr(up), tuple(v / k for v in p), k)
