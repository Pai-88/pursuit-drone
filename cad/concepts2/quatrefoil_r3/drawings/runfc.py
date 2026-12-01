#!/usr/bin/env python3
"""Runner: one script in the FreeCAD GUI binary on the offscreen Qt platform (no window), hard timeout, stdout discarded.
Refuses to start while any FreeCAD GUI process runs. With WINCHECK set to a window-list program, it polls the window
server while the script runs and kills the process if a FreeCAD window ever comes on screen.
usage: runfc.py script.py [timeout_s]"""
import subprocess, sys, os, time
FC = "/Applications/FreeCAD.app/Contents/MacOS/FreeCAD"
script = os.path.abspath(sys.argv[1])
to = float(sys.argv[2]) if len(sys.argv) > 2 else 175.0
env = dict(os.environ); env["QT_QPA_PLATFORM"] = "offscreen"
here = os.path.dirname(os.path.abspath(__file__))
err = open(os.path.join(here, os.path.basename(script) + ".err.log"), "w")
r = subprocess.run(["pgrep", "-f", "MacOS/FreeCAD"], capture_output=True, text=True)
if r.stdout.strip():
    print("runfc: a FreeCAD process is already running, refusing"); sys.exit(2)
wincheck = os.environ.get("WINCHECK")
t0 = time.time()
p = subprocess.Popen([FC, script], stdout=subprocess.DEVNULL, stderr=err, env=env, cwd=here)
def alive():
    if p.poll() is None:
        return True
    r = subprocess.run(["pgrep", "-f", "MacOS/FreeCAD .*" + script], capture_output=True, text=True)
    return bool(r.stdout.strip())
def kill():
    subprocess.run(["pkill", "-9", "-f", "MacOS/FreeCAD .*" + script])
    try: p.kill()
    except Exception: pass
status, polls, seen = "exited", 0, 0
while alive():
    if time.time() - t0 > to:
        status = "TIMEOUT-killed"; kill(); break
    if wincheck:
        w = subprocess.run([wincheck], capture_output=True, text=True).stdout; polls += 1
        seen += w.count("FREECAD_WINDOW")
        if "onscreen=true" in w:
            status = "WINDOW-ON-SCREEN-killed"; kill(); print(w); break
    time.sleep(1.0)
print("runfc: %s after %.1f s, launcher rc=%s, window polls %d, FreeCAD windows listed %d" % (status, time.time() - t0, p.poll(), polls, seen))
