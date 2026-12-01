"""Build docs/se/FMEA.md from docs/se/fmea.csv: RPN = S x O x D, ranked, with the hazard list and scales.

Checks, each a reason to exit 1 before anything is written: every row has a known hazard, scores from 1 to 10 and a
known status; IDs are unique; and every row of the build is tied to a requirement of docs/se/REQUIREMENTS.md whose
status it may not exceed (a row is MET only if its requirement is MET, and a PREDICTED FAIL requirement makes its
rows PREDICTED FAIL too). Rows with status PCB belong to the PCB airframe: listed last, not ranked or counted.

Usage:  python3 tools/fmea_report.py
"""
import csv
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(REPO, "docs", "se", "fmea.csv")
OUT = os.path.join(REPO, "docs", "se", "FMEA.md")
REQ = os.path.join(REPO, "docs", "se", "REQUIREMENTS.md")
STATUSES = ("MET", "PARTIAL", "OPEN", "PREDICTED FAIL")
HAZ = {"H1": "Injury from a spinning prop", "H2": "Uncontrolled flight (flyaway, wrong steering)",
       "H3": "Battery fire or damage", "H4": "Loss of control and fall", "H5": "Privacy harm (wrong person, no consent)"}


def requirement_status():
    """{ID: status} from the numbered sections of REQUIREMENTS.md (the PCB airframe section left out)."""
    out, counted = {}, False
    for line in open(REQ, encoding="utf-8").read().splitlines():
        if line.startswith("## "):
            counted = bool(re.match(r"## \d+ ", line))
            continue
        m = re.match(r"^\| ([A-Z]+-\d\d) \|", line)
        if counted and m:
            cell = [c.strip() for c in line.split("|")[1:-1]][5]
            st = re.match(r"(PREDICTED FAIL|MET|PARTIAL|OPEN|FAIL)\b", cell)
            out[m.group(1)] = st.group(1) if st else cell
    return out


allrows = list(csv.DictReader(open(CSV, encoding="utf-8")))
errors = []
seen = set()
for r in allrows:
    if r["id"] in seen:
        errors.append(f"{r['id']} appears twice")
    seen.add(r["id"])
    for k in ("S", "O", "D"):
        if not r[k].isdigit() or not 1 <= int(r[k]) <= 10:
            errors.append(f"{r['id']}: {k} = {r[k]!r} is not a score from 1 to 10")
    if r["status"] != "PCB":
        if r["hazard"] not in HAZ:
            errors.append(f"{r['id']}: unknown hazard {r['hazard']}")
        if r["status"] not in STATUSES:
            errors.append(f"{r['id']}: unknown status {r['status']}")
if errors:
    sys.exit("fmea_report.py:\n  " + "\n  ".join(errors))
for r in allrows:
    r["RPN"] = int(r["S"]) * int(r["O"]) * int(r["D"])
rows = [r for r in allrows if r["status"] != "PCB"]  # status PCB = PCB airframe row: listed last, not ranked or counted
pcb = [r for r in allrows if r["status"] == "PCB"]

reqs = requirement_status()
for r in rows:
    st = reqs.get(r["req"])
    if st is None:
        errors.append(f"{r['id']}: requirement {r['req']} is not in REQUIREMENTS.md")
    elif r["status"] == "MET" and st != "MET":
        errors.append(f"{r['id']} is MET but its requirement {r['req']} is {st}")
    elif st == "PREDICTED FAIL" and r["status"] != "PREDICTED FAIL":
        errors.append(f"{r['id']} is {r['status']} but its requirement {r['req']} is PREDICTED FAIL")
if errors:
    sys.exit("fmea_report.py: the FMEA and REQUIREMENTS.md disagree:\n  " + "\n  ".join(errors))

out = ["# PURSUIT-1 hazard analysis and FMEA", "",
       'Document PUR-SE-002, revision E, 30 November 2026. Generated from docs/se/fmea.csv by tools/fmea_report.py.', "",
       'Configuration: the final build of 23 November 2026 (docs/deploy/DEPLOY_CORE.md, docs/BUILD.md, docs/deploy/ORDER_LEAN.md release e): Betaflight on the Matrix 1S 4IN1 (no video transmitter), the XIAO companion as the safety computer with the Pololu 3417 front time-of-flight sensor, the MaixCAM Lite as the vision computer, two GNB 1050 mAh LiHV packs each behind its own 20 A (spec) fuse on carrier rev A, release e, with a 1320 uF (spec) bank, the four lip-duct guards of the Quatrefoil r3 frame, the LiteRadio 3. No rear range sensor and no status light: carrier rev A has no pad for either.', "",
       "Changes from revision D: carrier release d to release e. F-47 (the fuses' clearing times) and F-51 (the MaixCAM's ideal diode Q10 in place of the DSL34, circuits c12 and c13) re-pointed; scores are unchanged.", "",
       "Changes from revision C: rows re-based from the frame B build (one P30B, a blade fuse at an XT30, tab welds, a strap and a snap-latched canopy) to the final build: F-12, F-13, F-14, F-32, F-33, F-43, F-44, F-46 and F-47 (the packs, the A30 leads, the carrier's fuses and bank, the cap); controls, causes and actions re-pointed from frame B to the sections of BUILD.md and DEPLOY_CORE.md that now cover them (F-01, F-02, F-15, F-25, F-31, F-37, F-38, F-39, F-41, F-45, F-51, F-52, F-54, F-56). F-13 and F-46 move to OPEN with SAF-08 and STR-07. Scores are unchanged; they are revised when the simulation numbers (DEPLOY_CORE.md section 11) and the bench gates arrive.", "",
       "Status follows the linked requirement: a row is MET only if its requirement is MET by its stated method (host "
       "tests close H), nothing on hardware is MET, and a requirement predicted to fail makes its rows PREDICTED FAIL. "
       "Figures carry the tags of docs/se/REQUIREMENTS.md: (spec), (calc), (sim), (est).", "",
       "## Scales", "",
       "| Score | Severity S | Occurrence O | Detection D (before harm) |", "|---|---|---|---|",
       "| 9 to 10 | Injury or fire | More than 1 in 10 flights | Not detectable before it happens |",
       "| 7 to 8 | Crash, aircraft lost or destroyed | 1 in 10 to 1 in 100 | Detected only in flight |",
       "| 4 to 6 | Damage or mission failure | 1 in 100 to 1 in 1000 | Detected by a bench or pre-flight check |",
       "| 1 to 3 | Nuisance | Rarer | Detected automatically by a test or the firmware |", "",
       "RPN = S x O x D. Action threshold: RPN >= 80 or S >= 9 with no MET control.", "",
       "## Hazards", "", "| ID | Hazard | Failure modes |", "|---|---|---|"]
for h, txt in HAZ.items():
    out.append(f"| {h} | {txt} | {', '.join(r['id'] for r in sorted(rows, key=lambda r: r['id']) if r['hazard'] == h)} |")
out += ["", "## FMEA (ranked by RPN)", "",
        "| ID | Item | Failure mode | Effect | Cause | S | O | D | RPN | Current controls | Action | Req | Status |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in sorted(rows, key=lambda r: (-r["RPN"], -int(r["S"]), r["id"])):
    flag = " **" if r["RPN"] >= 80 or (int(r["S"]) >= 9 and r["status"] != "MET") else ""
    out.append(f"| {r['id']}{flag} | {r['item']} | {r['failure_mode']} | {r['effect']} | {r['cause']} | {r['S']} | {r['O']} | "
               f"{r['D']} | {r['RPN']} | {r['controls']} | {r['action']} | {r['req']} | {r['status']} |")
act = [r for r in rows if r["RPN"] >= 80 or (int(r["S"]) >= 9 and r["status"] != "MET")]
out += ["", "## PCB airframe (not part of the deployment build)", "",
        "These rows apply to the rev E.1 PCB airframe and are unchanged from revision A. They are left out of the ranking, the hazard list and the counts above.", "",
        "| ID | Item | Failure mode | Effect | Cause | S | O | D | RPN | Current controls | Action | Req |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in pcb:
    out.append(f"| {r['id']} | {r['item']} | {r['failure_mode']} | {r['effect']} | {r['cause']} | {r['S']} | {r['O']} | {r['D']} | {r['RPN']} | {r['controls']} | {r['action']} | {r['req']} |")
out += ["", f"Rows marked ** in the ranked table need action before free flight: {len(act)} of {len(rows)} "
        f"({', '.join(r['id'] for r in sorted(act, key=lambda r: (-r['RPN'], r['id'])))})."]
open(OUT, "w", encoding="utf-8").write("\n".join(out) + "\n")
print(len(rows), "rows;", len(act), "need action; top:",
      [(r["id"], r["RPN"]) for r in sorted(rows, key=lambda r: (-r["RPN"], r["id"]))[:5]],
      "| statuses:", {s: sum(r["status"] == s for r in rows) for s in STATUSES},
      "| PCB airframe rows not ranked:", len(pcb))
