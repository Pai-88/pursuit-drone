"""Consent records and enrolment checks, shared by both enrolment tools.

Review items 35 and 19 (RP-03, IDML-09, IDML-10, UX-10, RP-02): a face
template is special-category biometric data, so

  * nobody is enrolled without a consent line in the gallery's
    consent_log.csv: date, name, the consent reference, the scope agreed
    (enrol, follow, record, publish), that the person is an adult, and an
    expiry date. The file lives next to the gallery and is gitignored
    (vision/.gitignore), as the gallery is;
  * a gallery identity with no consent line, or an expired one, is not
    loaded where consent is required (Gallery(require_consent=True): the
    aircraft, and the laptop whenever it transmits);
  * removal is logged too.

Also the enrolment sample checks both tools use: the leave-one-out top-3
score of every sample against the others must reach the match threshold,
else the sample is not plausibly the same person (a second face in a
capture, a photo of someone else) and nothing is saved.
"""
from __future__ import annotations

import csv
import datetime as _dt
import os

import numpy as np

LOG_NAME = "consent_log.csv"
FIELDS = ("date", "name", "action", "consent_ref", "scope", "adult",
          "expires")
SCOPES = ("enrol", "follow", "record", "publish")


def log_path(gallery_dir: str) -> str:
    return os.path.join(gallery_dir, LOG_NAME)


def log_event(gallery_dir: str, name: str, action: str, consent_ref: str = "",
              scope: str = "", adult: bool = False, expires: str = "",
              today: _dt.date | None = None) -> str:
    """Append one line; returns the log path."""
    if action not in ("enrol", "remove", "renew"):
        raise ValueError(f"unknown consent action {action!r}")
    if action != "remove":
        if not consent_ref.strip():
            raise ValueError("a consent reference is required")
        if not adult:
            raise ValueError("adults only")
        bad = [s for s in scope.split("+") if s and s not in SCOPES]
        if bad or "enrol" not in scope.split("+"):
            raise ValueError(f"scope must include enrol, from {SCOPES}")
        _dt.date.fromisoformat(expires)            # raises if malformed
    os.makedirs(gallery_dir, exist_ok=True)
    path = log_path(gallery_dir)
    new = not os.path.exists(path)
    with open(path, "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(FIELDS)
        w.writerow([(today or _dt.date.today()).isoformat(), name, action,
                    consent_ref, scope, "yes" if adult else "no", expires])
    return path


def current(gallery_dir: str, name: str,
            today: _dt.date | None = None) -> tuple[dict | None, str]:
    """The person's latest consent line if it is in force, else (None, why).
    A later 'remove' line withdraws everything before it."""
    today = today or _dt.date.today()
    path = log_path(gallery_dir)
    if not os.path.exists(path):
        return None, "no consent log"
    latest = None
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            if row.get("name") != name:
                continue
            latest = None if row.get("action") == "remove" else row
    if latest is None:
        return None, f"no consent line for {name}"
    try:
        expires = _dt.date.fromisoformat(latest.get("expires", ""))
    except ValueError:
        return None, f"consent line for {name} has no valid expiry"
    if expires < today:
        return None, f"consent for {name} expired on {expires.isoformat()}"
    if latest.get("adult") != "yes":
        return None, f"consent line for {name} does not confirm an adult"
    return latest, ""


def top3(vectors: np.ndarray, emb: np.ndarray, k: int = 3) -> float:
    """The gallery statistic (Identity.similarity): mean of the top k."""
    sims = np.asarray(vectors, dtype=np.float32) @ np.asarray(
        emb, dtype=np.float32)
    k = min(k, len(sims))
    return float(np.sort(sims)[-k:].mean()) if k else -1.0


def leave_one_out(vectors: np.ndarray) -> np.ndarray:
    v = np.asarray(vectors, dtype=np.float32)
    return np.array([top3(np.delete(v, i, axis=0), v[i])
                     for i in range(len(v))]) if len(v) > 1 else np.zeros(0)


def worst_sample(vectors: np.ndarray, thres: float) -> tuple[int, float] | None:
    """(index, score) of the sample whose leave-one-out score is lowest, if
    it is under `thres`; None when every sample passes."""
    loo = leave_one_out(vectors)
    if loo.size == 0:
        return None
    i = int(np.argmin(loo))
    return (i, float(loo[i])) if loo[i] < thres else None
