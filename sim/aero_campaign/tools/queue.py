"""Run shell jobs with at most N at once; one line per job start and end in the queue log.

    python3 queue.py LOG N "cmd 1" "cmd 2" ...
    python3 queue.py LOG N -f jobs.txt          (one command per line)
"""
import subprocess
import sys
import time


def main():
    log, nmax = sys.argv[1], int(sys.argv[2])
    if sys.argv[3] == "-f":
        jobs = [l.strip() for l in open(sys.argv[4]) if l.strip() and not l.startswith("#")]
    else:
        jobs = sys.argv[3:]
    running = []

    def note(s):
        with open(log, "a") as f:
            f.write(time.strftime("%H:%M:%S ") + s + "\n")
    note(f"queue start: {len(jobs)} jobs, {nmax} at once")
    while jobs or running:
        while jobs and len(running) < nmax:
            cmd = jobs.pop(0)
            p = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                 executable="/bin/zsh")
            running.append((p, cmd, time.time()))
            note("start  " + cmd)
        for item in list(running):
            p, cmd, t0 = item
            if p.poll() is not None:
                out = (p.stdout.read() or "").strip().splitlines()
                note("end    %s  (%.1f min)  %s" % (cmd, (time.time() - t0) / 60, out[-1] if out else ""))
                running.remove(item)
        time.sleep(5)
    note("queue done")


if __name__ == "__main__":
    main()
