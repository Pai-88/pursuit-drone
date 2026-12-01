"""The MaixPy boundary: the only module in vision/maixcam that imports `maix`.

Everything else in the onboard app talks to the board through these few
functions, so the host tests replace the `maix` package with a fake
(vision/tests/fake_maix.py) and run the same app code. API names are MaixPy
v4's (wiki.sipeed.com/maixpy/api, read 22 Nov 2026) for the image pinned in
README.md; a later image that renames one fails here, loudly, at start-up.

  camera   maix.camera.Camera(w, h, format, fps=..., buff_num=...) and
           .add_channel(w, h, format, fps=...); .read()
  image    maix.image.image2cv(img, ensure_bgr, copy), cv2image(array, bgr,
           copy); Image.crop(x, y, w, h), .rotate(angle) (anticlockwise,
           90 and 270 swap width and height)
  nn       maix.nn.YOLO11(model, dual_buff), .detect(img, conf_th, iou_th,
           keypoint_th=...); maix.nn.FaceRecognizer(detect_model,
           feature_model, dual_buff), .recognize(img, conf_th, iou_th,
           compare_th, get_feature=True)
  uart     maix.peripheral.pinmap.set_pin_function("A18", "UART1_RX") and
           ("A19", "UART1_TX"); maix.uart.UART("/dev/ttyS1", 460800);
           .read(len=-1, timeout=0), .write(bytes). UART0 (A16/A17) is the
           Linux console and the maix protocol port: never used here.
  wdt      maix.wdt.WDT(id, feed_ms) (or maix.peripheral.wdt), .feed()
  video    maix.video.Encoder(path, width, height, type, framerate, bitrate)
  sys      maix.sys.os_version(), maixpy_version(), cpu_temp()
"""
from __future__ import annotations

import importlib


def _maix(name: str):
    """maix.<name>, imported on first use (the tests install a fake first)."""
    return importlib.import_module(f"maix.{name}")


def available() -> bool:
    try:
        importlib.import_module("maix")
        return True
    except ImportError:
        return False


# ------------------------------------------------------------------ system --
def versions() -> dict:
    s = _maix("sys")
    out = {}
    for key, fn in (("os", "os_version"), ("maixpy", "maixpy_version")):
        try:
            out[key] = str(getattr(s, fn)())
        except Exception as exc:                          # pragma: no cover
            out[key] = f"unknown ({exc})"
    return out


def cpu_temp_c() -> float | None:
    try:
        temps = _maix("sys").cpu_temp()
        return max(float(v) for v in temps.values()) if temps else None
    except Exception:
        return None


# ------------------------------------------------------------------ camera --
def image_format(name: str):
    return getattr(_maix("image").Format, name)


def open_camera(width: int, height: int, fmt: str, fps: float,
                buff_num: int = 2):
    cam_mod = _maix("camera")
    return cam_mod.Camera(width, height, image_format(fmt), fps=fps,
                          buff_num=buff_num)


def add_channel(cam, width: int, height: int, fmt: str, fps: float,
                buff_num: int = 2):
    return cam.add_channel(width, height, image_format(fmt), fps=fps,
                           buff_num=buff_num)


def to_bgr(img):
    """maix Image -> numpy BGR (a copy, safe to keep)."""
    return _maix("image").image2cv(img, ensure_bgr=True, copy=True)


def from_bgr(array):
    return _maix("image").cv2image(array, bgr=True, copy=True)


def rotate(img, deg: int):
    """Anticlockwise by 90 or 270 (MaixPy's convention)."""
    return img.rotate(deg)


def crop(img, x: int, y: int, w: int, h: int):
    return img.crop(int(x), int(y), int(w), int(h))


def load_image(path: str):
    """maix.image.load: a picture file as a maix Image (RGB888)."""
    return _maix("image").load(path)


def size_of(img) -> tuple[int, int]:
    return int(img.width()), int(img.height())


# ------------------------------------------------------------------ models --
def yolo11(model: str):
    return _maix("nn").YOLO11(model=model, dual_buff=True)


def face_recognizer(detect_model: str, feature_model: str):
    return _maix("nn").FaceRecognizer(detect_model=detect_model,
                                      feature_model=feature_model,
                                      dual_buff=False)


# -------------------------------------------------------------------- uart --
def open_uart(device: str, baud: int, pins: dict):
    """Set the pin functions, then open. `pins` maps pin to function, e.g.
    {"A18": "UART1_RX", "A19": "UART1_TX"}."""
    try:
        pinmap = _maix("peripheral.pinmap")
    except ImportError:                                   # pragma: no cover
        pinmap = _maix("pinmap")
    for pin, func in pins.items():
        err = pinmap.set_pin_function(pin, func)
        if err not in (None, 0) and str(err).split(".")[-1] not in (
                "ERR_NONE", "0"):
            raise RuntimeError(f"pinmap {pin} -> {func} failed: {err}")
    return _maix("uart").UART(device, int(baud))


# ---------------------------------------------------------------- watchdog --
def watchdog(feed_ms: int):
    try:
        wdt = _maix("wdt")
    except ImportError:
        wdt = _maix("peripheral.wdt")
    return wdt.WDT(0, int(feed_ms))


# ------------------------------------------------------------------- video --
def encoder(path: str, width: int, height: int, fps: int, bitrate: int):
    video = _maix("video")
    return video.Encoder(path, width, height, type=video.VideoType.VIDEO_H264,
                         framerate=fps, bitrate=bitrate)
