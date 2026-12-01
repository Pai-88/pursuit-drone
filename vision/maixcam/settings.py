"""The device profile: vision/configs/maixcam_device.yaml.

Two sections. `pursuit:` overlays pursuit.config.Config (the shared lock and
follow law, with the same type and bound checks as on the laptop). `device:`
fills DeviceSettings below. Unknown keys fail, as on the laptop.

Thresholds. The face model on the device is not the laptop's ArcFace R50, so
its match and veto thresholds cannot be the laptop's 0.36 and 0.15: the
profile carries placeholders, "set by VIS-001 on the device", and
`faces.thresholds_validated: false`. While that is false the app never sets
ARMED (the companion then lands or stays down), unless the bench-only
`allow_unvalidated` is set for a props-off test, which the app reports on
every start.
"""
from __future__ import annotations

import dataclasses
import os
from dataclasses import dataclass, field

from pursuit.config import Config, _coerce, _field_types
from pursuit.miniyaml import load_file
from pursuit.rangefuse import TofConfig

from .camera import CameraSettings
from .gestures import GestureConfig
from .recorder import RecordConfig

VISION_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@dataclass
class ModelPaths:
    # Converted for the SG2002 NPU (MaixCAM .mud); see README.md, step 4.
    detector: str = "/root/models/yolo11n_224x320_person.mud"
    face_detect: str = "/root/models/retinaface.mud"
    face_feature: str = "/root/models/face_feature.mud"
    pose: str = "/root/models/yolo11n_pose_224x320.mud"


@dataclass
class UartSettings:
    device: str = "/dev/ttyS1"
    baud: int = 460800
    rx_pin: str = "A18"
    tx_pin: str = "A19"

    @property
    def pins(self) -> dict:
        return {self.rx_pin: "UART1_RX", self.tx_pin: "UART1_TX"}


@dataclass
class FaceDeviceSettings:
    thresholds_validated: bool = False
    # Skip face reads while the heading turns faster than this (rolling
    # shutter smear, FRONTIER risk 18; PCP-04's gate), est.
    max_yaw_rate_dps: float = 10.0


@dataclass
class StallSettings:
    # Pipeline stalled longer than this: no ARMED, no LOCKED (FRONTIER
    # section 2.5, item 7).
    frame_stall_ms: float = 150.0
    # 95th percentile of frame intervals over the window above this: hold
    # (FAILSAFE), no LOCKED (review item 44, AA-05).
    p95_window_s: float = 2.0
    p95_limit_ms: float = 120.0


@dataclass
class DeviceSettings:
    target: str = ""
    gallery: str = "/root/pursuit/targets"
    camera_profile: str = "configs/gc4653_portrait.yaml"
    camera: CameraSettings = field(default_factory=CameraSettings)
    models: ModelPaths = field(default_factory=ModelPaths)
    uart: UartSettings = field(default_factory=UartSettings)
    faces: FaceDeviceSettings = field(default_factory=FaceDeviceSettings)
    gestures: GestureConfig = field(default_factory=GestureConfig)
    record: RecordConfig = field(default_factory=RecordConfig)
    tof: TofConfig = field(default_factory=TofConfig)
    stall: StallSettings = field(default_factory=StallSettings)
    watchdog_ms: int = 2000          # est
    allow_unvalidated: bool = False  # bench only, props off

    def profile_path(self) -> str:
        p = self.camera_profile
        return p if os.path.isabs(p) else os.path.join(VISION_ROOT, p)


def _fill(obj, values: dict, where: str) -> None:
    types = _field_types(type(obj))
    for key, value in (values or {}).items():
        if key not in types:
            raise KeyError(f"{where}: unknown key '{key}'")
        cur = getattr(obj, key)
        if dataclasses.is_dataclass(cur):
            if not isinstance(value, dict):
                raise ValueError(f"{where}.{key}: expected a mapping")
            _fill(cur, value, f"{where}.{key}")
        else:
            setattr(obj, key, _coerce(value, types[key], f"{where}.{key}"))


def load_settings(path: str) -> tuple[Config, DeviceSettings]:
    raw = load_file(path) or {}
    unknown = set(raw) - {"pursuit", "device"}
    if unknown:
        raise KeyError(f"{path}: unknown sections {sorted(unknown)}")
    cfg = Config()
    cfg.apply(raw.get("pursuit") or {}, where=path)
    dev = DeviceSettings()
    _fill(dev, raw.get("device") or {}, f"{path}: device")
    cfg.camera_profile = dev.profile_path()
    cfg.gallery = dev.gallery
    return cfg, dev
