"""The few image operations the shared modules need, in numpy alone.

OpenCV is used whenever it imports (the laptop always has it). These are the
fallbacks for an onboard image without it, written to OpenCV's conventions so
the numbers agree closely: BGR channel order, 8-bit HSV with H in 0 to 179
and S, V in 0 to 255, INTER_AREA resampling, the 3 x 3 Laplacian aperture
(kernel [[2, 0, 2], [0, -8, 0], [2, 0, 2]]) and BORDER_REFLECT_101 padding.
tests/test_portable.py checks them against OpenCV.
"""
from __future__ import annotations

import numpy as np

try:
    import cv2 as _cv2
except ImportError:                     # an onboard image without OpenCV
    _cv2 = None


def have_cv2() -> bool:
    return _cv2 is not None


def bgr2gray(img: np.ndarray) -> np.ndarray:
    """Luma as OpenCV computes it for 8-bit BGR (BT.601 weights)."""
    a = np.asarray(img)
    if a.ndim == 2:
        return a.astype(np.float32)
    b, g, r = a[..., 0], a[..., 1], a[..., 2]
    return (0.114 * b + 0.587 * g + 0.299 * r).astype(np.float32)


def _area_weights(n_src: int, n_dst: int) -> np.ndarray:
    """(n_dst, n_src) matrix: each output pixel is the mean of the source
    interval it covers (INTER_AREA when shrinking, a box filter when not)."""
    w = np.zeros((n_dst, n_src), dtype=np.float64)
    scale = n_src / float(n_dst)
    for i in range(n_dst):
        lo, hi = i * scale, (i + 1) * scale
        j0, j1 = int(np.floor(lo)), int(np.ceil(hi))
        for j in range(max(j0, 0), min(j1, n_src)):
            overlap = min(hi, j + 1) - max(lo, j)
            if overlap > 0:
                w[i, j] = overlap
        s = w[i].sum()
        if s > 0:
            w[i] /= s
    return w


def resize_area(gray: np.ndarray, size: int) -> np.ndarray:
    """Square resample of a 2-D array to size x size."""
    g = np.asarray(gray, dtype=np.float64)
    wy = _area_weights(g.shape[0], size)
    wx = _area_weights(g.shape[1], size)
    return (wy @ g @ wx.T).astype(np.float32)


def laplacian3(g: np.ndarray) -> np.ndarray:
    """OpenCV's Laplacian with ksize=3, BORDER_REFLECT_101."""
    p = np.pad(np.asarray(g, dtype=np.float32), 1, mode="reflect")
    return (2.0 * (p[:-2, :-2] + p[:-2, 2:] + p[2:, :-2] + p[2:, 2:])
            - 8.0 * p[1:-1, 1:-1])


def bgr2hsv(img: np.ndarray) -> np.ndarray:
    """8-bit BGR -> 8-bit HSV in OpenCV's ranges (H 0 to 179)."""
    a = np.asarray(img, dtype=np.float32)
    b, g, r = a[..., 0], a[..., 1], a[..., 2]
    v = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    d = v - mn
    s = np.where(v > 0, d / np.maximum(v, 1e-6) * 255.0, 0.0)
    dd = np.maximum(d, 1e-6)
    h = np.where(v == r, 60.0 * (g - b) / dd,
                 np.where(v == g, 120.0 + 60.0 * (b - r) / dd,
                          240.0 + 60.0 * (r - g) / dd))
    h = np.where(d > 0, h, 0.0)
    h = np.where(h < 0, h + 360.0, h)
    out = np.empty(a.shape, dtype=np.uint8)
    out[..., 0] = np.clip(np.round(h / 2.0), 0, 179)
    out[..., 1] = np.clip(np.round(s), 0, 255)
    out[..., 2] = np.clip(np.round(v), 0, 255)
    return out


def hsv_hist(hsv: np.ndarray, bins: tuple[int, int, int],
             mask: np.ndarray | None) -> np.ndarray:
    """3-D histogram over H 0 to 180, S and V 0 to 256, uniform bins."""
    h = hsv[..., 0].astype(np.int64)
    s = hsv[..., 1].astype(np.int64)
    v = hsv[..., 2].astype(np.int64)
    bh, bs, bv = (int(x) for x in bins)
    ih = np.minimum(h * bh // 180, bh - 1)
    is_ = np.minimum(s * bs // 256, bs - 1)
    iv = np.minimum(v * bv // 256, bv - 1)
    flat = (ih * bs + is_) * bv + iv
    if mask is not None:
        flat = flat[mask]
    return np.bincount(flat.reshape(-1), minlength=bh * bs * bv
                       ).astype(np.float32)
