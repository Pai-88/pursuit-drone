"""False-accept arithmetic for VIS-001, shared by the laptop and the device.

Review item 50 (IDML-04): the bound must describe the flight condition and
be counted honestly. So scores are taken against each enrolled person's own
current gallery (not one file), reported per person and per group, and the
95 % upper bound with no false accept is the rule of three over the number of
distinct impostor PEOPLE, not images: consecutive images of one person are
not independent trials. Only aggregate numbers leave this module; no image,
embedding or name of an impostor is written.
"""
from __future__ import annotations

import numpy as np

from .consent import leave_one_out, top3


def rate(n_accept: int, n: int) -> tuple[float, float]:
    """(rate, 95 % upper bound): rule of three at zero, else a normal band."""
    if n <= 0:
        return float("nan"), float("nan")
    far = n_accept / n
    if n_accept == 0:
        return 0.0, 3.0 / n
    return far, far + 1.96 * float(np.sqrt(far * (1 - far) / n))


def score(gallery_vectors: np.ndarray, impostors: np.ndarray) -> np.ndarray:
    """The gallery statistic of every impostor embedding."""
    g = np.asarray(gallery_vectors, dtype=np.float32)
    g = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    return np.array([top3(g, e) for e in np.asarray(impostors, np.float32)])


def report(galleries: dict, impostors: np.ndarray, people,
           threshold: float, groups: dict | None = None) -> dict:
    """Per enrolled person: impostor scores, false accepts by image and by
    person, and the bound counted over people; per group likewise.

    galleries: name -> (N, D) vectors; impostors: (M, D); people: M labels
    (one per impostor image, the impostor's identity); groups: label -> group.
    """
    people = np.asarray([str(p) for p in people])
    distinct = sorted(set(people.tolist()))
    out = {"threshold": float(threshold), "impostor_images": int(len(people)),
           "impostor_people": len(distinct), "persons": {}}
    for name, vecs in galleries.items():
        s = score(vecs, impostors)
        hit = s >= threshold
        hit_people = sorted(set(people[hit].tolist()))
        far_i, hi_i = rate(int(hit.sum()), len(s))
        far_p, hi_p = rate(len(hit_people), len(distinct))
        gen = leave_one_out(np.asarray(vecs, dtype=np.float32))
        entry = {
            "false_accept_images": int(hit.sum()),
            "false_accept_people": len(hit_people),
            "far_image": far_i, "bound_image": hi_i,
            "far_people": far_p, "bound_people": hi_p,
            "impostor_max": float(s.max()) if len(s) else None,
            "genuine_loo_min": float(gen.min()) if gen.size else None,
            "genuine_kept": float((gen >= threshold).mean()) if gen.size
            else None,
        }
        if groups:
            per = {}
            for grp in sorted(set(groups.values())):
                members = {p for p in distinct if groups.get(p) == grp}
                if not members:
                    continue
                n_hit = len([p for p in hit_people if p in members])
                far, hi = rate(n_hit, len(members))
                per[grp] = {"people": len(members), "false_accept_people":
                            n_hit, "far_people": far, "bound_people": hi}
            entry["groups"] = per
        out["persons"][name] = entry
    return out
