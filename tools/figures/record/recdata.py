"""Shared writer for the vision and machine-learning chart data of the design record.

Used by prep_ml.py (run with ml/.venv) and prep_degradation.py and cv_frames.py (run with vision/.venv). Same file
layout as prep_record.py:
    docs/record/fig/data/<name>.csv   long format: panel, series, x, y, label
    docs/record/fig/<name>.json       the source file and key of every number drawn
Standard library only, so both environments can import it.
"""
import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FIG = ROOT / "docs" / "record" / "fig"
DATA = FIG / "data"


def rel(p):
    """Path relative to the repository root, as text."""
    return str(Path(p).resolve().relative_to(ROOT))


def fingerprint(path):
    p = Path(path)
    p = p if p.is_absolute() else ROOT / p
    if p.resolve().is_relative_to(ROOT):
        name = rel(p)
    elif p.resolve().is_relative_to(Path.home()):
        name = "~/" + str(p.resolve().relative_to(Path.home()))     # no user name in the record
    else:
        name = p.name
    return {"file": name,
            "modified": datetime.fromtimestamp(p.stat().st_mtime).isoformat(sep=" ", timespec="seconds"),
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest()[:16]}


def r5(v):
    return float(f"{v:.5g}")


def drawn(what, value, unit, file, key, how=None):
    d = {"what": what, "value": r5(value), "unit": unit, "file": file, "key": key}
    if how:
        d["derivation"] = how
    return d


def write(name, rows, sidecar, sources, prep):
    """rows: (panel, series, x, y, label). sources: files read for this chart. prep: the script that wrote it."""
    DATA.mkdir(parents=True, exist_ok=True)
    with open(DATA / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["panel", "series", "x", "y", "label"])
        for panel, series, x, y, label in rows:
            w.writerow([panel, series, f"{x:.7g}", f"{y:.7g}", label])
    out = {"chart": name,
           "files": [f"docs/record/fig/{name}.pdf", f"docs/record/fig/{name}.png",
                     f"docs/record/fig/data/{name}.csv"],
           "drawn_by": f"tools/figures/record/{name}.m from the CSV written by tools/figures/record/{prep}"}
    out.update(sidecar)
    out["source_files"] = [fingerprint(f) for f in sources]
    with open(FIG / f"{name}.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
        fh.write("\n")
    print(f"wrote {name}: {len(rows)} rows")
