"""Reads OpenFOAM output of rotor_model cases and writes the tables the figures and RESULTS.md use. Arithmetic on
solver output only (coefficients, averages, interpolation between runs); no physics is computed here.

    python3 collect.py CASE [CASE ...]      -> prints one line per case, writes cases/<CASE>/convergence.csv

Per case, from OpenFOAM's own output:
  thrust T (N)         log.simpleFoam "Effective lift" (rotorDisk, after rhoRef), every iteration; last value
  T, Q, P at writes    postProcessing/loads_r1/0/volFieldValue.dat: volIntegrate of rotorT_r1, rotorQ_r1, rotorP_r1
                       (exprField of the written r1:rotorForce field: thrust along +z, torque about +z, -Q omega)
  swirl                postProcessing/swirl_r1/0/volFieldValue.dat: mean tangential velocity in r1_dn
                       (anticlockwise about +z positive)
  residuals            postProcessing/residuals/0/solverInfo.dat (initial residuals)
Coefficients (UIUC convention): CT = T/(rho n^2 D^4), CP = P/(rho n^3 D^5), FM = CT^1.5/(sqrt(pi/2) CP), rho 1.2.
Convergence: thrust change over the last 200 iterations, relative to the last value.
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RHO = 1.2


def table(fn):
    rows = []
    if not os.path.exists(fn):
        return rows
    for line in open(fn):
        if line.startswith("#") or not line.strip():
            continue
        line = line.replace("(", " ").replace(")", " ")
        rows.append([float(x) if re.match(r"^[-+0-9.eE]+$", x) else x for x in line.split()])
    return rows


def series(case, fo, fn):
    """Rows of postProcessing/<fo>/<start>/<fn> over every restart folder, by first column, later files winning."""
    d = os.path.join(case, "postProcessing", fo)
    rows = {}
    if os.path.isdir(d):
        for t in sorted(os.listdir(d), key=lambda x: float(x) if re.match(r"^[0-9.eE+-]+$", x) else -1):
            for r in table(os.path.join(d, t, fn)):
                rows[r[0]] = r
    return [rows[k] for k in sorted(rows)]


def lift_history(case):
    T = []
    for line in open(os.path.join(case, "log.simpleFoam")):
        if "Effective lift" in line:
            T.append(float(line.split("=")[1]))
    return T


def case_result(name):
    case = os.path.join(ROOT, "cases", name)
    cj = json.load(open(os.path.join(case, "case.json")))
    rt = cj["rotor_test"]
    rpm_signed = cj["rotors_out"][0]["rpm"]
    R, n = rt["R"], abs(rpm_signed) / 60.0
    D = 2 * R
    T_log = lift_history(case)
    loads = series(case, "loads_r1", "volFieldValue.dat")
    swirl = series(case, "swirl_r1", "volFieldValue.dat")
    res = series(case, "residuals", "solverInfo.dat")
    out = dict(case=name, prop=rt["prop"], rpm=rpm_signed, level=rt["level"], h=rt["h"], R=R,
               iters=len(T_log), T_log=T_log[-1] if T_log else float("nan"))
    if len(T_log) > 200:
        out["dT200"] = (T_log[-1] - T_log[-201]) / T_log[-1] if T_log[-1] else float("nan")
    if loads:
        it, T, Q, P = loads[-1][:4]
        out.update(it_loads=int(it), T=T, Q=Q, P=P, CT=T / (RHO * n ** 2 * D ** 4), CP=P / (RHO * n ** 3 * D ** 5))
        out["FM"] = (out["CT"] ** 1.5 / (math.sqrt(math.pi / 2) * out["CP"]) if out["CP"] > 0 and out["CT"] > 0
                     else float("nan"))
        if len(loads) > 2:
            out["dP_last_write"] = (loads[-1][3] - loads[-2][3]) / loads[-1][3] if loads[-1][3] else float("nan")
    if swirl:
        out["swirl_dn"] = swirl[-1][1]
    with open(os.path.join(case, "convergence.csv"), "w") as f:
        f.write("iteration,thrust_N,res_Ux,res_Uy,res_Uz,res_k,res_omega,res_p\n")
        for i, t in enumerate(T_log):
            r = res[i] if i < len(res) else None
            if r:
                f.write("%d,%.9g,%s\n" % (i + 1, t, ",".join("%.6g" % r[j] for j in (2, 5, 8, 13, 18, 23))))
            else:
                f.write("%d,%.9g,,,,,,\n" % (i + 1, t))
    return out


if __name__ == "__main__":
    for c in sys.argv[1:]:
        r = case_result(c)
        print(json.dumps(r))
