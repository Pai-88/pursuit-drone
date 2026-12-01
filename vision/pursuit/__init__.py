"""PURSUIT-1 vision: person detection, identity lock and the follow law.

Two hosts run this package.

  onboard  the Sipeed MaixCAM Lite on the aircraft (vision/maixcam/): the
           detector, tracker, face lock, range fusion and follow law, sending
           protocol v3 setpoints to the XIAO companion over a UART. The XIAO
           is the safety computer and Betaflight keeps attitude.
  laptop   run.py: the bench source for the stage-1 gates and the fallback
           path, sending protocol v2 over Wi-Fi. Never in the flight loop of
           the onboard build.

Pipeline (both hosts):

    frame -> YOLO11 person boxes -> ByteTrack -> face -> target lock
          -> range (front time-of-flight under the box, else box height)
          -> follow law -> CRC-checked command

The shared modules (config, boxes, bytetrack, identity, facequality, body,
gallery, lock, target_kf, geometry, rangefuse, control, protocol) import only
numpy and the standard library at module level, so the onboard computer runs
the same code the host tests exercise. Imports below are lazy for the same
reason: `import pursuit.lock` must not load ONNX Runtime or OpenCV.
"""

__version__ = "1.0.0"

_LAZY = {
    "Config": ("config", "Config"),
    "LockState": ("lock", "LockState"),
    "Pipeline": ("pipeline", "Pipeline"),
    "FrameResult": ("pipeline", "FrameResult"),
    "Command": ("protocol", "Command"),
    "Telemetry": ("protocol", "Telemetry"),
}

__all__ = ["Config", "Pipeline", "FrameResult", "LockState",
           "Command", "Telemetry", "__version__"]


def __getattr__(name):
    """PEP 562: resolve the public names on first use, not at import."""
    target = _LAZY.get(name)
    if target is None:
        raise AttributeError(f"module 'pursuit' has no attribute {name!r}")
    import importlib
    module = importlib.import_module(f".{target[0]}", __name__)
    value = getattr(module, target[1])
    globals()[name] = value
    return value
