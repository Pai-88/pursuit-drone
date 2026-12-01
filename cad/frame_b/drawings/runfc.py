#!/usr/bin/env python3
"""Dev runner: one script in the FreeCAD GUI binary on the offscreen Qt platform, hard timeout, stdout discarded.
usage: runfc.py script.py [timeout_s]"""
import subprocess, sys, os, time
FC = "/Applications/FreeCAD.app/Contents/MacOS/FreeCAD"
script = os.path.abspath(sys.argv[1])
to = float(sys.argv[2]) if len(sys.argv) > 2 else 175.0
env = dict(os.environ); env["QT_QPA_PLATFORM"] = "offscreen"
here = os.path.dirname(os.path.abspath(__file__))
err = open(os.path.join(here, os.path.basename(script) + ".err.log"), "w")
r = subprocess.run(["pgrep", "-f", "bin/freecad .*" + script], capture_output=True, text=True)
if r.stdout.strip():
    print("runfc: an instance is already running, refusing"); sys.exit(2)
t0 = time.time()
p = subprocess.Popen([FC, script], stdout=subprocess.DEVNULL, stderr=err, env=env, cwd=here)
def alive():
    if p.poll() is None:
        return True
    r = subprocess.run(["pgrep", "-f", "bin/freecad .*" + script], capture_output=True, text=True)
    return bool(r.stdout.strip())
status = "exited"
while alive():
    if time.time() - t0 > to:
        status = "TIMEOUT-killed"
        subprocess.run(["pkill", "-9", "-f", "bin/freecad .*" + script])
        try: p.kill()
        except Exception: pass
        break
    time.sleep(0.5)
print("runfc: %s after %.1f s, launcher rc=%s" % (status, time.time() - t0, p.poll()))
