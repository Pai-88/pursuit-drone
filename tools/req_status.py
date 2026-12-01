"""Count requirement statuses in docs/se/REQUIREMENTS.md and check that the document agrees with itself.

Each check below is a reason to exit 1, so a stale or inconsistent matrix cannot be issued:
  1. every requirement row (sections "## 1" to "## 9") has one of the statuses MET, PARTIAL, OPEN, PREDICTED FAIL,
     FAIL ("MET (H)" names the method), and no ID appears twice;
  2. the Summary table equals the counts;
  3. every PREDICTED FAIL row is listed under "## Known deviations", and every row listed there carries the status
     the matrix gives it;
  4. every failing case of the flight simulation (sim/deploy_sil/out/results.json, when present) names a disposition
     (D-nn) that the table under "## Simulation failures" ties to requirements, none of them MET;
  5. every [SIM-nn pending] place in the matrix is in the register of docs/deploy/DEPLOY_CORE.md (the section
     "Numbers awaited from the simulations"), when that file is present.
Rows under the final "## PCB airframe" section are not part of the build: they are left out of every count.

Usage:  python3 tools/req_status.py [path/to/REQUIREMENTS.md]
"""
import collections
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATUSES = ("MET", "PARTIAL", "OPEN", "PREDICTED FAIL", "FAIL")
STATUS_RE = re.compile(r"(PREDICTED FAIL|MET|PARTIAL|OPEN|FAIL)\b")
REQ_ROW = re.compile(r"^\| ([A-Z]+-\d\d) \|")
SIM_PLACE = re.compile(r"\[(SIM-\d\d) pending\]")


def sections(text):
    """{heading: [lines]} for every "## " section, in order."""
    out, head = collections.OrderedDict(), ""
    for line in text.splitlines():
        if line.startswith("## "):
            head = line[3:].strip()
            out[head] = []
        else:
            out.setdefault(head, []).append(line)
    return out


def cells(line):
    return [c.strip() for c in line.split("|")[1:-1]]


def status_of(cell):
    m = STATUS_RE.match(cell)
    return m.group(1) if m else None


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "docs", "se", "REQUIREMENTS.md")
    text = open(path, encoding="utf-8").read()
    secs = sections(text)
    errors, notes = [], []

    # 1. requirement rows and their statuses
    status, matrix_text = {}, []
    pcb = 0
    for head, lines in secs.items():
        if head.startswith("PCB airframe"):
            pcb = sum(bool(REQ_ROW.match(l)) for l in lines)
            continue
        if not re.match(r"\d+ ", head):
            continue
        matrix_text += lines
        for line in lines:
            m = REQ_ROW.match(line)
            if not m:
                continue
            rid, c = m.group(1), cells(line)
            st = status_of(c[5]) if len(c) >= 7 else None
            if st is None:
                errors.append(f"{rid}: status '{c[5] if len(c) > 5 else ''}' is not one of {', '.join(STATUSES)}")
                continue
            if rid in status:
                errors.append(f"{rid} appears twice")
            status[rid] = st
    count = collections.Counter(status.values())

    # 2. the summary table
    summary = "\n".join(secs.get("Summary", []))
    claimed = {k: int(v) for k, v in re.findall(r"\| (MET|PARTIAL|OPEN|PREDICTED FAIL|FAIL) \| (\d+) \|", summary)}
    total = re.search(r"\| Total \| (\d+) \|", summary)
    if any(claimed.get(k, 0) != count.get(k, 0) for k in STATUSES) or not total or int(total.group(1)) != len(status):
        errors.append(f"summary table {claimed} (total {total.group(1) if total else 'missing'}) does not match the "
                      f"counts {dict(count)} (total {len(status)})")

    # 3. known deviations
    listed = {}
    for line in secs.get("Known deviations", []):
        m = REQ_ROW.match(line)
        if m:
            c = cells(line)
            listed[m.group(1)] = status_of(c[4]) if len(c) >= 6 else None
    for rid, st in listed.items():
        if rid not in status:
            errors.append(f"known deviation {rid} is not a requirement of the matrix")
        elif st != status[rid]:
            errors.append(f"known deviation {rid}: listed as {st}, the matrix says {status[rid]}")
    for rid, st in status.items():
        if st == "PREDICTED FAIL" and rid not in listed:
            errors.append(f"{rid} is PREDICTED FAIL but is not listed under Known deviations")

    # 4. failing cases of the flight simulation
    dispo = {}
    for head, lines in secs.items():
        if head.startswith("Simulation failures"):
            for line in lines:
                m = re.match(r"^\| (D-\d\d) \|", line)
                if m:
                    dispo[m.group(1)] = re.findall(r"[A-Z]+-\d\d", cells(line)[2])
    for d, reqs in dispo.items():
        for rid in reqs:
            if rid not in status:
                errors.append(f"disposition {d} names {rid}, which is not in the matrix")
            elif status[rid] == "MET":
                errors.append(f"disposition {d} names {rid}, which is MET although a simulation case fails on it")
    results = os.path.join(REPO, "sim", "deploy_sil", "out", "results.json")
    if os.path.exists(results):
        try:
            cases = json.load(open(results, encoding="utf-8"))
        except ValueError as e:
            errors.append(f"{results} could not be read: {e}")
            cases = {}
        failing = {k: str(v.get("failure", "")) for k, v in cases.items() if isinstance(v, dict) and v.get("passed") is False}
        undisposed = 0
        for case, why in failing.items():
            ds = re.findall(r"D-\d\d", why)
            if not ds:
                undisposed += 1
                errors.append(f"simulation case {case} fails with no disposition named: {why[:80]}")
            for d in ds:
                if d not in dispo:
                    undisposed += 1
                    errors.append(f"simulation case {case} names {d}, which the dispositions table does not list")
        notes.append(f"simulation: {len(failing)} failing cases, "
                     + ("each with a disposition" if not undisposed else f"{undisposed} not disposed"))
    else:
        notes.append("simulation results not found: check 4 skipped")

    # 5. places for simulation numbers
    places = sorted(set(SIM_PLACE.findall("\n".join(matrix_text) + "\n" + "\n".join(secs.get("Known deviations", [])))))
    register = os.path.join(REPO, "docs", "deploy", "DEPLOY_CORE.md")
    if os.path.exists(register):
        reg = set()
        for head, lines in sections(open(register, encoding="utf-8").read()).items():
            if "Numbers awaited from the simulations" in head:
                reg |= {m.group(1) for m in (re.match(r"^\| (SIM-\d\d) \|", l) for l in lines) if m}
        for p in places:
            if p not in reg:
                errors.append(f"{p} is marked pending but is not in the register of DEPLOY_CORE.md")
    else:
        notes.append("DEPLOY_CORE.md not found: check 5 skipped")
    notes.append(f"{len(places)} places wait for simulation numbers" + (f" ({', '.join(places)})" if places else ""))

    print(f"{len(status)} requirements: " + ", ".join(f"{k} {count.get(k, 0)}" for k in STATUSES)
          + " | summary " + ("OK" if not any(e.startswith("summary") for e in errors) else "MISMATCH")
          + f" | known deviations: {sum(1 for s in status.values() if s == 'PREDICTED FAIL')} predicted fail, "
          f"{len(listed)} listed | " + " | ".join(notes) + f" | PCB airframe rows not counted: {pcb}")
    for e in errors:
        print("ERROR:", e)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
