"""Rewrite controlDict, fvSchemes and fvSolution of a meshed 3D case from its current spec, leaving the mesh and the
fields alone (gen3d.py itself deletes the case folder first).

    AERO_FINAL=1 python3 specs.py <case>; python3 refresh_dicts.py <case> [ranks]

The dictionaries are generated in a scratch folder and moved in one by one, atomically.
"""
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gen3d  # noqa: E402


def main(case, ranks=None):
    spec = json.load(open(os.path.join(ROOT, "specs", case + ".json")))
    spec.pop("mesh_from", None)                     # the mesh stays where it is
    tmp = tempfile.mkdtemp(prefix="dicts_")
    try:
        spec["case"] = os.path.join(tmp, case)
        sp = os.path.join(tmp, "spec.json")
        json.dump(spec, open(sp, "w"))
        gen3d.main(sp)
        for f in ("controlDict", "fvSchemes", "fvSolution"):
            dst = os.path.join(ROOT, case, "system", f)
            shutil.copy(os.path.join(spec["case"], "system", f), dst + ".tmp")
            os.replace(dst + ".tmp", dst)
        if ranks:
            p = os.path.join(ROOT, case, "system", "decomposeParDict")
            s = open(p).read()
            open(p + ".tmp", "w").write(re.sub(r"numberOfSubdomains\s+\d+;", "numberOfSubdomains %d;" % ranks, s))
            os.replace(p + ".tmp", p)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("dictionaries refreshed:", case)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else None)
