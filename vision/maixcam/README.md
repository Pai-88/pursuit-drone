# PURSUIT-1 onboard vision (Sipeed MaixCAM Lite)

The person detector, tracker, face lock, range fusion and follow law, on the
aircraft. The XIAO ESP32-S3 companion stays the safety computer; this board
sends it protocol v3 setpoints over a UART and nothing else. Nothing here has
been run on a MaixCAM yet: every step below is a bench step still to do.

## 1. Pinned system image

| Item | Value |
|---|---|
| System image | `maixcam-2026-01-24-maixpy-v4.12.5.img.xz` (295 MB, spec), from the MaixPy v4.12.5 release on GitHub (`sipeed/MaixPy`, tag v4.12.5, read 22 Nov 2026) |
| MaixPy | 4.12.5 |
| Not this one | `maixcam-pro-*` (MaixCAM-Pro) and anything for MaixCAM2 |

The code calls only the MaixPy v4 API listed at the top of `hal.py`; a newer
image is adopted only after it passes the same bench checks (section 5), and
its exact file name replaces the one above. `main.py` prints the image and
MaixPy versions it finds (`maix.sys.os_version()`, `maixpy_version()`) at
every start; write them into the bench log.

## 2. Flashing (Sipeed's steps for the MaixCAM)

1. A microSD card (16 to 32 GB, A1, est) in a card reader on the laptop. A new
   or never-flashed card must go this way: the USB route only updates a card
   that already boots.
2. In balenaEtcher pick the `.img.xz` and the card, Flash. If the OS offers to
   format the card afterwards, do not: that erases the system. Eject.
3. Card into the MaixCAM, power on, wait about a minute for the first boot.
4. Later updates of a working card: power off, hold the `user` button, connect
   USB, release once the USB disk appears, Flash it in Etcher, then reset.
5. Shut down from software, not by pulling power, to avoid corrupting the card.

## 3. Files on the card

| Path on the card | What | From |
|---|---|---|
| `/root/pursuit/vision/` | this repository's `vision/pursuit`, `vision/maixcam`, `vision/configs` | copied over USB or `scp` while disarmed on the bench |
| `/root/models/yolo11n_224x320_person.mud` | YOLO11n, portrait input 224 x 320, INT8 for the SG2002 NPU | converted with Sipeed's MaixCAM model toolchain from the Ultralytics YOLO11n ONNX; MaixPy's own 320 x 224 models are landscape and would shrink a standing person |
| `/root/models/yolo11n_pose_224x320.mud` | YOLO11n-pose, the same input, for the gestures | as above |
| `/root/models/retinaface.mud`, `face_feature.mud` | face detector with 5 landmarks and the face feature model behind `maix.nn.FaceRecognizer` | the MaixCAM's built-in models, or a converted model if VIS-001 asks for one (FRONTIER step 12) |
| `/root/pursuit/targets/` | the device gallery (`NAME.npz`, domain `maixcam`) and `consent_log.csv` | `maixcam/enroll.py` only |
| `/root/pursuit/consent.json` | the session's recording consent | written by the operator before a session (recorder.py) |
| `/root/pursuit/sessions/` | flight logs and, with consent, video | the app; deleted after 30 days unless cleared |

Galleries, consent logs and sessions never leave the card except for the
post-flight render on the laptop, and never go into git.

## 4. Wiring (the wiring sheet in docs/deploy/wiring is the reference)

| MaixCAM | XIAO companion | Note |
|---|---|---|
| A19, UART1 TX | the companion's UART RX (D8 or D9, as firmware `config.h` assigns), through 1 kOhm | `/dev/ttyS1`, 460800 8N1 |
| A18, UART1 RX | the companion's UART TX (the other of D8, D9), through 1 kOhm | |
| GND | GND | |
| 5 V in | the board's 5 V pad through a 1N5817 | |

UART0 (A16, A17) is the Linux console and MaixPy's own protocol port; it is
never wired to the companion, or boot messages would land in its receiver.

## 5. Bench steps, props off (FRONTIER section 5, steps 8, 11, 12)

1. Weigh board and camera: 16 g or less (else the LicheeRV Nano W route).
2. `python3 -c "from maix import sys; print(sys.os_version(), sys.maixpy_version())"`
   matches section 1.
3. Rotation: run `main.py` with `allow_unvalidated: true` in a copy of the
   profile, hold a hand at the top of the view and check the log's target box
   is at the top of the upright frame; if not, `camera.rotate_deg` is 270.
4. Detection 25 fps or more for 10 min, 1.8 W or less at 5.0 V, SoC 80 C or
   less in still air; full-resolution crops at 5 Hz beside detection and
   recording (else `full_w: 1920`, `full_h: 1080`).
5. A 0.15 m card at 3.0 m measures 70 px or more in the crop.
6. The link: the companion's `v` line shows source 2 (UART) and 0 CRC errors
   over 10 min; the light-flash latency 70 ms or less on average and 100 ms or
   less at worst over 50 samples; then set `camera.capture_latency_ms`.
7. Calibrate the lens and the tilt (VIS-04) with `tools/calibrate_camera.py`
   on full-resolution frames and replace `configs/gc4653_portrait.yaml`; until
   then the follow law only yaws.
8. Enrol (`maixcam/enroll.py`, two sessions or more), then VIS-001 on the
   device (`maixcam/far_eval.py`). Only when it passes: write the thresholds
   into `configs/maixcam_device.yaml` with the run's date and set
   `faces.thresholds_validated: true`. Until then the app never sets ARMED.

## 6. Running

```
python3 /root/pursuit/vision/maixcam/main.py \
    --config /root/pursuit/vision/configs/maixcam_device.yaml
```

`device.target` must name the enrolled person, or the app refuses to start.
At start it switches Wi-Fi off, purges expired sessions, opens a session,
starts the hardware watchdog (2 s, est) and runs the 30 Hz loop.

Binding: aircraft on the floor, Betaflight disarmed, the person alone in view
about 3 m away facing the camera. After five face reads the lock waits for the
person to raise both hands (about 1 s); then it is LOCKED. In the air a lost
lock is held and landed, never re-bound. Gestures in the air: both hands up is
HOLD, both arms out to the sides is LAND; nothing else.

## 7. What the app never does

Command thrust, move ARM, re-bind in the air, move an identity while armed,
re-acquire on the body alone, transmit by radio, record video without a
consent record, log a face, an embedding or a bystander's identity.
