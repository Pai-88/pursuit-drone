"""Box arithmetic and one-to-one assignment, on numpy alone.

Split out of onnxbase.py so the tracker, the lock and the follow law import
nothing that only exists on the laptop. The onboard computer (a MaixCAM Lite
under MaixPy) has numpy but no ONNX Runtime and, as far as the image pins it,
no SciPy; everything here runs unchanged on both.

`linear_assignment` is SciPy's `linear_sum_assignment` when SciPy is present
and a small Kuhn-Munkres (Hungarian) solver otherwise. The tracker's matrices
are people by detections, rarely above 10 x 10, where the O(n^2 m) pure
Python version costs well under a millisecond on the laptop (calc); the host
test compares both solvers' total cost on random matrices.
"""
from __future__ import annotations

import math

import numpy as np

try:                                    # the laptop, and anything with SciPy
    from scipy.optimize import linear_sum_assignment as _scipy_lsa
except ImportError:                     # MaixPy: no SciPy on the image
    _scipy_lsa = None


def iou_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Pairwise IoU between two sets of xyxy boxes -> (len(a), len(b))."""
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)), dtype=np.float32)

    area_a = np.maximum(0.0, a[:, 2] - a[:, 0]) * np.maximum(0.0, a[:, 3] - a[:, 1])
    area_b = np.maximum(0.0, b[:, 2] - b[:, 0]) * np.maximum(0.0, b[:, 3] - b[:, 1])

    lt = np.maximum(a[:, None, :2], b[None, :, :2])
    rb = np.minimum(a[:, None, 2:4], b[None, :, 2:4])
    wh = np.clip(rb - lt, 0.0, None)
    inter = wh[..., 0] * wh[..., 1]

    union = area_a[:, None] + area_b[None, :] - inter
    return (inter / np.maximum(union, 1e-9)).astype(np.float32)


def nms(boxes: np.ndarray, scores: np.ndarray, iou_thres: float,
        max_det: int = 300) -> np.ndarray:
    """Greedy NMS on xyxy boxes. Returns kept indices, best score first."""
    if len(boxes) == 0:
        return np.empty((0,), dtype=np.int64)

    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    areas = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)
    order = scores.argsort()[::-1]

    keep: list[int] = []
    while order.size > 0 and len(keep) < max_det:
        i = order[0]
        keep.append(int(i))
        if order.size == 1:
            break
        rest = order[1:]
        xx1 = np.maximum(x1[i], x1[rest])
        yy1 = np.maximum(y1[i], y1[rest])
        xx2 = np.minimum(x2[i], x2[rest])
        yy2 = np.minimum(y2[i], y2[rest])
        inter = np.maximum(0.0, xx2 - xx1) * np.maximum(0.0, yy2 - yy1)
        union = areas[i] + areas[rest] - inter
        iou = np.where(union > 0, inter / np.maximum(union, 1e-9), 0.0)
        order = rest[iou <= iou_thres]

    return np.asarray(keep, dtype=np.int64)


def _hungarian_rows(cost) -> list[int]:
    """Kuhn-Munkres for an n x m list-of-lists with n <= m.

    Returns, for each row, the column it is assigned (the e-maxx potentials
    formulation: O(n^2 m), exact). Every row gets a column."""
    n, m = len(cost), len(cost[0])
    inf = math.inf
    u = [0.0] * (n + 1)
    v = [0.0] * (m + 1)
    p = [0] * (m + 1)              # p[j]: row (1-based) holding column j
    way = [0] * (m + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [inf] * (m + 1)
        used = [False] * (m + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            row = cost[i0 - 1]
            delta, j1 = inf, 0
            for j in range(1, m + 1):
                if not used[j]:
                    cur = row[j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    col_of = [0] * n
    for j in range(1, m + 1):
        if p[j]:
            col_of[p[j] - 1] = j - 1
    return col_of


def linear_assignment(cost, force_python: bool = False
                      ) -> tuple[np.ndarray, np.ndarray]:
    """Minimum-cost one-to-one assignment, as scipy's linear_sum_assignment.

    Returns (rows, cols), rows ascending; min(n, m) pairs. Non-finite costs
    are treated as very large (a pairing the caller's gate will reject)."""
    c = np.asarray(cost, dtype=np.float64)
    if c.ndim != 2:
        raise ValueError(f"cost must be 2-D, got shape {c.shape}")
    n, m = c.shape
    if n == 0 or m == 0:
        return np.empty(0, dtype=np.int64), np.empty(0, dtype=np.int64)
    if not np.all(np.isfinite(c)):
        finite = c[np.isfinite(c)]
        big = (float(np.abs(finite).max()) if finite.size else 1.0) * 1e6 + 1e6
        c = np.where(np.isfinite(c), c, big)
    if _scipy_lsa is not None and not force_python:
        rows, cols = _scipy_lsa(c)
        return np.asarray(rows, dtype=np.int64), np.asarray(cols, dtype=np.int64)
    if n <= m:
        col_of = _hungarian_rows(c.tolist())
        rows = np.arange(n, dtype=np.int64)
        return rows, np.asarray(col_of, dtype=np.int64)
    # More rows than columns: solve the transpose, then put rows in order.
    row_of = _hungarian_rows(c.T.tolist())          # for each column, a row
    pairs = sorted((r, j) for j, r in enumerate(row_of))
    return (np.asarray([r for r, _ in pairs], dtype=np.int64),
            np.asarray([j for _, j in pairs], dtype=np.int64))
