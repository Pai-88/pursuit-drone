"""Enrolled identities on disk.

One `.npz` per person under `targets/`, holding a stack of L2-normalised
ArcFace vectors. Several vectors per person, not one: a single enrolment frame
locks in one pose and one lighting condition, and the drone will see neither
again. Ten frames across a few angles roughly halves the miss rate.

Matching takes the mean of the top-k similarities rather than the single best.
A lone outlier vector in the gallery (one frame where the subject blinked or
someone walked behind them) can otherwise produce a spuriously high max
against a stranger.
"""
from __future__ import annotations

import os
import time

import numpy as np


# Capture domain of a gallery vector. Files written before domains existed
# hold webcam captures only. (Added 2026-11-18, H4.)
DEFAULT_DOMAIN = "webcam"


def _stored_rgb(data):
    """The optional `light_rgb` key of a gallery file, or None (older files,
    or a stored colour that is no longer allowed)."""
    if "light_rgb" not in data:
        return None
    try:
        from .status_light import parse_colour
        return parse_colour(tuple(int(c) for c in data["light_rgb"]))
    except (ValueError, TypeError):
        return None


class Identity:
    def __init__(self, name: str, vectors: np.ndarray,
                 created: float | None = None,
                 height_m: float | None = None,
                 domains=None, light_rgb=None):
        if vectors.ndim != 2 or vectors.shape[1] == 0:
            raise ValueError(f"{name}: expected (N, D) embeddings, "
                             f"got {vectors.shape}")
        self.name = name
        self.vectors = vectors.astype(np.float32)
        # One tag per vector: "webcam" (enroll.py default) or "fpv" (the
        # analog receiver, enroll.py --source fpv:N). Matching uses all of
        # them; the tags are for auditing and for removing one domain.
        if domains is None:
            domains = [DEFAULT_DOMAIN] * len(self.vectors)
        domains = [str(d) for d in domains]
        if len(domains) != len(self.vectors):
            raise ValueError(f"{name}: {len(domains)} domain tags for "
                             f"{len(self.vectors)} vectors")
        self.domains = domains
        self.created = created if created is not None else time.time()
        # Optional. With it the follow distance is a real number of metres via
        # the pinhole relation; without it the controller falls back to holding
        # a fraction of frame height, which works but is not a physical range.
        self.height_m = height_m
        # Optional status-light colour (2026-11-18): what
        # the canopy strip shows this person while it is locked onto them.
        # None = the default (cyan). Validated by status_light.parse_colour.
        self.light_rgb = tuple(int(c) for c in light_rgb) if light_rgb else None

    @property
    def colour(self) -> tuple[int, int, int]:
        from .status_light import DEFAULT_RGB
        return self.light_rgb or DEFAULT_RGB

    def __len__(self) -> int:
        return int(self.vectors.shape[0])

    def similarity(self, embedding: np.ndarray, top_k: int = 3,
                   domains=None) -> float:
        """Cosine similarity in [-1, 1]; both sides are already unit-norm.

        `domains` restricts the score to vectors with those capture tags
        (review item 49, IDML-08: until a real-chain false-accept run shows
        a domain helps, only the evaluated domains vouch for anyone)."""
        if embedding is None or len(self) == 0:
            return -1.0
        vectors = self.vectors
        if domains is not None:
            keep = [i for i, d in enumerate(self.domains) if d in domains]
            if not keep:
                return -1.0
            vectors = vectors[keep]
        sims = vectors @ embedding.astype(np.float32)
        k = min(top_k, sims.shape[0])
        return float(np.sort(sims)[-k:].mean())

    def __repr__(self) -> str:                            # pragma: no cover
        return f"<Identity {self.name!r} n={len(self)}>"


# Domains that may vouch for a match by default: the ones the false-accept
# evaluation (VIS-001) was run on. "fpv" (the analog receiver) is stored and
# tagged but not matched (IDML-08); the onboard gallery is "maixcam" only.
MATCH_DOMAINS = ("webcam", "photo")


class Gallery:
    def __init__(self, directory: str, require_consent: bool = False,
                 match_domains=MATCH_DOMAINS):
        self.directory = directory
        self.identities: dict[str, Identity] = {}
        # Load only identities with a consent line in force (consent.py).
        self.require_consent = bool(require_consent)
        self.match_domains = tuple(match_domains) if match_domains else None
        self.refused: dict[str, str] = {}
        os.makedirs(directory, exist_ok=True)

    # ------------------------------------------------------------- storage --
    def path_for(self, name: str) -> str:
        safe = "".join(c for c in name if c.isalnum() or c in "-_").strip()
        if not safe:
            raise ValueError(f"unusable identity name: {name!r}")
        return os.path.join(self.directory, f"{safe}.npz")

    def save(self, name: str, vectors: np.ndarray,
             height_m: float | None = None, domains=None,
             light_rgb=None) -> str:
        if light_rgb is not None:
            from .status_light import parse_colour
            light_rgb = parse_colour(light_rgb)
        ident = Identity(name, vectors, height_m=height_m, domains=domains,
                         light_rgb=light_rgb)
        path = self.path_for(name)
        extra = {}
        if ident.light_rgb is not None:
            extra["light_rgb"] = np.array(ident.light_rgb, dtype=np.uint8)
        np.savez_compressed(path, name=name,
                            vectors=ident.vectors,
                            domains=np.array(ident.domains, dtype="U16"),
                            created=time.time(),
                            height_m=float(height_m) if height_m else 0.0,
                            **extra)
        self.identities[name] = ident
        return path

    def append(self, name: str, vectors: np.ndarray, domain: str,
               height_m: float | None = None, light_rgb=None) -> str:
        """Add vectors to an identity, tagged with their capture domain.

        Never drops what is there: the existing vectors and their tags are
        re-read from disk and written back ahead of the new ones. A height
        already recorded is kept unless a new one is given.
        """
        vectors = np.asarray(vectors, dtype=np.float32)
        if vectors.ndim == 1:
            vectors = vectors[None, :]
        path = self.path_for(name)
        old_vecs, old_tags, old_h, old_rgb = None, [], None, None
        if os.path.exists(path):
            data = np.load(path, allow_pickle=False)
            old_vecs = data["vectors"].astype(np.float32)
            old_tags = ([str(d) for d in data["domains"]]
                        if "domains" in data
                        else [DEFAULT_DOMAIN] * len(old_vecs))
            h = float(data["height_m"]) if "height_m" in data else 0.0
            old_h = h if h > 0.0 else None
            old_rgb = _stored_rgb(data)
            if old_vecs.shape[1] != vectors.shape[1]:
                raise ValueError(f"{name}: existing vectors are "
                                 f"{old_vecs.shape[1]}-d, new are "
                                 f"{vectors.shape[1]}-d")
        allv = vectors if old_vecs is None else np.concatenate(
            [old_vecs, vectors], axis=0)
        tags = old_tags + [str(domain)] * len(vectors)
        return self.save(name, allv, height_m=height_m or old_h, domains=tags,
                         light_rgb=light_rgb or old_rgb)

    def replace(self, name: str, vectors: np.ndarray, domain: str,
                height_m: float | None = None, light_rgb=None,
                keep_domains=("fpv",)) -> str:
        """Replace an identity's vectors, keeping what a re-enrolment should
        not throw away.

        The new vectors are tagged `domain`. Existing vectors whose tag is in
        `keep_domains` (by default the ones captured through the aircraft's
        own camera, which take a flight setup to record again) are kept
        ahead of them. A stored height and light colour are kept unless a
        new one is given."""
        vectors = np.asarray(vectors, dtype=np.float32)
        if vectors.ndim == 1:
            vectors = vectors[None, :]
        path = self.path_for(name)
        kept_vecs, kept_tags, old_h, old_rgb = None, [], None, None
        if os.path.exists(path):
            data = np.load(path, allow_pickle=False)
            old_vecs = data["vectors"].astype(np.float32)
            old_tags = ([str(d) for d in data["domains"]]
                        if "domains" in data
                        else [DEFAULT_DOMAIN] * len(old_vecs))
            h = float(data["height_m"]) if "height_m" in data else 0.0
            old_h = h if h > 0.0 else None
            old_rgb = _stored_rgb(data)
            keep = [i for i, t in enumerate(old_tags) if t in keep_domains]
            if keep and old_vecs.shape[1] == vectors.shape[1]:
                kept_vecs = old_vecs[keep]
                kept_tags = [old_tags[i] for i in keep]
        allv = vectors if kept_vecs is None else np.concatenate(
            [kept_vecs, vectors], axis=0)
        tags = kept_tags + [str(domain)] * len(vectors)
        return self.save(name, allv, height_m=height_m or old_h, domains=tags,
                         light_rgb=light_rgb or old_rgb)

    def set_colour(self, name: str, colour) -> str:
        """Give an enrolled person their status-light colour (name or
        #RRGGBB, see status_light.parse_colour). Everything else is kept."""
        path = self.path_for(name)
        if not os.path.exists(path):
            raise KeyError(f"{name!r} is not enrolled")
        data = np.load(path, allow_pickle=False)
        h = float(data["height_m"]) if "height_m" in data else 0.0
        domains = ([str(d) for d in data["domains"]]
                   if "domains" in data else None)
        return self.save(name, data["vectors"], height_m=h if h > 0 else None,
                         domains=domains, light_rgb=colour)

    def colour_of(self, name: str | None) -> tuple[int, int, int]:
        """The person's status-light colour; the default for anyone else."""
        from .status_light import DEFAULT_RGB
        ident = self.identities.get(name) if name else None
        return ident.colour if ident is not None else DEFAULT_RGB

    def load_all(self) -> int:
        self.identities.clear()
        self.refused = {}
        if not os.path.isdir(self.directory):
            return 0
        for fn in sorted(os.listdir(self.directory)):
            if not fn.endswith(".npz"):
                continue
            try:
                data = np.load(os.path.join(self.directory, fn),
                               allow_pickle=False)
                name = str(data["name"])
                # `height_m` post-dates the first galleries; 0.0 and absent
                # both mean "not recorded", so old files keep loading.
                height = float(data["height_m"]) if "height_m" in data else 0.0
                domains = ([str(d) for d in data["domains"]]
                           if "domains" in data else None)
                ident = Identity(name, data["vectors"],
                                 float(data["created"]) if "created" in data
                                 else None,
                                 height_m=height if height > 0.0 else None,
                                 domains=domains,
                                 light_rgb=_stored_rgb(data))
                if self.require_consent:
                    from .consent import current
                    ok, why = current(self.directory, name)
                    if ok is None:
                        self.refused[name] = why
                        print(f"  refused {name}: {why}")
                        continue
                self.identities[name] = ident
            except Exception as exc:                      # pragma: no cover
                print(f"  warn: skipping {fn}: {exc}")
        return len(self.identities)

    # ------------------------------------------------------------- matching --
    def best_match(self, embedding: np.ndarray,
                   restrict: str | None = None) -> tuple[str | None, float]:
        """Return (name, similarity) for the closest enrolled identity.

        `restrict` pins matching to one person. In flight that is the normal
        case: you are following a specific friend, and comparing against every
        enrolled face just adds ways to be wrong.
        """
        if embedding is None:
            return None, -1.0

        pool = self.identities
        if restrict is not None:
            ident = pool.get(restrict)
            if ident is None:
                return None, -1.0
            return restrict, ident.similarity(embedding,
                                              domains=self.match_domains)

        best_name, best_score = None, -1.0
        for name, ident in pool.items():
            score = ident.similarity(embedding, domains=self.match_domains)
            if score > best_score:
                best_name, best_score = name, score
        return best_name, best_score

    def names(self) -> list[str]:
        return sorted(self.identities)

    def __len__(self) -> int:
        return len(self.identities)

    def __contains__(self, name: str) -> bool:
        return name in self.identities
