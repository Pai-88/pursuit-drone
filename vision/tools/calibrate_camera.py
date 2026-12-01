#!/usr/bin/env python3
"""Calibrate the FPV camera into a profile the controller can trust.


    # live, from the 5.8 GHz USB receiver (or a webcam index):
    .venv/bin/python tools/calibrate_camera.py --source 1 \
        --cols 9 --rows 6 --square 0.025 --out configs/c04.yaml --tilt-from-floor

    # offline, from saved checkerboard images:
    .venv/bin/python tools/calibrate_camera.py --images calib_frames/ \
        --cols 9 --rows 6 --square 0.025 --tilt-image floor.png --out configs/c04.yaml

Then fly with:  run.py --camera configs/c04.yaml

What it does
------------
1. Collects about 20 checkerboard views (live: auto-captures when the board
   is found AND has moved somewhere new; SPACE forces one, q finishes). Cover
   the CORNERS of the frame: a fisheye's distortion lives at the edges, and
   views that all sit in the middle fit K well and D badly.
2. Fits the OpenCV fisheye model (cv2.fisheye.calibrate: K, D = k1..k4).
3. Measures the camera's mounting uptilt: with the aircraft standing level on
   the floor (props off), lay the board FLAT on the floor in view and capture
   one frame (key t, or --tilt-image). The board's normal is "up"; the angle
   between the optical axis and the floor plane is the camera's elevation.
   If the aircraft is not level, pass its pitch from the Betaflight
   configurator (--airframe-pitch, nose-DOWN positive) and it is removed.
   Or give the tilt directly with --tilt-deg (protractor).
4. Writes the profile YAML with `calibrated: true`, the RMS reprojection error
   and the number of views.

The board is ``--cols`` x ``--rows`` INNER corners (a 10x7-square board has
9x6 inner corners), ``--square`` metres per square. Print it flat on stiff
card: a curled board is the most common reason for a bad fisheye fit.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import glob
import math
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

GOOD_RMS_PX = 1.0


# ------------------------------------------------------------- pure parts --
def board_object_points(cols: int, rows: int, square: float) -> np.ndarray:
    """(N,1,3) float64 board corners in board coordinates, z = 0."""
    grid = np.zeros((rows * cols, 1, 3), np.float64)
    grid[:, 0, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2) * square
    return grid


def find_corners(gray: np.ndarray, cols: int, rows: int):
    """(N,1,2) float64 inner corners, or None."""
    if hasattr(cv2, "findChessboardCornersSB"):
        ok, c = cv2.findChessboardCornersSB(
            gray, (cols, rows),
            cv2.CALIB_CB_NORMALIZE_IMAGE | cv2.CALIB_CB_EXHAUSTIVE)
        if ok:
            return c.reshape(-1, 1, 2).astype(np.float64)
    ok, c = cv2.findChessboardCorners(
        gray, (cols, rows),
        cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE)
    if not ok:
        return None
    c = cv2.cornerSubPix(gray, c, (5, 5), (-1, -1),
                         (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER,
                          40, 1e-3))
    return c.reshape(-1, 1, 2).astype(np.float64)


def _flag(name: str) -> int:
    """Fisheye flags live in cv2.fisheye on OpenCV 4 and in cv2 on OpenCV 5."""
    return int(getattr(cv2.fisheye, name, getattr(cv2, name)))


def calibrate_fisheye(obj_list, img_list, size):
    """Fit K (3x3) and D (4,) with cv2.fisheye.calibrate.

    Returns (K, D, rms_px, used_indices). CALIB_CHECK_COND rejects a view
    whose pose is ill-conditioned by raising; such views are dropped one at a
    time and the fit is retried."""
    used = list(range(len(obj_list)))
    flags = (_flag("CALIB_RECOMPUTE_EXTRINSIC") | _flag("CALIB_CHECK_COND")
             | _flag("CALIB_FIX_SKEW"))
    crit = (cv2.TERM_CRITERIA_COUNT + cv2.TERM_CRITERIA_EPS, 200, 1e-9)
    check = _flag("CALIB_CHECK_COND")
    for _attempt in range(len(obj_list) + 2):          # always terminates
        if len(used) < 5:
            break
        K = np.eye(3)
        D = np.zeros((4, 1))
        try:
            # (1, N, c) float64: the one layout both OpenCV 4 and 5 accept
            # (OpenCV 5 rejects (N, 1, 3) with an arithm_op size error).
            rms, K, D, _r, _t = cv2.fisheye.calibrate(
                [np.asarray(obj_list[i], np.float64).reshape(1, -1, 3)
                 for i in used],
                [np.asarray(img_list[i], np.float64).reshape(1, -1, 2)
                 for i in used],
                tuple(int(v) for v in size), K, D, flags=flags, criteria=crit)
            return K, D.reshape(-1), float(rms), used
        except cv2.error as exc:
            # "CALIB_CHECK_COND - Ill-conditioned matrix for input array N":
            # drop view N and retry; anything else, retry without the check.
            msg = str(exc)
            bad = None
            if "input array" in msg:
                tail = msg.split("input array", 1)[1].strip().split()
                if tail and tail[0].rstrip(".").isdigit():
                    bad = int(tail[0].rstrip("."))
            if bad is not None and bad < len(used):
                used.pop(bad)
            elif flags & check:
                flags &= ~check
            else:
                raise
    raise RuntimeError("fewer than 5 usable views: capture more, covering "
                       "the whole frame")


def board_pose(K, D, obj, img):
    """Board -> camera rotation and translation from one fisheye view."""
    norm = cv2.fisheye.undistortPoints(np.asarray(img, np.float64)
                                       .reshape(-1, 1, 2), K, D)
    ok, rvec, tvec = cv2.solvePnP(np.asarray(obj, np.float64).reshape(-1, 3),
                                  norm.reshape(-1, 2), np.eye(3), None,
                                  flags=cv2.SOLVEPNP_ITERATIVE)
    if not ok:
        raise RuntimeError("could not solve the board pose")
    R, _ = cv2.Rodrigues(rvec)
    return R, tvec.reshape(3)


def tilt_from_floor_board(K, D, obj, img, airframe_pitch_nd_deg: float = 0.0
                          ) -> tuple[float, float]:
    """Camera uptilt (deg, + up) from a board lying flat on the floor.

    The board normal, oriented toward the camera, is the world's "up" in
    camera coordinates. The optical axis's elevation is asin(z_cam . up).
    The aircraft's own nose-down pitch lowers that axis, so it is added
    back. Also returns the camera's roll about its axis (deg), which should
    be near zero; a large value means the camera is mounted crooked.
    """
    R, t = board_pose(K, D, obj, img)
    n = R[:, 2]
    if float(n @ (-t)) < 0.0:
        n = -n                         # point it at the camera side: up
    elev = math.degrees(math.asin(max(-1.0, min(1.0, float(n[2])))))
    roll = math.degrees(math.atan2(float(n[0]), float(-n[1])))
    return elev + float(airframe_pitch_nd_deg), roll


def write_profile(path: str, K, D, size, tilt_deg: float, rms: float,
                  n_views: int, name: str = "BetaFPV C04",
                  tilt_method: str = "") -> None:
    K = np.asarray(K, float)
    D = np.asarray(D, float).reshape(-1)
    w, h = (int(v) for v in size)
    hfov = 2.0 * math.degrees((w * 0.5) / K[0, 0])     # equidistant estimate
    lines = [
        f"# Camera profile written by tools/calibrate_camera.py on "
        f"{_dt.date.today().isoformat()}.",
        f"# RMS reprojection error {rms:.3f} px over {n_views} views"
        f"{' (GOOD)' if rms < GOOD_RMS_PX else ' (POOR: recapture, cover the corners)'}.",
        f"# Approx. horizontal FOV {hfov:.0f} deg. Tilt: {tilt_method or 'given'}.",
        f"name: {name}",
        "model: fisheye",
        f"width: {w}",
        f"height: {h}",
        "K:",
    ]
    for row in K:
        lines.append("  - [" + ", ".join(f"{v:.6f}" for v in row) + "]")
    lines.append("D: [" + ", ".join(f"{v:.8f}" for v in D) + "]")
    lines.append(f"tilt_deg: {tilt_deg:.2f}")
    lines.append("calibrated: true")
    lines.append(f"rms_px: {rms:.4f}")
    lines.append(f"views: {n_views}")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")


# ----------------------------------------------------------------- capture --
def _open_source(src: str):
    if src.startswith("fpv:"):
        src = src[4:]
    return cv2.VideoCapture(int(src) if src.isdigit() else src)


def _novel(c, seen, size) -> bool:
    """A view is new if its centre or apparent size differs from every
    captured one by enough to add information."""
    pts = c.reshape(-1, 2)
    centre = pts.mean(axis=0) / np.array(size, float)
    span = np.ptp(pts, axis=0).max() / max(size)
    for c0, s0 in seen:
        if np.linalg.norm(centre - c0) < 0.08 and abs(span - s0) < 0.06:
            return False
    seen.append((centre, span))
    return True


def collect_live(args, obj):
    cap = _open_source(args.source)
    if not cap.isOpened():
        raise SystemExit(f"cannot open source {args.source}")
    objs, imgs, seen, size, tilt_view = [], [], [], None, None
    print(f"collecting {args.views} views: move the board around the WHOLE "
          f"frame, tilt it. SPACE capture, t = floor-board tilt frame, q done")
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        size = gray.shape[::-1]
        c = find_corners(gray, args.cols, args.rows)
        show = frame.copy()
        if c is not None:
            cv2.drawChessboardCorners(show, (args.cols, args.rows),
                                      c.astype(np.float32), True)
        cv2.putText(show, f"{len(imgs)}/{args.views}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.imshow("calibrate", show)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if c is not None and key == ord("t"):
            tilt_view = c
            print("  floor-board tilt frame captured")
        elif c is not None and (key == ord(" ") or _novel(c, seen, size)):
            objs.append(obj)
            imgs.append(c)
            print(f"  view {len(imgs)}")
        if len(imgs) >= args.views and (tilt_view is not None
                                        or not args.tilt_from_floor):
            break
    cap.release()
    cv2.destroyAllWindows()
    return objs, imgs, size, tilt_view


def collect_images(args, obj):
    files = sorted(sum((glob.glob(os.path.join(args.images, ext))
                        for ext in ("*.png", "*.jpg", "*.jpeg", "*.bmp")), []))
    objs, imgs, size = [], [], None
    for f in files:
        gray = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
        if gray is None:
            continue
        size = gray.shape[::-1]
        c = find_corners(gray, args.cols, args.rows)
        print(f"  {os.path.basename(f)}: {'ok' if c is not None else 'no board'}")
        if c is not None:
            objs.append(obj)
            imgs.append(c)
    tilt_view = None
    if args.tilt_image:
        gray = cv2.imread(args.tilt_image, cv2.IMREAD_GRAYSCALE)
        tilt_view = None if gray is None else find_corners(gray, args.cols,
                                                           args.rows)
        if tilt_view is None:
            raise SystemExit(f"no board found in {args.tilt_image}")
    return objs, imgs, size, tilt_view


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--source", help="camera index, fpv:N, or video file")
    src.add_argument("--images", help="directory of checkerboard images")
    ap.add_argument("--cols", type=int, default=9, help="inner corners across")
    ap.add_argument("--rows", type=int, default=6, help="inner corners down")
    ap.add_argument("--square", type=float, default=0.025, help="metres")
    ap.add_argument("--views", type=int, default=20)
    ap.add_argument("--out", default="configs/c04.yaml")
    ap.add_argument("--name", default="BetaFPV C04")
    ap.add_argument("--tilt-from-floor", action="store_true",
                    help="live: also capture a board-flat-on-floor frame (t)")
    ap.add_argument("--tilt-image", help="offline: board flat on the floor")
    ap.add_argument("--tilt-deg", type=float,
                    help="measured uptilt, overrides the floor measurement")
    ap.add_argument("--airframe-pitch", type=float, default=0.0,
                    help="aircraft pitch during the tilt frame, nose-down +")
    args = ap.parse_args(argv)

    obj = board_object_points(args.cols, args.rows, args.square)
    if args.source is not None:
        objs, imgs, size, tilt_view = collect_live(args, obj)
    else:
        objs, imgs, size, tilt_view = collect_images(args, obj)
    if size is None or len(imgs) < 5:
        raise SystemExit(f"only {len(imgs)} views with a board: need >= 5, "
                         f"aim for {args.views}")

    K, D, rms, used = calibrate_fisheye(objs, imgs, size)
    print(f"\nfisheye fit on {len(used)} views: RMS {rms:.3f} px")
    print(f"  fx {K[0,0]:.1f}  fy {K[1,1]:.1f}  cx {K[0,2]:.1f}  cy {K[1,2]:.1f}")
    print(f"  D  {np.array2string(D, precision=5)}")
    if rms >= GOOD_RMS_PX:
        print("  POOR fit: recapture with the board in the frame corners")

    if args.tilt_deg is not None:
        tilt, how = args.tilt_deg, "given on the command line"
    elif tilt_view is not None:
        tilt, roll = tilt_from_floor_board(K, D, obj, tilt_view,
                                           args.airframe_pitch)
        how = (f"board flat on the floor, airframe pitch "
               f"{args.airframe_pitch:+.1f} deg, camera roll {roll:+.1f} deg")
        print(f"  tilt {tilt:.1f} deg up ({how})")
    else:
        raise SystemExit("no tilt: use --tilt-from-floor / --tilt-image, or "
                         "--tilt-deg")

    write_profile(args.out, K, D, size, tilt, rms, len(used), args.name, how)
    print(f"\nwrote {args.out}  ->  run.py --camera {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
