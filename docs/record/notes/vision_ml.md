# Face identity and the vision display: figures and numbers

Charts: `docs/record/fig/ml_*.pdf` and `.png` (MATLAB R2026a, `tools/figures/record/ml_*.m`, all at once with
`run_ml.m`). Display frames: `docs/record/fig/cv_hud_*.png` (`tools/figures/record/cv_frames.py`). Data:
`tools/figures/record/prep_ml.py` (run with `ml/.venv`) and `prep_degradation.py` (run with `vision/.venv`) write
`docs/record/fig/data/ml_*.csv`; the JSON beside each chart names the source file and key of every number drawn.
Every face number is measured on photographs. Nothing here is flight data and no part of the vision stack has flown.

## 0 Identity on the device (decisions of 22 November 2026)

Sections 1 to 6 are the laptop's face stage (SCRFD and ArcFace R50 on webcam photographs). In the onboard build faces
are read on the MaixCAM from full-resolution crops of the target's head, about 75 px wide at the 3 m standoff (calc,
f about 1499 px), against about 15 px on the C04: identity can be checked at the follow distance instead of at a
1 m handshake, and in-flight re-verification is off on the device. None of the numbers of sections 3.2 to 3.5 carries
over: the device's face model is another network on another scale.

Thresholds. `configs/maixcam_device.yaml` carries the laptop's numbers (match 0.36, veto 0.15, 28 px floor, body 0.55)
only as placeholders, each marked "set by VIS-001 on the device", with `faces.thresholds_validated: false`; while it
is false the onboard app never sets ARMED. The laptop path keeps 0.36 and 0.15.

VIS-001 on the device (`vision/maixcam/far_eval.py`, scoring in `vision/pursuit/fareval.py`):

1. Enrol through the aircraft's camera (`maixcam/enroll.py`) in two sessions or more, in different light: one person in
   view, one readable face in the head crop, every sample's leave-one-out score at the threshold or above, a consent
   line first.
2. Embed the impostor set on the device with the flight app's own face stage and quality gate; score every impostor
   against each enrolled person's own device gallery with the gallery statistic (mean of the top 3).
3. Report per person and per group, counting distinct impostor people, not images: with no false accept the 95 % bound
   is 3 / people (review item 50, IDML-04). The laptop run's "0 in 24,110 faces" is 24,110 images of fewer people.
4. Pass (FRONTIER step 12): 0 false accepts at the chosen threshold; the owner accepted on 90 of 100 frames or more at
   3.0 m (VIS-01 moved from 2.0 to 3.0 m); the two-person card below with 0 wrong acquisitions and the lock on the
   owner for 95 % of frames or more.

Body re-identification. The body descriptor may sustain a lock between face reads (a margin over the next person,
frozen while boxes overlap) but may not re-acquire one after a total loss: `lock.reacquire_enabled` is false by
default on both hosts until a same-person and different-person distribution exists for it, counted over people and
sessions (review item 9: AA-03, PCP-03, IDML-02). For 3 s after the target's own face confirms, on the same unbroken
track with nobody near, the bank learns the turning and stepping-back views as face-anchored prototypes, and no
prototype is ever taken from a box that touches the top or bottom of the frame.

Binding and transfers (review item 46, IDML-03). On the device a lock is bound only with the aircraft on the floor and
Betaflight disarmed, one person in view, five face reads, and then that person raising both hands for about 1 s (a
stranger the face stage wrongly matched would not); a candidate not accepted in 5 s is dropped. While armed no
identity moves between tracks: a swap is vetoed, coasts, releases and ends in the failsafe hold and landing. A veto
stops steering at once and stays on that track until the target's face confirms on it again (review item 47).

Two-person test card (review item 77, IDML-11), bench first with the aircraft on its block, then in flight with the
second person outside 3 m: 20 crossings at walking pace within 1 m, 10 of them in the target's top colour, face-on
and from behind; 10 exits of 2 to 5 s; 5 runs with a volunteer of the target's own group. Close approaches and
close-range look-alikes on the bench only. Pass: no frame commanding toward the wrong person (LOCKED, or COASTING with
commanding true), labelled from the recording. Consented recordings become the replay regression set.

Privacy (review items 19, 35, 36: RP-02, RP-03, RP-05, IDML-09, IDML-10, UX-10). Faces are only ever compared 1:1
with the selected target; with no target nothing is named, and the laptop display shows other people as "#id". The
device reads faces of the target or the one binding candidate only. Nobody is enrolled without a consent line
(reference, scope, adult, expiry) in the gallery's `consent_log.csv`; galleries load only people with a line in force
wherever the system can fly; `--photos` on the laptop is for the operator's own pictures; removal deletes the session
files too and is logged. Video is recorded only with the session's consent record (everyone present told and agreed,
named purpose), stays on the card, is deleted after 30 days unless cleared, and is shown only through
`tools/render_flight.py`, which blurs every face but the target's. Matching uses only the vector domains a
false-accept run evaluated (`Gallery.match_domains`: webcam and photo on the laptop, maixcam on the device; review
item 49, IDML-08).

## 1 Data and split

| Item | Value | Source |
|---|---|---|
| Photographs | Labeled Faces in the Wild, people with at least 10 photos: 4,324 photos of 158 people, 62 x 47 px colour, pixel values 0 to 1 | `ml/runs/history.json` dataset; `prep_ml.py` scale_check |
| Split | by person: 127 training people (3,720 photos), 31 test people (604 photos); nobody is on both sides | `history.json` dataset |
| Validation | 15 % of the training photos held back: 558 photos of the same 127 people; 3,162 photos update the weights | `ml/train_face_embed.py` train() |
| Test pairs | 3,000: 1,500 same-person and 1,500 different-person, all among the 31 test people | `ml/runs/eval.npz` te_labels |

## 2 Training set-up

| Item | Value | Source |
|---|---|---|
| Model | 3 convolution blocks with batch norm, average pool, 128-value embedding scaled to unit length; 320,799 parameters, 1.28 MB | `history.json` model |
| Objective | classifier over the 127 training people, cross-entropy with label smoothing 0.1; the 128 values before the classifier are the face embedding | `history.json` training |
| Optimiser | AdamW, learning rate 0.003 falling to 0 on a cosine over 40 epochs, batch 128, weight decay 0.0001, random horizontal flip, seed 0, 69.1 s on Apple MPS | `history.json` training, `train_face_embed.py` |
| Decision | cosine similarity of two embeddings against a threshold; 0.295 is the best point of a 401-step sweep, chosen on the test pairs themselves, so its 78.0 % is slightly optimistic | `train_face_embed.py` verify_metrics, `history.json` |
| Flight face stage | SCRFD detector, pretrained ArcFace w600k_r50 (174 MB), mean of the top 3 similarities against the enrolled vectors; match 0.36, veto 0.15 (unchanged) | `vision/pursuit/config.py` FaceConfig |

Fixed on 2026-11-21: `train_face_embed.py` divided the photos by 255 although sklearn already returns them from 0 to 1,
so an earlier run trained on pixel values of at most 0.004; the second division is removed and every number in this
note comes from the run trained after the fix (the earlier run is kept in `ml/runs_before_fix`).

## 3 Results

### 3.1 Training (`ml_training_curves`)

Validation tracks training: the loss falls from 4.48 to 2.14 on the held-back photos and from 4.65 to 2.17 on the
training photos, and identity accuracy over the 127 people ends at 0.554 against 0.671 (`history.json`). The
largest gap, validation loss 0.58 over training loss, is a single epoch (12).

### 3.2 Decisions at the operating threshold (`ml_confusion`, `ml_roc_det`)

| | Trained here | Pretrained ArcFace | Flight face stage |
|---|---|---|---|
| Pairs | 1,500 same + 1,500 different, 31 people | the same 3,000 pairs | 148 same + 230 different, enrolled gallery and test-image faces |
| AUC | 0.851 | 0.989 | 1.000, no overlap |
| Equal error rate | 0.222 at 0.304 | 0.037 at 0.153 | 0 |
| Threshold | 0.295 | 0.36 | 0.36 |
| Same person: accepted / rejected | 1,184 / 316 | 1,135 / 365 | 148 / 0 |
| Different people: accepted / rejected | 344 / 1,156 | 0 / 1,500 | 0 / 230 |
| False accepts | 22.9 % | 0 of 1,500 | 0 of 230 |
| False rejects | 21.1 % | 24.3 % | 0 of 148 |
| Pairs correct | 78.0 % | 87.8 % (96.7 % at its own best threshold, 0.175) | 100 % |
| Source | `history.json` verification.held_out; `eval.npz` te_scores | `vision/models/buffalo_l/w600k_r50.onnx` on the rebuilt pairs, `prep_ml.py` | `docs/media/verification_roc.csv`, rates at 0.36 x n_same and n_different |

ArcFace gets the same unaligned 62 x 47 crops as the trained model, which understates it. The held-out pairs were
not saved, only their scores: `prep_ml.py` rebuilds them by replaying the training script's random draws and checks
that the trained model reproduces `eval.npz` (largest difference 5.0e-6).

Gallery pairs (`verification_roc.csv` meta, vector counts from `vision/targets`): 148 same-person = 120 from the
owner's 16 vectors + 28 from the second enrolled person's 8; 230 different-person = 128 between the two enrolled
people + 96 between the 4 faces in `vision/tests/data` and the 24 enrolled vectors + 6 among those 4 faces. These
are single image pairs; the flight code scores the mean of the top 3 instead.

### 3.3 Threshold sweep, ArcFace (`ml_threshold`)

| Threshold | Gallery: false accepts / false rejects | Public pairs: false accepts / false rejects | Source |
|---|---|---|---|
| veto 0.15 | 0 / 0 | 3.9 % / 3.3 % | `verification_roc.csv`; `prep_ml.py` |
| match 0.36 | 0 / 0 | 0 / 24.3 % | same |
| Score ranges | different people at most 0.127, same person at least 0.455 (histogram bins) | different people at most 0.278 | same |

At the veto, a "false accept" is a different-person pair at or above 0.15 that the veto would not catch, and a
"false reject" is a same-person pair under 0.15 that the veto would count against the right person.

### 3.4 Identity split against image split, trained model (`ml_split`)

| Pairs drawn from | People | Photos | AUC | Pairs correct (threshold) | Source |
|---|---|---|---|---|---|
| people it never saw | 31 | 604 | 0.851 | 78.0 % (0.295) | `history.json` held_out |
| new photos of the training people | 117 | 558 | 0.910 | 85.7 % (0.390) | `ml/runs/face_embed.pt` on pairs among the validation photos, seed 1, `prep_ml.py` |
| photos of the training people, 85 % used in training | 127 | 3,720 | 0.976 | 92.4 % (0.520) | `history.json` seen_in_training |

### 3.5 False accepts, VIS-001 of 2026-08-17 (`ml_far`)

| Evidence | Comparisons | False accepts at 0.36 | 95 % upper bound, Clopper-Pearson | Rule of three, 3/n | Source |
|---|---|---|---|---|---|
| enrolled gallery pairs | 230 | 0 | 1.29e-2 (1 in 77) | 1.30e-2 | `verification_roc.csv` |
| LFW faces | 13,185 | 0 | 2.27e-4 (1 in 4,400) | 2.28e-4 | VIS-001 report, table |
| FairFace faces | 10,925 | 0 | 2.74e-4 (1 in 3,650) | 2.75e-4 | VIS-001 report, table |
| both sets | 24,110 | 0 | 1.24e-4 (1 in 8,050) | 1.24e-4 | `vision/tools/far_eval.py` docstring, VIS-001 report |

The bound is one-sided, exact for zero events: 1 - 0.05^(1/n). Highest impostor score 0.274, lowest genuine
(leave-one-out) 0.561, 0.086 under and 0.20 over the match threshold (VIS-001 report, impostor figure). The report is
`~/Documents/pursuit_vision_report/main_public.tex`, outside the repository.

### 3.6 Ablations (`ml_ablations`, from `ml/runs/ablations.json`; 25 epochs, seed 0, one run per point)

| Training photos | 570 | 1,111 | 1,866 | 2,789 | 3,720 |
|---|---|---|---|---|---|
| Pairs correct | 55.3 % | 64.4 % | 69.3 % | 70.2 % | 74.3 % |
| AUC | 0.574 | 0.696 | 0.759 | 0.770 | 0.815 |

| Embedding width | 16 | 32 | 64 | 128 | 256 |
|---|---|---|---|---|---|
| Pairs correct | 75.1 % | 75.0 % | 75.9 % | 74.3 % | 75.3 % |
| AUC | 0.835 | 0.825 | 0.828 | 0.815 | 0.819 |
| Model size | 1.17 MB | 1.18 MB | 1.22 MB | 1.28 MB | 1.41 MB |

The 40-epoch run of sections 1 to 3 reaches 78.0 % at 3,720 photos and 128 values (`history.json`).

### 3.7 Degradation, one photo (`ml_degradation`)

`prep_degradation.py` reruns `vision/tools/degradation_sweep.py`: `vision/tests/data/zidane.jpg` degraded as the
earlier OV2640 JPEG stream would degrade it, scored against the same face in the clean photo.

| Degradation | Score against the clean face | Lowest |
|---|---|---|
| stream width 1280 to 640 px | 0.879 to 0.724 | at 320 px the face is lost and only the other man's face is found (0.011); at 160 px no face |
| JPEG quality 30 to 5 | 0.817 to 0.520 | 0.520 at 5 |
| motion blur 0 to 15 px | 0.759 to 0.513 | 0.513 at 15 px |
| rolling-shutter shear 0 to 32 px | 0.755 to 0.698 | 0.698 at 32 px |
| exposure gain 0.35 to 2.2 | 0.738 to 0.535 | 0.535 at 0.35 |
| combined cases | 0.757 (SVGA calm) to 0.453 (QVGA moving) | 0.453 |

## 4 Display frames (`cv_hud_searching.png`, `cv_hud_locked.png`, `cv_hud_coasting.png`)

Drawn by the ground station's own code (`vision/pursuit/pipeline.py` and `hud.py`) at 640 x 480, the analog
camera's frame size, paced at 30 frames per second. Frame details are in `docs/record/fig/cv_hud.json`.

| Frame | Input | What it shows |
|---|---|---|
| SEARCHING, frame 12 | `bus.jpg`, 4:3 crop | four people tracked as #1 to #4, all UNKNOWN; two faces boxed; target SUBJECT not in view, so no command |
| LOCKED, frame 25 | `zidane.jpg`, 4:3 crop | SUBJECT locked on his face, score 0.85; the other man #2 UNKNOWN; both faces boxed; pitch -10.1 deg, backing off because he fills the frame |
| COASTING, frame 28 | same photo, his detection removed on frames 26 to 29 | thin predicted box, source PREDICTED, 3 frames missed, pitch easing to -6.0 deg; locked again on frame 30 |

Limits: the target was enrolled for the run from the mirror image of the same photo, so 0.85 is the face against its
mirror and not an accuracy figure; COASTING is forced by removing one detection; no aircraft and no link (OFFLINE:
TEST MODE). Timings on the display are real: detector 7 to 8 ms, face stage 8 to 10 ms, 16 to 18 ms in total. The
HUD screenshots in `vision/docs` (2026-08-05) are not used: they show an older display and a placeholder target name.

## 5 Findings

1. Pretrained ArcFace is the right choice for flight: on the same 3,000 pairs of unseen people it scores AUC 0.989
   against 0.851 for the 1.28 MB model trained here (`prep_ml.py`, `history.json`).
2. Splitting by photo instead of by person flatters the model: 85.7 % on new photos of known people and 92.4 % on
   photos it trained on, against 78.0 % on new people (`history.json`, `prep_ml.py`).
3. At 0.36, ArcFace accepted none of 1,500 different-person public pairs and rejected 24.3 % of same-person pairs on
   unaligned crops. The closest stranger scored 0.278 there and 0.274 in VIS-001, so 0.36 keeps about 0.08 of margin.
   On the gallery no pair scored between 0.127 and 0.455, and both thresholds sit in that empty band
   (`prep_ml.py`, VIS-001 report, `verification_roc.csv`).
4. VIS-001 saw no false accept in 24,110 faces. The 95 % upper bound is 1.24e-4 per comparison, a bound and not a
   measured rate. At the bound, a 10-minute flight past three bystanders, about 9,000 comparisons (`far_eval.py`),
   could see one single-frame false accept with probability up to 67 %: 1 - (1 - 1.24e-4)^9000. The 5-confirmation
   acquisition is what stops a wrong lock, and it only helps while errors are independent between frames (VIS-001
   report, threats to validity).
5. VIS-001 scored against the 8 vectors enrolled at the time. `vision/targets` now holds 16 for the owner (a second
   session dated 2026-08-19), and VIS-001 has not been rerun on them.
6. `ml/runs/arcface.json` (AUC 0.987) was scored on a different draw: `plot_training.py` rebuilds its pairs without
   replaying the 40 epochs of shuffles and flips, so none of its 3,000 pairs is a test pair. On the true pairs
   ArcFace scores 0.989 (`prep_ml.py`). The conclusion stands; `docs/media/verification_bench.png` shows the other draw.
7. More photos per person still help: accuracy rose by 4.1 points over the last 931 photos (70.2 to 74.3 %).
   Embedding width shows no trend between 16 and 256 values (74.3 to 75.9 %, one run each), so 16 values would do
   (`ablations.json`).
8. On one photo, every degraded frame in which the face was found still scored at least 0.453, above 0.36. The face
   was lost at 160 x 120 and in the plain 320 x 240 frame, yet found (0.453) in the 320 x 240 frame with blur and
   shear: that size is at the detector's limit (`prep_degradation.py`). The sweep models the old OV2640 JPEG stream,
   not the C04 analog camera.
9. Face range on the C04 is not 2.4 m. VIS-001 found face detection at 100 % down to 40 px face width and 25 to
   37 % at 28 px, and turned that into about 2.4 m with the OV2640 at SVGA (627.9 px focal length, 0.15 m face).
   With the C04's nominal lens (293.3 px at 640 x 480, uncalibrated, `vision/configs/c04_uncalibrated.yaml`) the
   same face is 40 px at 1.10 m, 28 px at 1.57 m and 22 px at 2.0 m, under the 28 px floor
   (`FaceConfig.min_face_px`). Arithmetic from a nominal lens: calibrate the camera and measure before relying on a
   face read at 2 m (`docs/se/REQUIREMENTS.md` VIS-01 is open for the C04).
10. While the lock is acquiring, the display shows no box on the person being acquired: the pipeline marks the
    candidate track as the target before the lock has a box (`pipeline.py`, `lock.track.is_target = True`), and
    `hud.py` skips target tracks in its track loop. Seen while making the display frames; display only, the command
    is not affected.

## 6 Figures

| File | Shows |
|---|---|
| `ml_training_curves` | loss and identity accuracy per epoch, training against validation |
| `ml_confusion` | the three 2 x 2 decision tables of section 3.2, counts and row shares |
| `ml_roc_det` | ROC and DET (log axes) of the trained model and ArcFace on the same pairs, with AUC, equal error and operating points |
| `ml_split` | identity split against image split |
| `ml_threshold` | false accepts and false rejects against the threshold, veto 0.15 and match 0.36 marked |
| `ml_far` | VIS-001 impostor scores and the 95 % upper bounds |
| `ml_ablations` | data scaling and embedding width |
| `ml_degradation` | the degradation sweep on one photo |
| `cv_hud_searching`, `cv_hud_locked`, `cv_hud_coasting` | the ground station display in its three lock states |
