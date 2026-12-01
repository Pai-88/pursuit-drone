"""CPU gate of the campaign. A job claims its ranks before it starts and holds them until it ends, so that two
launches in the same moment cannot both pass (a count of running solver processes misses a job that is still
meshing, decomposing or mapping fields).

    python3 gate.py acquire --case DIR --np N --kind wedge|3d --holder PID
        blocks until the ranks are free, then claims them (exit 0); exit 3 if another live job holds or waits for DIR
    python3 gate.py release --holder PID
    python3 gate.py status

Budget, checked under one exclusive lock (tools/gate.lock):
  ranks in use = live claims + solver and mesher processes inside this campaign's folder whose case is not claimed
  (runs started before this gate);
  in use + N <= tools/max_ranks (default 6);
  while a 3D job runs or waits and tools/reserve_3d exists, wedge jobs keep to max_ranks minus that reserve;
  no wedge job starts while a 3D job waits; waiting jobs of one kind start in the order of tools/priority.txt
  (cases not listed come after, oldest wait first).
A claim or wait whose holder process has ended is dropped. A waiting 3D job also writes tools/3d_waiting.gate<PID>,
which the older wedge gates obey. Wedge cases listed in tools/preemptible.txt only fill idle cores: a 3D job that
cannot start stops them (logged in tools/gate/preempted.log) and they run again later.
"""
import argparse
import fcntl
import json
import os
import random
import signal
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(TOOLS, "gate")
LOCK = os.path.join(TOOLS, "gate.lock")
PROC_CACHE = os.path.join(STATE, "procs.cache")
PROC_TTL = 20.0


def read_int(name, default):
    try:
        return int(open(os.path.join(TOOLS, name)).read().split()[0])
    except (OSError, ValueError, IndexError):
        return default


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def rm(path):
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


def write(path, d):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(d, f)
    os.replace(tmp, path)


def entries():
    out = []
    for f in os.listdir(STATE):
        if not f.endswith(".json"):
            continue
        p = os.path.join(STATE, f)
        try:
            d = json.load(open(p))
        except (OSError, ValueError):
            continue
        if alive(int(d["holder"])):
            out.append(d)
        else:
            rm(p)
            rm(os.path.join(TOOLS, "3d_waiting.gate%d" % int(d["holder"])))
    return out


def procs():
    """Solver and mesher processes with their working folders (one ps and one lsof call, cached for PROC_TTL s)."""
    try:
        c = json.load(open(PROC_CACHE))
        if time.time() - c["t"] < PROC_TTL:
            return c["procs"]
    except (OSError, ValueError, KeyError):
        pass
    ps = subprocess.run(["ps", "-Ao", "pid=,comm=,args="], capture_output=True, text=True).stdout.splitlines()
    found = {}
    for line in ps:
        parts = line.split(None, 2)
        if len(parts) < 2:
            continue
        name = os.path.basename(parts[1])
        if name in ("simpleFoam", "pimpleFoam", "snappyHexMesh"):
            found[parts[0]] = dict(pid=int(parts[0]), name=name, cwd=None,
                                   parallel="-parallel" in (parts[2] if len(parts) > 2 else ""))
    if found:
        q = subprocess.run(["lsof", "-a", "-d", "cwd", "-Fpn", "-p", ",".join(found)], capture_output=True,
                           text=True).stdout.splitlines()
        cur = None
        for line in q:
            if line.startswith("p"):
                cur = line[1:]
            elif line.startswith("n") and cur in found:
                found[cur]["cwd"] = os.path.realpath(line[1:])
    out = list(found.values())
    write(PROC_CACHE, dict(t=time.time(), procs=out))
    return out


def usage(ents):
    claims = [e for e in ents if e["state"] == "claim"]
    claimed = {e["case"] for e in claims}
    mine = os.path.dirname(TOOLS) + os.sep              # the budget is this campaign's ranks, not other users' runs
    free = [p for p in procs() if p["cwd"] not in claimed and (p["cwd"] or "").startswith(mine)]
    used = sum(e["np"] for e in claims) + len(free)
    used_wedge = (sum(e["np"] for e in claims if e["kind"] == "wedge")
                  + sum(1 for p in free if p["name"] in ("simpleFoam", "pimpleFoam") and not p["parallel"]))
    active3d = (any(e["kind"] == "3d" for e in ents)
                or any(p["parallel"] or p["name"] == "snappyHexMesh" for p in free))
    return used, used_wedge, active3d, free


def priority(case):
    try:
        names = [l.strip() for l in open(os.path.join(TOOLS, "priority.txt")) if l.strip() and not l.startswith("#")]
    except OSError:
        names = []
    b = os.path.basename(case)
    return names.index(b) if b in names else len(names)


def preemptible():
    """Wedge cases that only fill idle cores (tools/preemptible.txt): a waiting 3D job stops them."""
    try:
        return {l.strip() for l in open(os.path.join(TOOLS, "preemptible.txt")) if l.strip() and not l.startswith("#")}
    except OSError:
        return set()


def preempt(others, deficit):
    """Stop the solver of idle-fill wedge runs, lowest priority and newest first, until deficit ranks are freed.
    The stopped run reports FAIL and releases its claim; it is queued again later (tools/gate/preempted.log)."""
    names = preemptible()
    cand = [e for e in others if e["state"] == "claim" and e["kind"] == "wedge" and os.path.basename(e["case"]) in names]
    cand.sort(key=lambda e: (-priority(e["case"]), -e.get("at", 0)))
    if not cand:
        return
    rm(PROC_CACHE)                                        # a fresh process list
    live = procs()
    freed = 0
    for e in cand:
        if freed >= deficit:
            break
        pids = [p["pid"] for p in live if p["cwd"] == e["case"] and p["name"] in ("simpleFoam", "pimpleFoam")]
        for pid in pids:
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        if pids:
            freed += e["np"]
            with open(os.path.join(STATE, "preempted.log"), "a") as f:
                f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), os.path.basename(e["case"])))


def acquire(case, np_, kind, holder):
    case = os.path.realpath(case)
    os.makedirs(STATE, exist_ok=True)
    me = os.path.join(STATE, "%d.json" % holder)
    marker = os.path.join(TOOLS, "3d_waiting.gate%d" % holder)
    since = time.time()
    while True:
        with open(LOCK, "a") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            others = [e for e in entries() if int(e["holder"]) != holder]
            if any(e["case"] == case for e in others):
                rm(me)
                rm(marker)
                print("BUSY %s" % case)
                return 3
            maxr = read_int("max_ranks", 6)
            res = read_int("reserve_3d", 0)
            used, used_w, active3d, _ = usage(others)
            first = True
            if kind == "3d":
                mine = (priority(case), since)
                first = all(mine <= (priority(e["case"]), e["since"])
                            for e in others if e["kind"] == "3d" and e["state"] == "wait")
                ok = first and used + np_ <= maxr
                if first and not ok:
                    preempt(others, used + np_ - maxr)
            else:
                waits3d = [e for e in others if e["kind"] == "3d" and e["state"] == "wait"]
                mine = (priority(case), since)
                first = all(mine <= (priority(e["case"]), e["since"])
                            for e in others if e["kind"] == "wedge" and e["state"] == "wait")
                cap = maxr - res if active3d else maxr
                ok = not waits3d and first and used + np_ <= maxr and used_w + np_ <= cap
            write(me, dict(case=case, np=np_, kind=kind, holder=holder, state="claim" if ok else "wait",
                           since=since, at=time.time()))
            if kind == "3d" and not ok:
                open(marker, "w").close()
            else:
                rm(marker)
        if ok:
            print("GATE %s np %d in use %d of %d" % (case, np_, used + np_, maxr))
            return 0
        time.sleep((15 if first else 60) + random.uniform(0, 5))


def release(holder):
    os.makedirs(STATE, exist_ok=True)
    with open(LOCK, "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        rm(os.path.join(STATE, "%d.json" % holder))
        rm(os.path.join(TOOLS, "3d_waiting.gate%d" % holder))


def status():
    os.makedirs(STATE, exist_ok=True)
    with open(LOCK, "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        ents = entries()
        used, used_w, active3d, free = usage(ents)
    print("in use %d of %d (wedge %d), 3D active %s" % (used, read_int("max_ranks", 6), used_w, active3d))
    for e in sorted(ents, key=lambda e: (e["state"], priority(e["case"]), e["since"])):
        print("  %-5s %-4s np %d  %-28s since %s" % (e["state"], e["kind"], e["np"], os.path.basename(e["case"]),
                                                     time.strftime("%H:%M:%S", time.localtime(e["since"]))))
    for p in free:
        print("  unclaimed %s %d %s%s" % (p["name"], p["pid"], os.path.basename(p["cwd"] or "?"),
                                          " (parallel)" if p["parallel"] else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["acquire", "release", "status"])
    ap.add_argument("--case")
    ap.add_argument("--np", type=int, default=1)
    ap.add_argument("--kind", choices=["wedge", "3d"], default="wedge")
    ap.add_argument("--holder", type=int, default=os.getppid())
    a = ap.parse_args()
    if a.what == "acquire":
        sys.exit(acquire(a.case, a.np, a.kind, a.holder))
    if a.what == "release":
        release(a.holder)
    else:
        status()


if __name__ == "__main__":
    main()
