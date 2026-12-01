# PURSUIT-1: vision

Two hosts run this package. In the onboard build (decisions of 22 November
2026) a Sipeed MaixCAM Lite on the aircraft runs detection, tracking, the face
lock, range fusion and the follow law, and sends protocol v3 setpoints to the
XIAO companion over a UART: see [maixcam/README.md](maixcam/README.md). The
XIAO is the safety computer and Betaflight runs stabilisation; nothing here
commands thrust. This file covers the laptop path (`run.py`), which stays as
the stage-1 bench source and is never in the onboard build's flight loop.

```
frame -> YOLO11 person boxes -> ByteTrack -> face -> target lock
      -> range (front ToF under the box, else ground plane, else box height)
      -> follow law -> CRC-checked command -> companion
```

**It runs with no drone.** Omit `--link` and the pipeline runs on your webcam,
the HUD shows exactly the setpoints it *would* transmit, and nothing is sent.

## Quick start

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python fetch_models.py          # ~300MB, once

# consent first: nobody is enrolled without a recorded reference
.venv/bin/python enroll.py --name alex --consent-ref REF
.venv/bin/python run.py --target alex      # follow, link off

# stage-1 bench gates over the companion's Wi-Fi: the pilot flies (ASSIST),
# vision never commands and FOLLOW is refused
.venv/bin/python run.py --bench-source --link

# the simulator on this machine takes anything
.venv/bin/python run.py --target alex --link --host 127.0.0.1
```

What may transmit to a non-loopback host (review items 11 and 19): only the
aircraft's own camera (`--source fpv:N`, never mirrored, with `--camera` naming
a calibrated profile from `tools/calibrate_camera.py`) and only with
`--target`, the one enrolled person to follow; or `--bench-source`, where vision
never commands. A webcam, a file or a stream would steer an aircraft open loop.
The onboard build has no `fpv:` camera, so on it the laptop only ever runs the
bench gates.

`run.py` keys: hold `SPACE` as the deadman (armed only while held, never latched) · `r` reset lock · `t` toggle other tracks ·
`f` full screen · `h` spotlight · `p` pause vision (the deadman is still read while paused) · `x` or `Esc` quit
(`q` also quits, except with the keyboard pilot, where it is yaw left).

macOS will ask for camera permission the first time. If it never asks, grant it
under System Settings → Privacy & Security → Camera.

## Why this stack

Everything is ONNX Runtime on CoreML: no torch, no ultralytics. That was
initially forced (Python 3.14 has no torch wheels) and turned out to be the
better call: 40MB of dependencies instead of 2.5GB, the detector runs on the
Apple Neural Engine, and the same three `.onnx` files will run unchanged on a
Jetson or a Pi if the pipeline ever moves onto a companion board.

| stage | model | size | ~ms |
|---|---|---|---|
| person detection | YOLO11n, fixed 480x640 | 10.9 MB | 4 to 6 |
| face detection | SCRFD 10G | 16.9 MB | 30 |
| face embedding | ArcFace R50 (w600k) | 174 MB | 8 |

~22 fps with faces every frame, ~30 fps locked (faces run on a cadence).
(Face timings above predate the 2026-11-18 front-end work; detector re-measured.)

The release `yolo11n.onnx` has a dynamic input, and ORT's CoreML provider
cannot compile a dynamic graph as one unit: measured on `camera_test.jpg` it ran
in 38.9 ms on "CoreML" against 18.1 ms on plain CPU. `tools/fix_shapes.py`
(also run by `fetch_models.py`, no download) writes `yolo11n_480x640.onnx` with
every dim fixed, which runs in 4.2 ms on CoreML (14.5 ms CPU). 480x640 is the
analog camera's native 4:3, so its frames reach the detector with no padding;
a 16:9 webcam frame gets the same 640x360 of content a square 640 input gave.
`onnxbase.Session(static_only_accel=True)` keeps CoreML only for static graphs
and sends a dynamic one to the CPU on purpose.

Default detector since 2026-11-18: **YOLO11s** at a fixed 480x640 (`models/yolo11s_480x640.onnx`, COCO mAP 47.0
against 39.5 for YOLO11n). Ultralytics ships it only as a PyTorch checkpoint, so `tools/export_yolo11s.sh` exports it
once in a throwaway venv (checksum-checked; the vision venv never gets torch). Measured on CoreML (M5): 11.5 ms
against 6.7 ms for YOLO11n in the same run. On the two fixture images under simulated analog noise, blur, darkness
and distance both models found 95 to 96 % of the people, so the gain has to be shown on real `--record` footage.
Without the exported file, `DetectorConfig` falls back to YOLO11n.

## Video front end (analog FPV)

`pursuit/frontend.py` holds everything between the receiver and the detector;
its tunables are `FrontEndConfig`.

**Frame-health gate.** Many UVC receivers repeat the last frame, or switch to a
blue or black screen, when the signal drops, and a weak carrier digitises as
snow. All of these look like valid video. Every frame is checked on a 64x48
grey thumbnail (about 0.4 ms): near-zero difference from the previous frame
means frozen (analog noise means two real frames are never identical), plus
flat/black, blue and snow tests. Thresholds come from measurement, recorded
next to each one. A rejected frame counts as missing: no detection, no tracker
step, no fresh command. After 150 ms of them the pipeline issues a FAILSAFE hold
and the HUD prints the reason (`VIDEO FROZEN 180ms  FAILSAFE HOLD`). The frozen
test runs only for `fpv:` sources; a webcam on a still room can legitimately
deliver near-identical frames.

**Threads.** Capture, inference, HUD, the window and recording no longer share
a loop. A capture thread keeps only the newest frame and stamps it with
`time.monotonic()` right after the grab; the controller subtracts `--latency`
(the measured photon-to-grab delay, `ControlConfig.video_latency_s`, 35 ms by
default) once, and `run.py` prints the value it applies. A recording replayed
with `--source` is shifted onto the live clock and paced at the recorded rate,
so the controller sees the same frame ages as the live run did; the vision thread runs gate, detector, tracker, lock,
controller and arbiter and submits to the pump; the pump sends a new command
at once (measured 0.01 to 0.03 ms from submit to the socket, against up to
39 ms when it waited for the next keepalive slot) and keeps its 30 Hz
keepalive; HUD drawing and `imshow` stay on the main thread as macOS requires.
The capture time is passed down as `t_frame` to the tracker, lock and
controller.

**Receiver mode.** `fpv:N` asks for YUYV 640x480 at 30 fps (MJPG as the
fallback) and logs what the receiver actually gave, since a UVC device quietly
substitutes the nearest mode it has.

**Recording for replay.** `--record runs/x.avi` writes the RAW frames the
pipeline saw (not the HUD) plus `runs/x.avi.csv` with each frame's capture
time, on its own thread; a slow disk drops recorded frames, never commands.
`--source runs/x.avi` replays it with the recorded timestamps. `--record-hud`
still writes the annotated view if you want it.

**Analog preprocessing, detector input only.** `--deinterlace` keeps one field
and line-doubles it (no comb teeth on motion, half the vertical resolution);
`--clahe` equalises L. Both are off by default and never touch the frame used
for face detection or embedding. Measured on a 640x480 frame
(`tools/frontend_bench.py`): deinterlace 0.04 ms, CLAHE 1.2 ms, neither
changed the detector's count on the two fixture images; turn them on only if
a recorded flight shows they help.

**Predicted tracks.** Lost-but-recent tracks are handed to the lock as well,
flagged `predicted=True`, so one missed detection is a coast on the Kalman
prediction instead of a hole in the command stream.

## Identity: two signals, different jobs

Face recognition alone does not survive flight. The subject turns around,
walks off, looks down, and a face-only lock breaks every few seconds, so the
drone stops dead each time. So identity is split:

- **Face (ArcFace)**: *acquires* and *re-confirms*. Authoritative, strict
  threshold, the only thing allowed to start a lock.
- **Torso colour histogram**: *sustains* only. It answers "is this the same
  body I confirmed 0.4s ago?", which is a much easier question than "who is
  this?", and it costs nothing.

The appearance model updates **only on face-confirmed frames**. An
unconditioned EMA slowly walks onto whoever the tracker happens to be
following, so within a minute it would confidently confirm a stranger.

Measured on `tests/data/zidane.jpg` (two people, one enrolled):

| | cosine similarity |
|---|---|
| different people | **0.037** |
| same person, 0.6× scale | 0.995 |
| same person, 0.4× + blur | 0.932 |
| same person, underexposed | 0.991 |
| match threshold | 0.36 |

## The lock state machine

```
SEARCHING ──face confirmed 5 frames──► LOCKED
    ▲                                    │ no confirmation
    └────── unlock timeout (45f) ─── COASTING ──(re-confirm)──► LOCKED
                                         │
                                         ▼  LOST → failsafe → SEARCHING
```

Acquiring is deliberately slower than holding. Symmetric thresholds make the
lock oscillate between two people standing together and the drone yaws back and
forth between them.

Coasting is graded, not binary. For 20 frames after losing the subject the
drone keeps chasing the Kalman prediction: that is almost always a brief
occlusion. After that it holds station but *keeps the track identity*, so
walking back into frame re-locks instantly.

The body channel is a **768-d learned person-ReID embedding** (OpenCV Zoo
youtu-reid, 1.1ms per crop on CoreML, batched across tracks). It falls back to
an HSV colour histogram if the model is missing. The upgrade is not cosmetic:
measured on four similarly-dressed people in `bus.jpg`:

| descriptor | worst score between *different* people | its threshold | verdict |
|---|---|---|---|
| colour histogram | **0.655** | 0.55 | would confirm the wrong person |
| learned re-ID | **0.385** | 0.55 | no confusion |

Three guards stop a crossing from leaving the drone following the wrong person:

- **Identity transfer**: if another track matches the enrolled face clearly
  better than the current one, the lock moves to it.
- **Face veto**: a face we could read but that scores below 0.15 is treated
  as evidence *against* the lock, and overrides a body match. Without this, an
  ID swap between two people in similar clothing is sustained by colour alone,
  forever: the body keeps agreeing and the face is never consulted. The veto
  threshold sits in the empty band between measured strangers (≤0.08) and the
  worst same-person score (≥0.5 under blur, scale and low light), so it cannot
  fire on a bad angle of the right person.

## Control

Three PD loops, no integral anywhere. A drone following a walking person has a
permanent non-zero error, that is what following *is*, and an I term would
treat it as a bias to eliminate, wind up, and overshoot every time the subject
stopped.

| axis | error signal | output |
|---|---|---|
| yaw | bearing of the target, through the lens model | deg/s, up to 46 either way |
| pitch | range in metres from box **height** | deg, up to 12 either way |
| altitude | elevation above the horizon, integrated | m, 0.4 to 1.0 (the companion's ceiling) |

With no target (LOST or SEARCHING) the command is FAILSAFE with zero yaw and
zero pitch. The companion reads ARM plus FAILSAFE as HOLD (level, same height,
no yaw) and lands after `failsafe_land_s`, so there is no search sweep: any yaw
sent then would never reach the airframe.

Distance comes from box **height**, never width or area. `zidane.jpg` is the
reason: one subject has his arms outstretched and his box is 993px wide by
511px tall. Height barely changes when someone turns sideways; width nearly
halves.

Every axis has a soft deadband (continuous, so it leaves zero smoothly), an
output clamp and a slew limit. The slew limit is the last line of defence:
even a wild vision glitch cannot command more than 110°/s of change per second.

**The altitude loop ignores a vertically clipped box.** Found on the first
real webcam run, where the setpoint walked 1.20 → 0.40 m and pinned at the
floor. When the subject is close their legs fall outside the frame, so the box
centroid sits higher than their true centre; the loop reads "target too low",
descends, and that clips *more* of them. It runs away rather than settling. If
a box touches the top or bottom edge the vertical axis holds: yaw and pitch
carry on, since the horizontal centroid and the box height are still good.

### Attitude compensation (do not remove this)

The camera is bolted to the airframe with no gimbal, so every degree of tilt
moves the whole image. Uncorrected, that is a feedback loop rather than an
offset:

```
chase forward → pitch nose-down → subject appears HIGHER in frame
             → altitude loop reads "too high" → climb → ...
```

At the 14° pitch limit through a 65° lens that apparent shift is ~200px (a
different number on the wide C04, which is why `--camera` is required to fly):
larger than any real movement the subject makes. Roll couples into yaw the same
way. `geometry.py` undoes both from the roll/pitch already in the telemetry
packet, before any error is computed. It costs nothing and it never shows up on
a webcam, which is exactly why it is easy to miss.

Set `camera.hfov_deg` to your actual lens or the correction will be scaled
wrong. Measure it: put a metre rule at a known distance, count pixels,
`f = pixels × distance / width_in_metres`.

### Lead compensation

The tracker's Kalman filter estimates target velocity every frame. The
controller aims `lead_time_s` ahead of the measured position, because at 1.5 m/s
and 3 m range the subject is ~75px ahead of where they were last seen: a
systematic lag the drone would otherwise never close.

### Standoff in metres

Enrol a subject height (`enroll.py --height 1.75`) and the follow distance
becomes a real range via the pinhole relation, instead of a fraction of frame
height. Physical, so it survives a change of camera, lens or resolution.
Without a height it falls back to the fraction.

### Tuning at a desk

Flight defaults assume the subject is metres away, filling ~45% of frame
height. At a laptop you fill 80 to 90%, so pitch sits pinned at its back-off limit
and you cannot see that axis respond:

```bash
.venv/bin/python run.py --target alex --config configs/desk.yaml
```

Retargets the standoff to arm's length so leaning in and out moves the pitch
bar. A tuning aid: do not fly with it.

## The link

Raw floats over UDP is the obvious design and a genuinely bad one. UDP
delivers packets corrupted, reordered, duplicated and late, and each has a
specific consequence: a flipped exponent bit turns 3°/s into 3e38°/s.

Every packet carries magic + version + sequence + CRC-16/CCITT. The receiver
drops anything failing a check rather than clamping it: a command you cannot
trust is worse than no command, because the watchdog handles absence safely.

`gen_protocol_header.py` emits `firmware/include/pursuit_link.h` from
`pursuit/protocol.py`, so the two ends cannot drift. The generated C and the
Python pack byte-identical frames, CRC included: verified, not assumed.

**`CommandPump`** keeps a constant 30Hz keepalive regardless of vision frame
rate, and sends each new command the moment it is submitted, so the drone can
distinguish three situations that want different responses:

| | drone should |
|---|---|
| fresh commands arriving | follow them |
| link alive, `FAILSAFE` set | laptop is fine, just can't see the target: hold |
| nothing arriving at all | laptop or WiFi is gone: land |

A command older than 150ms is **not** repeated; the pump substitutes a neutral
failsafe. Re-sending a stale hard-left yaw at 30Hz looks like a perfectly
healthy link from the firmware's side, right up until it hits something.

## Flying it: hybrid manual + autonomous

Three modes over one link. `pursuit/arbiter.py` is the only thing that authors
what goes on the wire, so no code path can arm the aircraft without passing its
checks.

| mode | who flies | throttle stick |
|---|---|---|
| `MANUAL` | you, entirely | throttle |
| `ASSIST` | you, altitude held off the ToF | climb rate: centre holds |
| `FOLLOW` | vision, while you hold the deadman | (vision) |

Four rules, in priority order:

1. **No deadman, no motors.** The arm bit is set only while you are actively
   holding the control: never latched. A toggle means a laptop left running
   in another room is still authorising flight.
2. **Touching the sticks takes control.** Any deflection past a threshold
   during `FOLLOW` drops to `ASSIST` and *latches* there. You do not have to
   find a mode button while the drone is doing something wrong; the
   instinctive reaction is the correct one. Letting go does not hand it back.
3. **Vision only ever commands in `FOLLOW`.** Elsewhere its output is computed
   for the HUD and discarded.
4. **It boots in `MANUAL`.** A system that starts in autonomy can fly away
   before anyone has agreed that it should.

Rule 2 is all-or-nothing rather than per-axis on purpose. Blending pilot yaw
with autonomous pitch sounds clever and produces an aircraft where neither
party knows who is responsible for what.

```bash
.venv/bin/python run.py --target alex             # gamepad if present
.venv/bin/python run.py --target alex --keyboard
.venv/bin/python run.py --target alex --no-pilot  # autonomous only
```

Keyboard: `wasd` roll/pitch, `qe` yaw, `ik` throttle, `1`/`2`/`3` mode,
**hold SPACE** as the deadman, `x` to quit. Digital, so it ramps: fine for
bench-testing the mode logic, not for actually flying.

`pygame` has no Python 3.14 wheels, so gamepads are read as raw HID through
`hidapi`. The profiles in `pilot.py` come from published HID descriptors rather
than from testing every pad, so **treat an untested profile as a hypothesis**:

```bash
.venv/bin/python calibrate_gamepad.py --learn
```

It moves you through one control at a time and reports which byte responds.

An RC receiver would be better than any of this. `D7/GPIO44` is a free hardware
UART RX pin, exactly what SBUS or CRSF needs, giving a control link that does
not depend on WiFi, a laptop, or Python not crashing. Hand-wired to the
castellated pad; no board change.

## Testing without an aircraft

```bash
.venv/bin/python sim_drone.py --corrupt 0.05 --lossy 0.1   # terminal 1
.venv/bin/python run.py --target alex --link --host 127.0.0.1   # terminal 2
```

The simulator implements the same watchdog the firmware must, and injects the
failures the real link will have. A corrupted packet that gets *accepted* is
the serious bug, and the only way to know the CRC catches it is to corrupt some.

```bash
.venv/bin/python -m pytest tests/ -q          # 375 tests (2026-11-18)
.venv/bin/python -m pytest tests/ -q -m "not slow"   # skip model loading
```

The suite covers, among others: every one of the 240 single-bit flips in a
command packet being rejected; the yaw/pitch/altitude sign conventions; that a
coasting track cannot steal a neighbour's identity; that a clipped box cannot
run the altitude setpoint into the floor; and a full pipeline run that enrols a
real face and holds lock across a 45-frame pan while steering the right way.

### Measured on a MacBook Pro webcam, one enrolled subject

| | |
|---|---|
| lock held | 97% of frames (194/200) |
| face confirmation | 0.78 to 0.85 |
| body sustain between face checks | 0.98 to 1.00 |
| frames with face stage | 33ms → **without**, 78ms → with |
| overall | 13 to 15 fps at 1280×720 |

That table predates the fixed-shape detector: the detector stage is now 4 to
6 ms on CoreML, so the face stage dominates; raising the locked face interval
buys frame rate if the follow loop needs it.

A bigger detector is the obvious next upgrade, and nothing is downloaded
without approval. Expected budget at 480x640 fixed shape on CoreML, scaled
from the measured YOLO11n (6.5 GFLOPs, 4.2 ms): YOLO11s (21.5 GFLOPs, COCO
mAP 39.5 to 47.0) about 9 to 12 ms, same output format, drop-in. YOLO26n/s
cost about the same as YOLO11n/s per size, but ship an NMS-free end-to-end
head whose output is not the (1, 84, N) layout `detect.py` parses, so they
need a parser change; check the published mAP before choosing. Small-person
recall at range is what the analog link costs, and the s models are where it
comes back. Export with `dynamic=False, imgsz=[480,640]`
or run `tools/fix_shapes.py --src` on the downloaded graph.

## Layout

```
pursuit/
  config.py      every tunable, YAML-overridable
  onnxbase.py    ORT session factory (CoreML only for static graphs),
                 rectangular letterbox, NMS, IoU
  detect.py      YOLO11n person detection (fixed-shape 480x640 copy)
  frontend.py    frame-health gate, capture thread, raw recorder, pump
  face.py        SCRFD detect + ArcFace embed + 5-point alignment
  body.py        torso colour descriptor, drift-guarded memory
  bytetrack.py   Kalman + Hungarian, 3-pass association
  gallery.py     enrolled identities on disk
  lock.py        the target lock state machine
  control.py     PD loops -> setpoints
  protocol.py    packet format, CRC16
  link.py        UDP transport, telemetry, CommandPump
  hud.py         annotated preview
  pipeline.py    orchestration + per-stage timing
enroll.py  run.py  sim_drone.py  fetch_models.py  gen_protocol_header.py
tools/fix_shapes.py       fixed-shape detector copies + CPU/CoreML bench
tools/frontend_bench.py   front-end stage timings
```

## Not done yet

- Nothing has flown. Bench runs use the webcam or `--source fpv:N`; the
  frozen/blue/snow thresholds were set on synthetic analog noise and fixture
  images and must be re-checked on a real receiver recording (`--record`).
- Firmware must honour `FLAG_ARMED`, implement the watchdog described above,
  and never act on a packet that fails `pursuit_cmd_valid()`.
- Gains in `ControlConfig` are reasoned, not flight-tuned. Expect to retune
  `yaw_kp` and `target_height_frac` on the first real flight, outdoors, with
  props off first.
