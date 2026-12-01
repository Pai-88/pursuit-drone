"""Mesh cad/frame_b/out/frame_only.step with the reference setting of sim/fe (0.3 to 1.2 mm, C3D10) into work/.

The size is the one sim/fe settled on: the bundled SPOOLES solver stops on finer meshes of this frame (sim/fe/README.md
section 1). The mesh statistics are compared with sim/fe/work/frame_main_mesh.json when that file exists.
"""
import json
import os

import xcommon as x
import mesh_frame                      # sim/fe, read only: writes to c.WORK, which xcommon points at sim/fe_extra/work


def main():
    mesh_frame.main(x.TAG)
    mine = json.load(open(os.path.join(x.WORK, f"frame_{x.TAG}_mesh.json")))
    ref_f = os.path.join(x.FE_DIR, "work", f"frame_{x.TAG}_mesh.json")
    cmp = {"this_mesh": {k: mine[k] for k in ("nodes", "elements_C3D10", "volume_mm3", "mass_g", "quality_p01")}}
    if os.path.exists(ref_f):
        ref = json.load(open(ref_f))
        cmp["sim_fe_mesh"] = {k: ref[k] for k in ("nodes", "elements_C3D10", "volume_mm3", "mass_g", "quality_p01")}
    x.jdump(cmp, "mesh_compare.json")
    x.log(cmp)
    if mine["nodes"] > 376000:
        raise SystemExit("mesh above about 375 000 nodes: the bundled SPOOLES may stop (sim/fe/README.md section 1)")


if __name__ == "__main__":
    main()
