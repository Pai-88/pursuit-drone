"""A stand-in for MaixPy's `maix` package, for the host tests.

It implements only the calls vision/maixcam/hal.py makes, with MaixPy's
signatures and conventions (Image.rotate is anticlockwise; 90 and 270 swap
width and height; image2cv gives BGR). Scripted model outputs come from the
`script` attributes. install() puts it in sys.modules; uninstall() removes it.
"""
from __future__ import annotations

import sys
import types

import numpy as np


class Image:
    def __init__(self, array: np.ndarray):
        self.array = np.ascontiguousarray(array)

    def width(self) -> int:
        return int(self.array.shape[1])

    def height(self) -> int:
        return int(self.array.shape[0])

    def rotate(self, angle):
        k = {90: 1, 180: 2, 270: 3, -90: 3}[int(angle)]
        return Image(np.rot90(self.array, k))

    def crop(self, x, y, w, h):
        return Image(self.array[y:y + h, x:x + w])


class Obj:
    def __init__(self, x, y, w, h, class_id=0, score=0.9, points=(),
                 feature=()):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.class_id, self.score = class_id, score
        self.points, self.feature = list(points), list(feature)


class Camera:
    """Frames come from `source(w, h)`; reads are counted."""
    source = None

    def __init__(self, w=-1, h=-1, fmt=None, fps=-1, buff_num=3):
        self.w, self.h, self.fps = w, h, fps
        self.reads = 0
        self.channels = []

    def add_channel(self, w=-1, h=-1, fmt=None, fps=-1, buff_num=3):
        ch = Camera(w, h, fmt, fps, buff_num)
        self.channels.append(ch)
        return ch

    def read(self, block=True, block_ms=-1):
        self.reads += 1
        if Camera.source is not None:
            return Image(Camera.source(self.w, self.h))
        y, x = np.mgrid[:self.h, :self.w]
        img = np.zeros((self.h, self.w, 3), np.uint8)
        img[..., 0] = (x * 255 // max(self.w - 1, 1)).astype(np.uint8)
        img[..., 1] = (y * 255 // max(self.h - 1, 1)).astype(np.uint8)
        return Image(img)


class YOLO11:
    script = None               # callable(image) -> list[Obj]

    def __init__(self, model="", dual_buff=True):
        self.model = model

    def detect(self, img, conf_th=0.5, iou_th=0.45, fit=None,
               keypoint_th=0.5, sort=0):
        return list(YOLO11.script(img, self.model)) if YOLO11.script else []


class FaceRecognizer:
    script = None               # callable(image) -> list[Obj]

    def __init__(self, detect_model="", feature_model="", dual_buff=True):
        pass

    def recognize(self, img, conf_th=0.5, iou_th=0.45, compare_th=0.8,
                  get_feature=False, get_face=False, fit=None):
        return list(FaceRecognizer.script(img)) if FaceRecognizer.script \
            else []


class UART:
    def __init__(self, device, baud):
        self.device, self.baud = device, baud
        self.rx = bytearray()
        self.tx = bytearray()

    def read(self, len=-1, timeout=0):
        data, self.rx[:] = bytes(self.rx), b""
        return data

    def write(self, data):
        self.tx += bytes(data)
        return len(data)


class WDT:
    def __init__(self, id, feed_ms):
        self.feeds = 0

    def feed(self):
        self.feeds += 1
        return 0


class Encoder:
    def __init__(self, path="", width=2560, height=1440, format=None,
                 type=None, framerate=30, gop=50, bitrate=3000000):
        self.path, self.frames = path, 0

    def encode(self, img=None, pcm=b""):
        self.frames += 1


PIN_CALLS: list = []


def install():
    maix = types.ModuleType("maix")
    image = types.ModuleType("maix.image")
    image.Image = Image
    image.Format = types.SimpleNamespace(FMT_RGB888=1, FMT_BGR888=2,
                                         FMT_YVU420SP=3, FMT_GRAYSCALE=4)
    image.image2cv = lambda img, ensure_bgr=True, copy=True: \
        np.array(img.array, copy=True)
    image.cv2image = lambda arr, bgr=True, copy=True: Image(np.array(arr))
    image.load = lambda path: Image(np.full((120, 100, 3), 128, np.uint8))
    camera = types.ModuleType("maix.camera")
    camera.Camera = Camera
    nn = types.ModuleType("maix.nn")
    nn.YOLO11 = YOLO11
    nn.FaceRecognizer = FaceRecognizer
    uart = types.ModuleType("maix.uart")
    uart.UART = UART
    peripheral = types.ModuleType("maix.peripheral")
    pinmap = types.ModuleType("maix.peripheral.pinmap")
    pinmap.set_pin_function = lambda pin, func: PIN_CALLS.append((pin, func))
    peripheral.pinmap = pinmap
    wdt = types.ModuleType("maix.wdt")
    wdt.WDT = WDT
    video = types.ModuleType("maix.video")
    video.Encoder = Encoder
    video.VideoType = types.SimpleNamespace(VIDEO_H264=0)
    msys = types.ModuleType("maix.sys")
    msys.os_version = lambda: "maixcam-2026-01-24-maixpy-v4.12.5"
    msys.maixpy_version = lambda: "4.12.5"
    msys.cpu_temp = lambda: {"cpu": 52.0}
    mods = {"maix": maix, "maix.image": image, "maix.camera": camera,
            "maix.nn": nn, "maix.uart": uart, "maix.peripheral": peripheral,
            "maix.peripheral.pinmap": pinmap, "maix.wdt": wdt,
            "maix.video": video, "maix.sys": msys}
    for name, mod in mods.items():
        if "." in name:
            setattr(maix, name.split(".", 1)[1].split(".")[0], mods[
                name if name.count(".") == 1 else name.rsplit(".", 1)[0]])
        sys.modules[name] = mod
    return maix


def uninstall():
    for name in list(sys.modules):
        if name == "maix" or name.startswith("maix."):
            del sys.modules[name]
