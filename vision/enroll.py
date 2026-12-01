#!/usr/bin/env python3
"""Enrol the person the drone should follow.

    python enroll.py --name alex                  # from the webcam, guided
    python enroll.py --name alex --source fpv:1   # ADD analog-FPV samples
    python enroll.py --name alex --photos a.jpg b.jpg
    python enroll.py --list
    python enroll.py --remove alex

Several samples per person, not one. A single frame captures one pose under one
light, and the drone will see neither again: it will see the subject in
profile, backlit, from above, at fifteen metres. Ten samples across a few
angles roughly halves the miss rate for a few seconds of extra work.

The webcam flow asks for specific poses rather than just grabbing ten frames,
because ten frames of someone sitting perfectly still is one sample recorded
ten times.

`--source fpv:N` (added 2026-11-18, review H4) captures
through the 5.8 GHz analog receiver at capture index N, i.e. through the
drone's own camera, lens and radio. Those vectors live in the domain the
lock actually sees in flight. They are APPENDED to the identity, tagged
domain "fpv"; the webcam vectors are never replaced. Each new vector must
still look like the enrolled person (not below the veto threshold against
the existing vectors) and must not match anyone else enrolled.
"""
from __future__ import annotations

import argparse
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pursuit.config import Config                              # noqa: E402
from pursuit.face import FaceAnalyzer                           # noqa: E402
from pursuit.facequality import FaceQualityConfig, quality_of   # noqa: E402
from pursuit import consent
from pursuit.gallery import Gallery                             # noqa: E402
from pursuit.status_light import parse_colour                   # noqa: E402

POSES = [
    "look straight at the camera",
    "turn your head slightly LEFT",
    "turn your head slightly RIGHT",
    "tilt your chin DOWN a little",
    "tilt your chin UP a little",
    "step BACK so you are smaller in frame",
    "straight on again, different expression",
    "step slightly to one side",
]

FONT = cv2.FONT_HERSHEY_SIMPLEX


def _largest(faces):
    return max(faces, key=lambda f: f.w * f.h) if faces else None


def _banner(img, lines, colour=(255, 255, 255)):
    h, w = img.shape[:2]
    box = 26 * len(lines) + 16
    overlay = img.copy()
    cv2.rectangle(overlay, (0, h - box), (w, h), (24, 22, 20), -1)
    cv2.addWeighted(overlay, 0.65, img, 0.35, 0, img)
    for i, line in enumerate(lines):
        y = h - box + 28 + i * 26
        cv2.putText(img, line, (16, y), FONT, 0.6, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(img, line, (16, y), FONT, 0.6, colour, 1, cv2.LINE_AA)


def parse_source(source: str | None, cfg: Config):
    """(capture index, domain tag, mirror) for --source.

    None -> the configured webcam (mirrored as configured, domain "webcam").
    "fpv:N" -> analog receiver at index N, never mirrored (it is the
    aircraft's view), domain "fpv". "N" -> another webcam index.
    """
    if source is None:
        return cfg.source.camera, "webcam", cfg.source.flip
    if source.startswith("fpv:") and source[4:].isdigit():
        return int(source[4:]), "fpv", False
    if source.isdigit():
        return int(source), "webcam", cfg.source.flip
    raise ValueError(f"--source wants fpv:N or a camera index, got {source!r}")


def capture_domain(photos: bool, source_domain: str) -> str:
    """Domain tag for new vectors. Still photos are their own domain whatever
    --source says: tagging them "fpv" would claim they came through the
    aircraft's camera and radio."""
    return "photo" if photos else source_domain


def replace_prompt(ident) -> str:
    """What a re-enrolment will replace and what it keeps."""
    fpv = ident.domains.count("fpv")
    other = len(ident) - fpv
    keep = []
    if fpv:
        keep.append(f"{fpv} fpv samples")
    if ident.height_m:
        keep.append(f"height {ident.height_m:.2f} m")
    if getattr(ident, "light_rgb", None) is not None:
        keep.append("light colour")
    msg = f"'{ident.name}' already has {other} webcam/photo samples"
    if keep:
        msg += f"; kept unless given again: {', '.join(keep)}"
    return msg + "."


def vet_vectors(vectors: np.ndarray, gallery: Gallery, name: str,
                cfg: Config) -> np.ndarray:
    """Drop vectors that are not plausibly `name`, before they are stored.

    Appending is the risky direction: a stranger's vector added to the
    gallery would make the lock confirm the stranger later. A vector is
    refused if it scores below the veto threshold against the person's
    existing samples, or at/above the match threshold against anyone else.
    """
    keep = []
    for i, v in enumerate(vectors):
        if name in gallery:
            own = gallery.identities[name].similarity(v)
            if own < cfg.face.veto_thres:
                print(f"  drop  sample {i + 1}: does not look like "
                      f"{name} ({own:.2f})")
                continue
        other = [(n, gallery.identities[n].similarity(v))
                 for n in gallery.names() if n != name]
        hit = [(n, s) for n, s in other if s >= cfg.face.match_thres]
        if hit:
            print(f"  drop  sample {i + 1}: matches {hit[0][0]} "
                  f"({hit[0][1]:.2f})")
            continue
        keep.append(v)
    return np.stack(keep) if keep else np.zeros((0, vectors.shape[1]),
                                                dtype=np.float32)


def enroll_webcam(analyzer: FaceAnalyzer, cfg: Config,
                  samples: int, device: int | None = None,
                  mirror: bool | None = None,
                  label: str = "camera") -> np.ndarray | None:
    device = cfg.source.camera if device is None else device
    mirror = cfg.source.flip if mirror is None else mirror
    cap = cv2.VideoCapture(device)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, cfg.source.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg.source.height)
    if not cap.isOpened():
        print(f"could not open the {label} (index {device})")
        return None
    gate = FaceQualityConfig(min_px=cfg.face.min_face_px * 2)

    vectors: list[np.ndarray] = []
    print("\n  SPACE captures   BACKSPACE undoes   q aborts\n")

    try:
        while len(vectors) < samples:
            ok, frame = cap.read()
            if not ok:
                break
            if mirror:
                frame = cv2.flip(frame, 1)

            faces = analyzer.detect(frame)
            face = _largest(faces)
            view = frame.copy()

            if face is not None:
                x1, y1, x2, y2 = (int(v) for v in face.xyxy)
                big = min(face.w, face.h) >= cfg.face.min_face_px * 2
                colour = (90, 230, 120) if big else (60, 190, 250)
                cv2.rectangle(view, (x1, y1), (x2, y2), colour, 2)
                for (px, py) in face.kps.astype(int):
                    cv2.circle(view, (px, py), 2, colour, -1)

            pose = POSES[len(vectors) % len(POSES)]
            lines = [f"[{len(vectors)}/{samples}]  {pose}"]
            if face is None:
                lines.append("no face detected")
                colour = (70, 70, 245)
            elif min(face.w, face.h) < cfg.face.min_face_px * 2:
                lines.append("move closer: face is small")
                colour = (60, 190, 250)
            else:
                lines.append("SPACE to capture")
                colour = (90, 230, 120)
            _banner(view, lines, colour)

            cv2.imshow("enroll", view)
            key = cv2.waitKey(1) & 0xFF

            if key == ord("q") or key == 27:
                print("aborted")
                return None
            if key == 8 and vectors:                    # backspace
                vectors.pop()
                print(f"  removed: {len(vectors)} left")
            if key == 32 and face is not None:
                if min(face.w, face.h) < cfg.face.min_face_px * 2:
                    print("  too small, move closer")
                    continue
                # One person per capture (IDML-09): a second face near the
                # camera would put a stranger's vector in this gallery.
                big = [f for f in faces
                       if min(f.w, f.h) >= cfg.face.min_face_px]
                if len(big) > 1:
                    print("  two faces in view: only the person enrolling")
                    continue
                q = quality_of(frame, face, gate)
                if not q.ok:
                    print(f"  unreadable ({q.reason}), try again")
                    continue
                vectors.append(analyzer.embed(frame, face).copy())
                print(f"  captured {len(vectors)}/{samples}  ({pose})")
    finally:
        cap.release()
        cv2.destroyAllWindows()

    return np.stack(vectors) if vectors else None


def enroll_photos(analyzer: FaceAnalyzer, cfg: Config,
                  paths: list[str]) -> np.ndarray | None:
    vectors: list[np.ndarray] = []
    for path in paths:
        img = cv2.imread(path)
        if img is None:
            print(f"  skip  {path}: unreadable")
            continue
        faces = analyzer.detect(img)
        face = _largest(faces)
        if face is None:
            print(f"  skip  {os.path.basename(path)}: no face found")
            continue
        if sum(1 for f in faces if min(f.w, f.h) >= cfg.face.min_face_px) > 1:
            print(f"  skip  {os.path.basename(path)}: more than one face")
            continue
        if min(face.w, face.h) < cfg.face.min_face_px:
            print(f"  skip  {os.path.basename(path)}: face too small "
                  f"({min(face.w, face.h):.0f}px)")
            continue
        vectors.append(analyzer.embed(img, face).copy())
        print(f"  ok    {os.path.basename(path)}  "
              f"face {face.w:.0f}x{face.h:.0f}px")
    return np.stack(vectors) if vectors else None


def report_quality(vectors: np.ndarray) -> None:
    """Mutual similarity across the captured samples.

    All-identical vectors mean the same pose was captured repeatedly, which
    gives a gallery that only recognises the subject when they stand exactly as
    they did during enrolment. Spread is the point.
    """
    if len(vectors) < 2:
        return
    sims = vectors @ vectors.T
    off = sims[~np.eye(len(vectors), dtype=bool)]
    lo, mean = float(off.min()), float(off.mean())
    print(f"\n  sample spread: mean {mean:.3f}, min {lo:.3f}")
    if mean > 0.92:
        print("  NOTE: samples are nearly identical: recapture with more "
              "varied angles, or the lock will only work head-on.")
    elif lo < 0.25:
        print("  NOTE: one sample looks unlike the rest. If someone else "
              "was in frame, re-enrol: a wrong vector here follows the "
              "wrong person later.")
    else:
        print("  good spread")


def main() -> int:
    ap = argparse.ArgumentParser(description="Enrol a follow target")
    ap.add_argument("--name", help="identity to create")
    ap.add_argument("--photos", nargs="+",
                    help="enrol from image files: only of yourself, with "
                         "--self (review item 35)")
    ap.add_argument("--self", dest="self_photos", action="store_true",
                    help="the --photos are of the operator running this")
    ap.add_argument("--consent-ref", metavar="REF",
                    help="reference of the person's written consent "
                         "(required to enrol)")
    ap.add_argument("--scope", default="enrol+follow",
                    help="what they agreed to, + separated, from "
                         "enrol, follow, record, publish")
    ap.add_argument("--expires", metavar="YYYY-MM-DD",
                    help="end of the consent (default 90 days)")
    ap.add_argument("--log-consent", metavar="NAME",
                    help="record consent for an identity already enrolled")
    ap.add_argument("--source", metavar="fpv:N",
                    help="capture from the analog FPV receiver at index N "
                         "(or a plain camera index). fpv samples are ADDED "
                         "to the identity, tagged 'fpv'; webcam samples are "
                         "never replaced.")
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--height", type=float, metavar="METRES",
                    help="subject's height, e.g. 1.75. Lets the drone hold a "
                         "real follow distance in metres instead of a "
                         "fraction of frame height.")
    ap.add_argument("--colour", metavar="COLOUR",
                    help="status-light colour shown while the drone is locked "
                         "on this person: a name (cyan, green, blue, magenta, "
                         "purple, teal, lime, pink) or #RRGGBB; red, amber and "
                         "white are reserved. Default cyan. With --name of an "
                         "enrolled person and no --photos/--source, only the "
                         "colour is changed.")
    ap.add_argument("--list", action="store_true", help="list enrolled people")
    ap.add_argument("--remove", metavar="NAME", help="delete an identity")
    ap.add_argument("--config", help="YAML config override")
    args = ap.parse_args()

    cfg = Config.load(args.config)
    gallery = Gallery(cfg.gallery)
    gallery.load_all()

    if args.list:
        if not len(gallery):
            print("no identities enrolled")
            return 0
        print(f"{len(gallery)} enrolled in {cfg.gallery}:")
        for name in gallery.names():
            ident = gallery.identities[name]
            tags = {d: ident.domains.count(d) for d in sorted(set(ident.domains))}
            per = ", ".join(f"{n} {d}" for d, n in tags.items())
            rgb = "#%02X%02X%02X" % ident.colour
            print(f"  {name:20} {len(ident)} samples ({per}), light {rgb}")
        return 0

    if args.remove:
        path = gallery.path_for(args.remove)
        if not os.path.exists(path):
            print(f"'{args.remove}' is not enrolled")
            return 1
        os.remove(path)
        # Withdrawal leaves no copy behind (review item 35): the session
        # files of this person go too, and the removal is logged.
        sess = os.path.join(gallery.directory, "sessions")
        stem = os.path.basename(path)[:-4]
        if os.path.isdir(sess):
            for fn in sorted(os.listdir(sess)):
                if fn.startswith(stem) and fn.endswith(".npz"):
                    os.remove(os.path.join(sess, fn))
                    print(f"removed sessions/{fn}")
        consent.log_event(gallery.directory, args.remove, "remove")
        print(f"removed {args.remove} (logged in {consent.LOG_NAME})")
        return 0

    def expiry() -> str:
        if args.expires:
            return args.expires
        import datetime as _dt
        return (_dt.date.today() + _dt.timedelta(days=90)).isoformat()

    def confirm_consent(name: str) -> bool:
        reply = input(f"{name} has agreed in writing (ref {args.consent_ref}) "
                      f"to be enrolled and followed by the aircraft, and is "
                      f"an adult [y/N] ").strip().lower()
        return reply == "y"

    if args.log_consent:
        if not args.consent_ref:
            ap.error("--log-consent needs --consent-ref")
        if not confirm_consent(args.log_consent):
            print("cancelled")
            return 1
        path = consent.log_event(gallery.directory, args.log_consent, "renew",
                                 args.consent_ref, args.scope, True, expiry())
        print(f"consent recorded for {args.log_consent} -> {path}")
        return 0

    if not args.name:
        ap.error("--name is required (or use --list / --remove)")
    if args.photos and not args.self_photos:
        ap.error("--photos enrols only the operator's own pictures: add "
                 "--self (anyone else enrols in front of the camera)")
    needs_consent = not (args.colour is not None and args.name in gallery
                         and not args.photos and not args.source)
    if needs_consent and not args.consent_ref:
        ap.error("--consent-ref is required: nobody is enrolled without a "
                 "recorded consent (review item 35)")

    # Status-light colour.
    colour = None
    if args.colour is not None:
        try:
            colour = parse_colour(args.colour)
        except ValueError as exc:
            ap.error(str(exc))
        if args.name in gallery and not args.photos and not args.source:
            path = gallery.set_colour(args.name, colour)
            print(f"{args.name}: light colour #%02X%02X%02X -> {path}" % colour)
            return 0

    try:
        device, domain, mirror = parse_source(args.source, cfg)
    except ValueError as exc:
        ap.error(str(exc))
    domain = capture_domain(bool(args.photos), domain)
    appending = domain == "fpv"

    if args.name in gallery and not appending:
        print(replace_prompt(gallery.identities[args.name]))
        reply = input("Replace? [y/N] ").strip().lower()
        if reply != "y":
            print("cancelled")
            return 1

    if not confirm_consent(args.name):
        print("cancelled: no consent")
        return 1

    print("loading face models...")
    analyzer = FaceAnalyzer(cfg.face, cfg.providers)

    if args.photos:
        vectors = enroll_photos(analyzer, cfg, args.photos)
    else:
        vectors = enroll_webcam(analyzer, cfg, args.samples, device=device,
                                mirror=mirror,
                                label="FPV receiver" if appending
                                else "camera")

    if vectors is None or len(vectors) == 0:
        print("\nnothing captured: not saving")
        return 1

    if args.height is not None and not (0.5 <= args.height <= 2.5):
        print(f"\n--height {args.height} is not a plausible human height "
              f"in metres")
        return 1

    report_quality(vectors)
    # Vetted on replace as well as on append (IDML-09).
    vectors = vet_vectors(vectors, gallery, args.name, cfg)
    if len(vectors) == 0:
        print("\nno sample passed the identity checks: not saving")
        return 1
    pool = vectors
    if appending and args.name in gallery:
        pool = np.concatenate([gallery.identities[args.name].vectors,
                               vectors])
    bad = consent.worst_sample(pool, cfg.face.match_thres)
    if bad is not None:
        print(f"\nsample {bad[0] + 1} scores {bad[1]:.2f} against the others "
              f"(under {cfg.face.match_thres:.2f}): not plausibly the same "
              f"person, nothing saved")
        return 1
    consent.log_event(gallery.directory, args.name, "enrol",
                      args.consent_ref, args.scope, True, expiry())
    if appending:
        path = gallery.append(args.name, vectors, domain,
                              height_m=args.height, light_rgb=colour)
        total = len(gallery.identities[args.name])
        print(f"\nadded {len(vectors)} {domain} samples -> {path} "
              f"({total} in total, existing samples kept)")
    else:
        path = gallery.replace(args.name, vectors, domain,
                               height_m=args.height, light_rgb=colour)
        ident = gallery.identities[args.name]
        kept = len(ident) - len(vectors)
        print(f"\nsaved {len(vectors)} {domain} samples -> {path}"
              + (f" ({kept} fpv samples kept)" if kept else ""))
    if args.height:
        print(f"height {args.height:.2f}m recorded: follow distance will be "
              f"held in metres")
    else:
        print("no --height given: follow distance falls back to a fraction of "
              "frame height. Re-run with --height <metres> for a real range.")
    print(f"\nnow run:  python run.py --target {args.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
