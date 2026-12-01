# Vision and machine-learning architecture: figures and numbers

Figures: `docs/record/fig/arch_cv_pipeline`, `arch_cv_latency`, `arch_cv_lock`, `arch_ml_facenet`,
`arch_ml_flight_models`, `arch_ml_decision` (`.pdf` vector, `.png` 300 dpi, all 483 pt wide, at most 558 pt tall).
Scripts: `tools/figures/arch_cv/` (`run_arch.m` draws all six). Three Python steps read the code and the model files
and write JSON to `tools/figures/arch_cv/data/`; MATLAB and Simulink only draw what is in those files:

| Step | Interpreter | Writes | Reads |
|---|---|---|---|
| `stage_timing.py` | `vision/.venv` | `stage_timing.json` | runs `vision/pursuit/pipeline.py` `Pipeline.process` and keeps its `Timings` |
| `prep_vision.py` | `vision/.venv` | `arch_vision.json` | `vision/pursuit` (imports the config dataclasses and module constants), the four ONNX files, `firmware/src/companion`, `docs/deploy/betaflight_matrix1s.txt` |
| `prep_facenet.py` | `ml/.venv` | `arch_facenet.json` | `ml/train_face_embed.py` `Embedder`, `ml/runs/face_embed.pt`, `ml/runs/history.json` |

Tags: (measured) timed on this laptop through the pipeline's own `Timings` or the named microbenchmark; (code) set in
code or in the Betaflight CLI file; (file) read from a model file; (est) estimated, with the arithmetic given.
Nothing is unpickled except through the repository's own loader: `face_embed.pt` is read with
`torch.load(..., map_location="cpu", weights_only=True)` and `load_state_dict(strict=True)`, the call in
`tools/figures/record/prep_ml.py`; gallery files are read with numpy `allow_pickle=False`, for vector counts only.

Timing conditions (`stage_timing.json`): 2026-11-21 21:35, macOS on arm64, Python 3.14.3, ONNX Runtime 1.28.0 with
the CoreML provider for all four networks (as `onnxbase.py` assigns it), held to 2 intra-op threads, OpenCV to 2
threads, other jobs on the same machine. Inputs as for the display frames (`tools/figures/record/cv_frames.py`):
`vision/tests/data/bus.jpg` (four people, nobody enrolled, 90 frames) and `zidane.jpg` (180 frames, the man followed
enrolled from the mirror image into a temporary gallery that is deleted afterwards, his detection removed on frames
120 to 123), 4:3 crops at 640 x 480 paced at 30 frames a second, the first 10 frames of each run dropped. The
following run spent 166 frames LOCKED and 4 COASTING.

## 0 The onboard build (decisions of 22 November 2026)

Sections 1 to 8 below record the laptop path (C04 analogue camera, receiver, Apple-silicon laptop). In the onboard build
the C04 and the receiver are not bought, and detection, tracking, the face lock, range fusion and the follow law run on
a Sipeed MaixCAM Lite on the aircraft (`vision/maixcam/`); the laptop path stays as the stage-1 bench source
(`run.py --bench-source`: pilot commands only, FOLLOW refused) and is never in the flight loop. Nothing here has run on
a MaixCAM.

One code base. The tracker, lock, target filter, geometry, range fusion and follow law are the same modules on both
hosts (`vision/pursuit`), importing only numpy and the standard library at module level: SciPy's assignment has a
Kuhn-Munkres fallback (`boxes.py`), OpenCV's HSV histogram, area resample and Laplacian have numpy fallbacks
(`npimg.py`), PyYAML has a subset reader (`miniyaml.py`), and the package imports lazily. `tests/test_portable.py`
runs them in an interpreter with OpenCV, SciPy, ONNX Runtime and PyYAML blocked; `tests/test_maixcam_app.py` runs the
whole onboard app against a fake `maix` package. Model calls sit behind one interface (detections with `xyxy`,
`score`, `area`; faces with `xyxy`, `kps`, `embedding`, `quality`, `px_scale`): ONNX on the laptop, `maix.nn` on the
MaixCAM (`maixcam/models.py`); `maixcam/hal.py` is the only module that imports `maix`.

| Quantity | Value | Tag | Arithmetic or source |
|---|---|---|---|
| GC4653 sensor | 2560 x 1440 at up to 30 fps | spec | MaixPy camera documentation |
| lens field | 81 x 51 deg, mounted portrait: 51 deg across, 81 deg up and down | spec | FRONTIER section 2.2 |
| focal length, full upright frame | 1499 px | calc | 1280 / tan(40.5 deg); placeholder in `configs/gc4653_portrait.yaml` until calibrated |
| detection channel | 320 x 180, turned upright to 180 x 320; f 187.4 px | calc | 1499 x 180 / 1440 |
| face width at the 3 m standoff, full-resolution crop | about 75 px | calc | 0.15 m x 1499 / 3.0 |
| the same in the detection channel | about 9.4 px | calc | 0.15 x 187.4 / 3.0 |
| 1.75 m person at 3 m, detection channel | about 109 px tall | calc | 1.75 x 187.4 / 3.0 |
| face crops | 5 Hz, of the target (or the one binding candidate) only | spec | `CameraSettings.face_hz` |
| front ToF zone pitch | 11.25 deg | calc | 45 / 4 |
| a person 0.44 m wide at 3 m | 8.4 deg, about 0.75 of a zone | calc | 2 atan(0.22 / 3) |
| UART command frame | 48 B, 1.04 ms on the line | calc | 48 x 10 / 460800 |
| light to motor command, onboard | about 45 to 70 ms | est | FRONTIER section 1; the camera's own capture latency is at least about 30 ms (spec, MaixPy camera documentation) and the light-flash test sets it |

Range to the person (`pursuit/rangefuse.py`, called from `FollowController.update`, review item 16). The companion
relays every front zone (protocol v3 `TofFrame`). A 4 x 4 zone is wider than a person at 3 m, so a valid zone under the
box is often the wall behind them or a neighbour (sim, `track_toolbox.md` section 5), and the camera checks it:

1. Box range over 1.3 times the ground-plane range (`posture_ratio`) is a crouch: no metric range is offered, the follow
   law takes the ground-plane range (camera height over the tangent of the feet's depression), no approach, altitude held.
2. A zone more than 0.35 m from the box range, either way (`tof_gate_margin_m`), is not offered.
3. With no zone left, the box range is the metric range (source `camera`, continuous with `tof` in the target filter).

The zones offered are those whose centre ray projects inside the person's box between 15 % and 70 % of its height (no
head-top, no floor); the full box width is used because the zone pitch is wider than a person at 3 m, and the band is
widened by half a zone pitch when no centre falls inside (a far person). The nearest cluster (within 0.5 m, est) gives
the range. Its 1 sigma is 4 cm per zone (est) over up to three zones, plus 1 % of range (est) and a 2 m/s person-speed
term for the frame's age (est); frames more than 150 ms from the exposure are not used. A change of source between ToF
or camera and the ground plane inflates the range variance so the step is taken as position, not speed.

Crouch onset (`rangefuse.FeetCheck`). The box shrinks before rule 1 can see it, and that reads as the person walking
away. A rise in box range faster than 1.6 m/s holds forward pitch at zero until the ground range has risen by 35 % of
the box's rise, the box stops rising, or 0.6 s passes. The hold starts about 0.24 s into a crouch (sim), so a forward
command can still go out before it (`track_toolbox.md` section 12).

Rules the vision side mirrors from the companion's shield (the shield is the enforcement; these keep the vision side
from asking for what it would refuse): no forward pitch inside 1.5 m on the range used; under 1.2 m at least 3 deg
nose-up only when the rear is reported clear; no nose-up at all otherwise, except within 1.0 s of a nose-down command
(braking), so with no rear sensor the aircraft never backs away (review item 17); the standoff can never be set inside
1.5 m (`SAFE_BOUNDS`, review item 85). A new target track id resets the filter (review item 48); the altitude setpoint
is seeded from the companion's height while it is not following (review item 42).

What the MaixCAM's flags mean. FLAG_ARMED is "my pipeline is live and I ask to fly": never without an enrolled target,
never while the device thresholds are placeholders (`faces.thresholds_validated`), never on the first command after a
frame interval over 150 ms. A 95th percentile frame interval over 120 ms in 2 s, or a command more than 150 ms after
its frame's exposure, sends FAILSAFE without LOCKED. Gestures set only REQ_HOLD and REQ_LAND. The take-off decision is
the companion's.

Superseded in the findings below: finding 4 and the re-identification line of the budget (re-ID now runs one batch-1
inference per crop, `reid.py`, review item 10: CoreML recompiled on every change of batch size, 0.5 to 1.4 s per
frame with three people, measured by the review); finding 5's 640 SCRFD session (the 192 px head-region session is
built and warmed at start, the 640 px one only when used); finding 7 (`FACE_TO_BODY` is now 0.083, the width ratio,
review IDML-07). `stage_timing.py` still times each batch size on its own and should time alternating sizes.

## 1 Pipeline, `arch_cv_pipeline`

A Simulink block diagram built in memory from base blocks (masked Subsystem, Inport, Outport, Area) by
`arch_cv_pipeline.m`, printed with `sim/simulink/lib/export_diagram.m` (print, pdfcrop), scaled by 0.787 with
Ghostscript `pdfwrite` (vector kept) to 483 pt, PNG by `pdftoppm` at 300 dpi. It is a drawing: it is not simulated and
not saved. Rows: front end to tracker; face identity (right to left); body re-identification and the lock; target
filter to link; side inputs and outputs.

| Block | Module, function | Model, input, settings | Rate | Time | Source |
|---|---|---|---|---|---|
| video in, front end | `frontend.py` `LatestFrameCapture`, `FrameHealth`, `VideoWatchdog` | USB receiver 640 x 480 YUYV (MJPG fallback), 30 Hz; newest frame kept, stamped at grab; 64 x 48 health test; 150 ms of bad frames: failsafe hold | every frame | health 0.41 ms median (measured) | `FrontEndConfig`; `stage_timing.json` all_frames |
| person detector | `detect.py` `PersonDetector` | YOLO11s fixed 1 x 3 x 480 x 640 graph, CoreML; score 0.15, NMS 0.55, at most 32, class 0 | every frame | 7.55 ms median, 8.8 ms max (measured) | `DetectorConfig`; `stage_timing.json` |
| tracker | `bytetrack.py` `ByteTracker` | Kalman on (cx, cy, aspect, height); passes at 0.50 and 0.10, then re-acquisition of lost tracks; births 0.60; lost tracks kept 45 frames (1.5 s) | every frame | 0.12 ms median (measured) | `TrackerConfig` |
| face detector | `face.py` `FaceAnalyzer.head_roi`, `detect_in_rois` | SCRFD `det_10g_fixed192.onnx`, 192 x 192 per head region, CoreML; score 0.5, NMS 0.4 | every frame unless LOCKED, then every 0.167 s | 1.2 ms per region | `face.py` `open_det_session` docstring (measured 2026-11-18) |
| face embedding | `face.py` `align_face`, `FaceAnalyzer.embed` | 5-point similarity onto the 112 x 112 template; ArcFace `w600k_r50.onnx`, 512 values, unit length | each face of 28 px or more | face stage 9.50 ms median on the 117 frames it ran, 10.9 ms max (measured) | `FaceConfig`; `stage_timing.json` all_face_frames |
| quality gate | `facequality.py` `quality_of` | 28 px or more, SCRFD score 0.50 or more, sharpness 1.0 or more, yaw 65 deg or less, pitch 40 deg or less | each face | in the face stage | `FaceQualityConfig` |
| gallery match | `gallery.py` `Identity.similarity`, `Gallery.best_match` | cosine, mean of the top 3 enrolled vectors; match 0.36, veto 0.15 | each readable face | in the face stage | `FaceConfig`, `Identity.similarity` default `top_k` |
| re-identification | `reid.py` `PersonReID.embed_many` | `person_reid.onnx`, 256 x 128 crop, ImageNet scaling, 768 values, unit length, batched | LOCKED frames, called from inside `TargetLock.update` | 1.41 ms for 1 crop, 2.89 ms for 3 in one batch (measured microbenchmark) | `stage_timing.json` microbenchmarks |
| prototype bank | `identity.py` `PrototypeBank` | 8 face-confirmed and 4 body prototypes; match 0.55, margin 0.10, body anchor 0.70, near-duplicate 0.97 | LOCKED frames | | `BodyConfig.reid_match_thres`, `IdentityConfig` |
| lock | `lock.py` `TargetLock.update` | SEARCHING, LOCKED, COASTING, LOST (section 3) | every frame | 0.017 ms median (measured, body channel never reached) | `stage_timing.json` |
| target filter | `control.py` `FollowController.update`, `geometry.py` `CameraModel`, `target_kf.py` `TargetKF` | box to world bearing, elevation and range through the fisheye lens model and the attitude at exposure; constant-velocity Kalman; predicted to when the command acts | every frame | in control | `ControlConfig` |
| follow law | `control.py` `FollowController.update` | yaw PD 2.6 (deg/s)/deg and 0.25, at most 46 deg/s; range PD 7.3 deg/m and 6.5 deg/(m/s), deadband 0.10 m, standoff 3.0 m, at most 12 deg; height 0.8 per s, at most 0.5 m/s, ceiling 1.0 m | every frame | control 0.16 ms median (measured; includes the status light and re-verify policy) | `ControlConfig` |
| arbiter | `arbiter.py` `Arbiter.update` | MANUAL, ASSIST, FOLLOW; held deadman; a stick past 0.18 takes over | every frame and tick | | `Arbiter.__init__` default |
| pump and link | `link.py` `CommandPump`, `DroneLink`; `protocol.py` `Command` | 34-byte command with CRC16 to 192.168.4.1:14550; sent at once on submit, 30 Hz keepalive, a command older than 150 ms becomes a hold; telemetry 38 bytes on 14551 | at once and 30 Hz | | `LinkConfig`, `CommandPump.__init__`, `protocol.py` sizes |
| telemetry in | `link.py` `DroneLink` | attitude history, heading, round trip | 50 Hz | | `link.COMPANION_PERIOD_S` 0.020 s |
| display | `hud.py` `Hud.draw` | on the main thread (`run.py`) | per published result | | `run.py` |

Drawn as separate branches but nested in the code: re-identification runs inside `TargetLock.update`
(`_describe`, `_describe_many`), and the quality gate is applied twice, for track labels in `pipeline.py` and for
every lock decision in `lock.py`. Lines from the lock carry the accent because Simulink colours a line like its source
block.

## 2 Latency budget, `arch_cv_latency`

From the light reaching the camera to the DShot frame carrying the command; terms in time order, each bar starting
where the one above ends (nominal values), a thin line on to the term's upper value. Arithmetic and sources:
`arch_vision.json` latency.terms (`prep_vision.py` `latency()`).

| Term | Nominal ms | Upper ms | Tag | Arithmetic | Source |
|---|---|---|---|---|---|
| exposure | 8.34 | 8.34 | est | half the exposure; exposure taken as one NTSC field, 1000 / 59.94 = 16.68 ms | C04 analogue camera timing |
| analogue video link | 16.68 | 33.37 | est | lines go out as they are read; a woven frame is complete one frame (33.37 ms) after its first line, half a frame on average at mid-height; the radio adds microseconds | `FrontEndConfig` 640 x 480, 30 frames a second |
| USB receiver | 25.0 | 33.37 | est | 640 x 480 x 2 = 614,400 bytes of YUYV sent after the frame is buffered, at USB 2.0's isochronous maximum 3 x 1024 bytes per 125 us = 24.6 MB/s; upper: paced over one frame interval; a receiver that streams lines adds about 1 ms instead | `FrontEndConfig.fpv_fourcc` |
| capture | 0.066 | 0.51 | measured | YUYV to BGR of a 640 x 480 frame with cv2 | `stage_timing.json` microbenchmarks |
| frame health gate | 0.41 | 0.77 | measured | `Timings.health`, 250 frames | all_frames |
| person detector | 7.55 | 11.5 | measured | `Timings.detect` median; upper: the 11.5 ms of `DetectorConfig`'s docstring, above this run's 8.8 ms maximum | all_frames; `config.py` |
| tracker | 0.12 | 0.33 | measured | `Timings.track` | all_frames |
| face stage | 9.50 | 10.87 | measured | `Timings.face` on the 117 frames it ran | all_face_frames |
| lock and identity | 1.43 | 4.39 | measured | `Timings.lock` 0.017 ms plus one re-identification crop 1.41 ms; upper: plus a batch of 3 others, 2.89 ms | all_frames, microbenchmarks |
| target filter and follow law | 0.16 | 0.41 | measured | `Timings.control`; arbiter and `pump.submit` follow on the same thread, untimed | all_frames |
| Wi-Fi, UDP one way | 10.0 | 10.0 | code | `ControlConfig.one_way_default_s`, used until a round trip is measured; the deployment SIL assumes 3 ms with 2 ms of jitter | `config.py`; `sim/deploy_sil/README.md` section 2 |
| companion, 50 Hz pass | 10.0 | 20.0 | code | a command waits 0 to 20 ms for the next pass, which reads every pending packet at its start | `link.COMPANION_PERIOD_S`; `main_companion.cpp` `PERIOD_MS` |
| MSP to Betaflight | 2.22 | 3.22 | code | SET_RAW_RC with 4 channels is 6 + 8 = 14 bytes (the MSP encoder in `msp.cpp`), 14 x 10 / 115200 = 1.22 ms on the wire (`FC.begin(115200)`); then the 500 Hz serial task, 0 to 2 ms | `msp.cpp`, `main_companion.cpp`, `serial_update_rate_hz` |
| Betaflight to the motors | 0.18 | 0.55 | est | half a 4 kHz PID period (8 kHz gyro, `pid_process_denom` 2) plus a DShot300 frame, 16 bits in 53 us; upper: two PID periods | `betaflight_matrix1s.txt` |

| Total | ms |
|---|---|
| light to motor command, nominal | 91.7 |
| every term at its upper value | 137.6 |
| the same with the video chain at the 35 ms of `ControlConfig.video_latency_s` | 76.6 |
| requirement, `docs/se/REQUIREMENTS.md` VIS-03 (open) | 150 |

The upper total adds every term at its upper value at once: a bound. Outside the budget: any RC smoothing Betaflight
applies (not set in the CLI file; a filter lag after the motor command path starts), the aircraft's attitude response
after the command (`ControlConfig.fc_response_s` 0.10 s, which the controller adds to its prediction horizon), Wi-Fi
retransmissions, and the companion pass's own work before its MSP write (shown by the firmware's `work` readout).

## 3 Lock and identity, `arch_cv_lock`

States and moves from `lock.py` (`_update_searching`, `_try_reacquire`, `_update_locked`, `_transfer_step`,
`_update_missing`, `_coast`); the LOCKED rules in the order `_update_locked` applies them; the gate from
`facequality.py`; re-verification from `control.py` `FollowController.update`, `facequality.py`
`reverify_policy`, `ReverifyGovernor` and `pipeline.py` `_update_reverify`. The frame counts of `config.py` reach
the lock as seconds: `identity.py` `IdentityConfig.resolve` divides them by 30.

| Rule | Value | Source |
|---|---|---|
| face match, face veto | 0.36, 0.15 | `FaceConfig.match_thres`, `veto_thres` |
| acquire | 5 readable face reads on one track, spanning at least 4 / 30 = 0.133 s, gaps at most 0.5 s, the face in no other track's box | `LockConfig.lock_frames`; `IdentityConfig.acquire_s`, `max_gap_s` |
| release | 45 / 30 = 1.5 s since the last confirmation | `LockConfig.unlock_frames`; `unlock_s` |
| coast on the prediction | 20 / 30 = 0.667 s, then hold with the identity kept | `coast_frames`; `coast_s` |
| face reads while LOCKED | every 5 / 30 = 0.167 s (every frame otherwise) | `FaceConfig.interval_locked`; `face_interval_s` |
| transfer | another track's face 0.36 or more and 0.08 above the target's, 3 reads over 2 / 30 = 0.067 s, not overlapping, while the target's own face does not confirm | `transfer_min_hits`, `transfer_min_s`, `transfer_margin` |
| face hold | boxes overlap, no own face read this frame, own face confirmed within 0.25 s | `face_hold_s` |
| overlap | IoU 0.05 or more freezes identity | `overlap_iou` |
| body | ReID cosine 0.55 or more and 0.10 above the best other person, after 3 face-confirmed observations | `BodyConfig.reid_match_thres`; `reid_margin`; `PrototypeBank.ready` |
| body prototype | stored only if nobody is within 2 box heights and it scores 0.70 or more against a face prototype; banks of 8 face and 4 body prototypes | `clear_heights`, `body_anchor_thres`, `face_protos`, `body_protos` |
| re-acquire without a face | within 15 s of a loss: body 0.75 or more, 0.10 over the next person, no overlap, 8 frames over 7 / 30 = 0.233 s | `LockConfig.reacquire_*`; `lock.py` `_try_reacquire` |
| face gate | 28 px or more (smaller of width and height), SCRFD score 0.50, sharpness 1.0, yaw 65 deg, pitch 40 deg | `FaceQualityConfig` |
| re-verification | after 12 s with no face confirmation the standoff drops from 3.0 m to 0.85 of the readable range; off when that is under 1.5 m or faces are readable at the standoff; gives up after 8 s; after 1 attempt without a face, none until a face confirms by itself | `ControlConfig.reverify_*`; `ReverifyPolicyConfig` |
| readable range | face-to-body ratio (0.12 until measured) x subject height x focal length / 28 px; 0.12 x 1.82 m x 293.3 px / 28 = 2.29 m, so it closes to 1.94 m | `facequality.FACE_TO_BODY`, `ReadableRange.range_m`; `vision/targets` height; `configs/c04_uncalibrated.yaml` fy |

## 4 Face network trained here, `arch_ml_facenet`

`ml/train_face_embed.py` `Embedder`, built with the classifier width found in the checkpoint (`head.weight` 127 x 128),
loaded strictly from `ml/runs/face_embed.pt`, one forward pass of a zero image of the training size (3 x 62 x 47,
`history.json` dataset.image_shape) recording every layer's output shape; parameters counted per module and checked
against `history.json` model.params (`prep_facenet.py` asserts both).

| Part | Output | Parameters |
|---|---|---|
| block 1: conv 3 to 32, BN, ReLU, conv 32 to 32, BN, ReLU, max pool 2 | 32 x 31 x 23 | 10,272 |
| block 2: same, 32 to 64 | 64 x 15 x 11 | 55,680 |
| block 3: same, 64 to 128 | 128 x 7 x 5 | 221,952 |
| global average pool | 128 x 1 x 1 | 0 |
| linear 128 to 128, then scaled to unit length (`F.normalize` in `embed`) | 128 | 16,512 |
| classifier, training only: linear 128 to 127 | 127 | 16,383 |
| total | | 320,799 (304,416 without the classifier) |

320,799 x 4 bytes = 1,283,196 bytes, the 1.28 MB of the record. The checkpoint file is 1,301,941 bytes: the
parameters plus 902 batch-norm buffer values (running means, variances and 6 counters) and the container.

## 5 Flight models, `arch_ml_flight_models`

Read with the `onnx` package and run once on zeros (CPU, 2 threads) for the output shapes. Parameters are the values
of the initializers that feed Conv, Gemm, MatMul, BatchNormalization and PRelu nodes; stage boundaries are graph
nodes listed in `prep_vision.py` `STAGES` (YOLO11s by its `/model.N/` node names), and every parameter is checked to
fall in exactly one stage.

| | YOLO11s | SCRFD 10G | ArcFace R50 | person re-identification |
|---|---|---|---|---|
| file | `yolo11s_480x640.onnx` | `det_10g_fixed192.onnx` | `w600k_r50.onnx` | `person_reid.onnx` |
| bytes | 38,009,687 | 16,924,866 | 174,383,860 | 106,878,407 |
| input | 1 x 3 x 480 x 640 | 1 x 3 x 192 x 192 | N x 3 x 112 x 112 | N x 3 x 256 x 128 |
| outputs | 1 x 84 x 6300 | 1152, 288, 72 rows of 1 score, 4 box, 10 landmark values (12,800, 3,200, 800 at 640) | 1 x 512 | N x 768 x 1 x 1 |
| parameters | 9,443,760 | 4,225,822 | 43,590,976 | 26,709,952 |
| other float values | 31,506 (head anchor and stride constants, resize scales) | 3 (box scales) | 0 | 0 |
| initializers, nodes | 196, 320 | 125, 158 | 237, 130 | 270, 177 |
| operators | Conv 88, Mul 79, Sigmoid 78, Concat 23, Add 16, Split 11, Reshape 8, MaxPool 3, Transpose 3, MatMul 2, Softmax 2, Resize 2, Slice 2, Sub 2, Div 1 | Conv 58, Relu 36, Add 16, Transpose 9, Reshape 9, Shape 6, Gather 4, Unsqueeze 4, AveragePool 3, Mul 3, Sigmoid 3, Slice 2, Concat 2, Resize 2, MaxPool 1 | Conv 53, BatchNormalization 26, PRelu 25, Add 24, Flatten 1, Gemm 1 | Conv 54, BatchNormalization 54, Relu 49, Add 16, MaxPool 2, GlobalAveragePool 1, Concat 1 |

Stages (parameters, output):
- YOLO11s backbone 5,433,616: P1 896 (32 x 240 x 320), P2 44,336 (128 x 120 x 160), P3 250,464 (256 x 60 x 80),
  P4 935,168 (256 x 30 x 40), P5 with SPPF and C2PSA 4,202,752 (512 x 15 x 20); neck 3,162,208 (top-down to P4
  443,072 and P3 127,328, bottom-up to P4 492,352 and P5 2,099,456), feeding the head 128 x 60 x 80, 256 x 30 x 40 and
  512 x 15 x 20; Detect head 847,936, 4,800 + 1,200 + 300 = 6,300 places, 4 box values (from 4 x 16 bins) and 80 class
  scores each. Module names follow the graph: module 9 holds 3 chained max pools, module 10 the attention MatMuls and
  Softmax.
- SCRFD: stem 22,036 (3 convolutions and a max pool, 56 x 48 x 48, stride 4); residual stages 169,680 (3 blocks,
  56 x 48 x 48), 537,944 (4, 88 x 24 x 24), 286,968 (2, 88 x 12 x 12), 2,456,608 (3, 224 x 6 x 6); neck 220,416
  (56 channels at strides 8, 16, 32); three heads of 177,390 each (3 convolutions of 80 channels, then 2 anchors of
  score, 4 box distances, 5 landmarks per place). The dynamic `det_10g.onnx` and `det_10g_fixed640.onnx` hold the
  same weights, checked value by value.
- ArcFace: stem 1,856 (64 x 112 x 112); stages 226,688 (3 blocks, 64 x 56 x 56), 1,117,568 (4, 128 x 28 x 28),
  16,277,760 (14, 256 x 14 x 14), 13,117,440 (3, 512 x 7 x 7); embedding 12,849,664 (flatten 25,088, fully
  connected to 512, batch norm).
- Re-identification: stem 9,664 (7 x 7 convolution and max pool, 64 x 64 x 32); bottleneck stages 218,624 (3,
  256 x 64 x 32), 1,226,752 (4, 512 x 32 x 16), 7,118,848 (6, 1024 x 16 x 8), 14,987,264 (3, 2048 x 16 x 8, stride 1);
  head 3,148,800 (global average and global max pool concatenated to 4,096, 1 x 1 convolution to 768, batch norm).

## 6 Decision path, `arch_ml_decision`

| Step | What the code does | Source |
|---|---|---|
| head region | width 1.7 box widths (at least 80 px) centred on the box, from 0.08 box heights above its top to 0.42 box heights (at least 60 px) below it; scaled to 192 x 192 | `face.py` `head_roi`, `FaceConfig.roi_size` |
| SCRFD | image placed top-left in a square canvas, (x - 127.5) / 128, RGB; boxes and 5 landmarks over 3 strides, score 0.5, NMS 0.4, boxes under 28 px dropped | `face.py` `_detect` |
| quality gate | as section 3 | `facequality.py` |
| alignment | Umeyama similarity transform of the 5 landmarks onto `ARCFACE_TEMPLATE` (38.29, 51.70), (73.53, 51.50), (56.03, 71.74), (41.55, 92.37), (70.73, 92.20) in a 112 x 112 crop; the figure draws these 5 points, no face | `face.py` `umeyama`, `align_face` |
| scaling | RGB, (x - 127.5) / 127.5, 1 x 3 x 112 x 112 | `face.py` `embed` |
| embedding | ArcFace, 512 values, divided by their length | `face.py` `embed` |
| score | dot product with each enrolled vector of the target, mean of the 3 largest; `vision/targets` holds 16 vectors for the owner and 8 for a second person, 512 values each | `gallery.py` `Identity.similarity`; vector counts |
| decision | 0.36 or more: a confirmation (acquire after 5); under 0.15 on the target's own track: veto; between: no face evidence, the body channel decides, and with overlapping boxes identity freezes; on another track 0.36 or more and 0.08 above the target's for 3 reads: transfer | `lock.py` |

## 7 Findings

1. The budget closes on paper: 91.7 ms nominal and 137.6 ms with every term at its upper value, against 150 ms
   (VIS-03, open). The margin at the upper bound is 12 ms, and the video chain (exposure, analogue scan-out, USB
   receiver) is half the nominal total and entirely estimated. The light-flash test of VIS-03 with the C04 and the
   receiver actually used is the number that decides it.
2. `ControlConfig.video_latency_s` is 35 ms. A receiver that streams lines gives about 26 ms from light to grab, one
   that buffers a whole frame about 50 ms (76 ms upper). If the receiver buffers, the controller's prediction runs
   about 15 ms short; for a person walking across at 1.2 m/s at 3 m that is 0.34 deg of bearing, inside the 1.5 deg
   yaw deadband. Measure it (`run.py --latency` sets it).
3. Detector time disagrees with the record: `DetectorConfig`'s docstring gives YOLO11s 11.5 ms on CoreML; the
   pipeline's own timer measured 7.55 ms median and 8.8 ms maximum over 250 frames here, and the display frames 7.1 to
   7.7 ms. The two YOLO11n figures in the code also disagree (6.7 ms in `config.py`, 4.2 ms in `detect.py` for the fixed
   480 x 640 copy). The record's "11.5 ms per frame" should say how it was timed or be replaced by the pipeline's own
   number.
4. Re-identification is missing from the lock's measured time. In both photo runs the two men's boxes overlap, so the
   0.25 s face hold kept the lock between face reads and the body channel never ran: `Timings.lock` was 0.017 ms. A
   lone target adds one crop per LOCKED frame, 1.41 ms measured (`reid.py` says 1.1 ms); with three others in view, 4.3
   ms.
5. Config values that are not what runs: `DetectorConfig.imgsz` 640 is ignored (the fixed graph's 480 x 640 is used);
   `FaceConfig.det_size` 640 opens and warms a 640 SCRFD session the 192 px head-region path never uses;
   `ControlConfig.reverify_standoff_m` 2.0 m is overwritten by `apply_reverify_policy` whenever the subject's height is
   known (1.94 m for the owner on the nominal C04 lens), and without a height re-verification is switched off. Two docstrings lag the code: `detect.py` still names YOLO11n,
   and `detect_in_rois` still calls SCRFD's graph dynamic.
6. The record's "5 confirmations to acquire" and "45 missed frames to release" are frame counts the code converts to
   seconds at 30 frames a second: release is 1.5 s after the last confirmation whatever the frame rate (about 22 frames at
   15 per second), and acquisition also needs the 5 reads to span 0.133 s with no gap over 0.5 s. Suggested wording:
   "release after 1.5 s (45 frames at 30 fps)".
7. The readable-range prior is optimistic until the first face is measured. `FACE_TO_BODY` = 0.12 is documented as face
   box height over body height, but the gate and `ReadableRange.observe` use the smaller of width and height. In the
   four SCRFD face boxes of the display frames (`cv_hud.json`) width over height is 0.74 to 0.83 (mean 0.79). With that
   ratio the owner's readable range on the nominal C04 lens is 1.80 m, not 2.29 m, and the first close-in stops at 1.94
   m where the face would be about 26 px wide, under the 28 px gate; the width-based target would be 1.53 m, just above
   the 1.5 m floor. The measured ratio replaces the prior after the first face read (`alpha` 0.1).
8. Processing fits inside one frame: the slowest frame of the runs took 19.2 ms (`Timings.total`) and the sum of the
   stages' upper values in the budget is 28.3 ms, both under the 33.4 ms frame period, so the newest-frame capture never has to drop a
   frame for processing and the capture wait is zero.
9. Model files: YOLO11s's 9,443,760 parameters are convolution weights with batch norm already folded in, plus 31,506
   constant float values in the detection head; SCRFD's three copies hold identical weights; ArcFace keeps its 26
   batch-norm layers and spends 12.8 M of its 43.6 M parameters (29 %) on the final fully connected layer; the
   re-identification graph keeps stride 1 in its last stage (16 x 8, as stage 3) and pools average and maximum before
   its 768-value projection.
10. Consistent with the record: match 0.36, veto 0.15, the 28 px face floor, 5 reads to acquire and 1.5 s to release
    (`config.py`); detector 7 to 8 ms and face stage 8 to 10 ms (this run: 7.55 ms, and 7.66 to 9.57 ms medians by
    scene, 10.9 ms maximum); 320,799 parameters and 1.28 MB for the trained network.

## 8 Captions

| Figure | Caption |
|---|---|
| `arch_cv_pipeline` | Ground station dataflow from one USB video frame to one UDP command, one block per module of `vision/pursuit` with its model, input size, rate and time measured on the laptop, the face and body identity branches feeding the lock, and the display, telemetry and pilot as side connections. |
| `arch_cv_latency` | Latency budget from light at the camera to the motor command: each term in time order with its nominal and upper value, marked measured, set in code or estimated, against the 150 ms requirement. |
| `arch_cv_lock` | Target lock states and moves, the rules applied to every LOCKED frame in order, the face quality gate and the re-verification approach, with every threshold as the code sets it. |
| `arch_ml_facenet` | The face-embedding network trained for comparison: every layer with its output shape and parameter count, feature maps to scale, the unit-length 128-value embedding used for decisions and the 127-person classifier used only in training (320,799 parameters, 1.28 MB). |
| `arch_ml_flight_models` | The four networks the ground station runs, read from their ONNX files: input, stages with output shapes and parameter shares, outputs, parameters, file size and operator counts. |
| `arch_ml_decision` | From a tracked person to a face decision: head region, SCRFD landmarks, quality gate, alignment to the 112 x 112 template, scaling, ArcFace, cosine against the enrolled vectors (mean of the top 3), the veto and match thresholds and what each zone does to the lock. |
