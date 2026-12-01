"""Onboard recording, under the project's privacy rules.

The aircraft records people, and face embeddings are biometric data (UK GDPR
Article 9; review items 19, 35 and 36: RP-02, RP-03, RP-05). So:

  consent    no video is written unless a consent record for this session
             exists on the card (consent.json, written by the operator
             before the session, never by this program): its reference,
             date, purpose (one of PURPOSES), that everyone present has been
             told and has agreed, that all are adults, and an expiry date.
             Without it the session still writes its flight log, which
             holds no image, face or name, only what the post-flight render
             and the gate log need.
  content    never an embedding, a face crop or a non-target's identity; the
             log carries the target's box, the lock state and the
             telemetry. The target's gallery name goes once into meta.json.
  retention  at start every session older than retention_days (30) is
             deleted unless it holds cleared.json, which the operator writes
             only after every identifiable person has signed a publication
             consent and everyone else is blurred in the render
             (tools/render_flight.py).
  place      the microSD card only. Nothing here sends a recording anywhere.

Video: the full 2560 x 1440 channel (sensor orientation) through the H.264
encoder; the render turns it upright with the rotation in meta.json and
blurs every non-target face.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import shutil
import time
from dataclasses import dataclass

PURPOSES = ("gate evidence", "replay tuning")


@dataclass
class RecordConfig:
    root: str = "/root/pursuit/sessions"
    consent_file: str = "/root/pursuit/consent.json"
    video: bool = True
    retention_days: float = 30.0
    bitrate: int = 8_000_000        # est
    flush_every: int = 30           # log rows between flushes


def check_consent(path: str, today: _dt.date | None = None
                  ) -> tuple[dict | None, str]:
    """The consent record if it allows recording today, else (None, why)."""
    today = today or _dt.date.today()
    if not os.path.exists(path):
        return None, "no consent record for this session"
    try:
        with open(path) as fh:
            c = json.load(fh)
    except (OSError, ValueError) as exc:
        return None, f"consent record unreadable: {exc}"
    if not isinstance(c, dict):
        return None, "consent record is not an object"
    if not str(c.get("consent_ref", "")).strip():
        return None, "consent record has no reference"
    if c.get("purpose") not in PURPOSES:
        return None, f"purpose must be one of {PURPOSES}"
    if c.get("everyone_present_agreed") is not True:
        return None, "not everyone present has agreed"
    if c.get("adults_only") is not True:
        return None, "adults only"
    try:
        start = _dt.date.fromisoformat(str(c["date"]))
        expiry = _dt.date.fromisoformat(str(c["expires"]))
    except (KeyError, ValueError):
        return None, "consent record needs date and expires (YYYY-MM-DD)"
    if not start <= today <= expiry:
        return None, "consent record is not for today"
    return c, ""


def purge(root: str, retention_days: float, now: float | None = None
          ) -> list[str]:
    """Delete sessions older than retention_days without cleared.json.
    Returns the names deleted (the device's own retention rule)."""
    now = time.time() if now is None else now
    gone = []
    if not os.path.isdir(root):
        return gone
    for name in sorted(os.listdir(root)):
        path = os.path.join(root, name)
        if not os.path.isdir(path) or \
                os.path.exists(os.path.join(path, "cleared.json")):
            continue
        started = None
        try:
            with open(os.path.join(path, "meta.json")) as fh:
                started = float(json.load(fh).get("started_unix"))
        except (OSError, ValueError, TypeError):
            pass
        if started is None:
            started = os.path.getmtime(path)
        if now - started > retention_days * 86400.0:
            shutil.rmtree(path, ignore_errors=True)
            gone.append(name)
    return gone


class Recorder:
    """One session: meta.json, flight.jsonl and, with consent, video."""

    def __init__(self, cfg: RecordConfig | None = None, encoder_factory=None,
                 clock=time.time):
        self.cfg = cfg or RecordConfig()
        self.encoder_factory = encoder_factory
        self.clock = clock
        self.dir: str | None = None
        self.video_path: str | None = None
        self.encoder = None
        self.consent: dict | None = None
        self.why_no_video = ""
        self._log = None
        self._rows = 0
        self.purged: list[str] = []

    def start(self, meta: dict, today: _dt.date | None = None) -> str:
        c = self.cfg
        os.makedirs(c.root, exist_ok=True)
        self.purged = purge(c.root, c.retention_days, self.clock())
        stamp = _dt.datetime.fromtimestamp(self.clock()).strftime(
            "%Y%m%d_%H%M%S")
        self.dir = os.path.join(c.root, f"session_{stamp}")
        os.makedirs(self.dir, exist_ok=True)
        self.consent, self.why_no_video = (None, "video off in the profile")
        if c.video:
            self.consent, self.why_no_video = check_consent(c.consent_file,
                                                            today)
        record = dict(meta)
        record.update(started_unix=self.clock(),
                      video=bool(self.consent and self.encoder_factory),
                      why_no_video=self.why_no_video,
                      consent_ref=(self.consent or {}).get("consent_ref"),
                      purpose=(self.consent or {}).get("purpose"),
                      retention_days=c.retention_days)
        if self.consent is not None and self.encoder_factory is not None:
            self.video_path = os.path.join(self.dir, "video.h264")
            self.encoder = self.encoder_factory(self.video_path)
        with open(os.path.join(self.dir, "meta.json"), "w") as fh:
            json.dump(record, fh, indent=1, sort_keys=True)
        self._log = open(os.path.join(self.dir, "flight.jsonl"), "w")
        return self.dir

    def frame(self, row: dict, image=None) -> None:
        """One processed frame: a log row and, when recording, the image
        (for an encoder fed frame by frame; a camera-bound one ignores it)."""
        if self._log is None:
            return
        self._log.write(json.dumps(row, separators=(",", ":")) + "\n")
        self._rows += 1
        if self._rows % self.cfg.flush_every == 0:
            self._log.flush()
        if self.encoder is not None and image is not None and \
                hasattr(self.encoder, "encode"):
            try:
                self.encoder.encode(image)
            except Exception as exc:                      # pragma: no cover
                self.why_no_video = f"encoder stopped: {exc}"
                self.encoder = None

    def close(self) -> None:
        if self._log is not None:
            self._log.flush()
            self._log.close()
            self._log = None
        self.encoder = None
