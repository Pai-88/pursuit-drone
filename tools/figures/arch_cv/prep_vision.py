#!/usr/bin/env python3
"""Numbers for the architecture figures arch_cv_pipeline, arch_cv_latency, arch_cv_lock, arch_ml_decision and
arch_ml_flight_models, read from the ground station code, the companion firmware, the Betaflight CLI file and the
ONNX model files.

    vision/.venv/bin/python tools/figures/arch_cv/stage_timing.py     (first: measured stage times)
    vision/.venv/bin/python tools/figures/arch_cv/prep_vision.py

Writes tools/figures/arch_cv/data/arch_vision.json. The MATLAB scripts in this folder only draw what is in it.

  config      every threshold, read by importing vision/pursuit (config.py dataclasses, identity.py IdentityConfig
              resolved against the LockConfig frame counts, facequality.py FaceQualityConfig and ReverifyPolicyConfig,
              frontend.py FrontEndConfig, and the module constants named below)
  onnx        per model file: size, input and output shapes (outputs from a run of the graph on zeros, CPU, 2
              threads), parameter count summed over the initializers, operator counts by type, and block-level
              stages with their parameters and output shapes (onnx shape inference)
  latency     the photons-to-motor-command budget: each term with its value, upper value, tag (measured, set in
              code, estimated), the arithmetic behind it and its source

Nothing is unpickled: the gallery files are read with numpy allow_pickle=False, the ONNX files with the onnx package.
"""
import dataclasses
import inspect
import json
import os
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "vision"))

import numpy as np  # noqa: E402
import onnx  # noqa: E402
import onnxruntime as ort  # noqa: E402
from onnx import numpy_helper, shape_inference  # noqa: E402

OUT = HERE / "data" / "arch_vision.json"
TIMING = HERE / "data" / "stage_timing.json"


def rel(p):
    return os.path.relpath(str(p), str(ROOT))


def r(v, n=4):
    return float(f"{v:.{n}g}")


# ================================================================================================== config ==
def read_config():
    from pursuit import config as C
    from pursuit import face as F
    from pursuit import facequality as Q
    from pursuit import frontend as FE
    from pursuit import gallery as G
    from pursuit import identity as I
    from pursuit import link as L
    from pursuit import protocol as P
    from pursuit import reid as R
    from pursuit.arbiter import Arbiter
    from pursuit.geometry import CameraModel

    cfg = C.Config()

    def dc(obj):
        d = dataclasses.asdict(obj)
        for k, v in list(d.items()):
            if isinstance(v, str) and v.startswith(str(ROOT)):
                d[k] = rel(v)
        return d

    idc = I.IdentityConfig().resolve(cfg.lock, cfg.face)
    lens = CameraModel.from_yaml(str(ROOT / "vision" / "configs" / "c04_uncalibrated.yaml")).for_frame(640, 480)
    sig = inspect.signature(G.Identity.similarity)
    arb = inspect.signature(Arbiter.__init__)
    pump = inspect.signature(L.CommandPump.__init__)
    gal = []
    for f in sorted((ROOT / "vision" / "targets").glob("*.npz")):
        d = np.load(f, allow_pickle=False)
        gal.append({"vectors": int(d["vectors"].shape[0]), "dim": int(d["vectors"].shape[1]),
                    "height_m": float(d["height_m"]) if "height_m" in d else None})
    gal.sort(key=lambda g: -g["vectors"])
    return {
        "detector": dc(cfg.detector), "face": dc(cfg.face), "body": dc(cfg.body), "tracker": dc(cfg.tracker),
        "lock": dc(cfg.lock), "control": dc(cfg.control), "link": dc(cfg.link), "source": dc(cfg.source),
        "providers": list(cfg.providers),
        "identity_resolved": dc(idc),
        "face_quality": dc(Q.FaceQualityConfig()),
        "reverify_policy": dc(Q.ReverifyPolicyConfig()),
        "face_to_body_prior": Q.FACE_TO_BODY,
        "frontend": {k: (list(v) if isinstance(v, tuple) else v) for k, v in dc(FE.FrontEndConfig()).items()},
        "companion_period_s": L.COMPANION_PERIOD_S,
        "protocol": {"version": P.PROTOCOL_VERSION, "cmd_bytes": P.CMD_SIZE, "telem_bytes": P.TELEM_SIZE},
        "scrfd": {"strides": list(F.FaceAnalyzer.STRIDES), "anchors_per_cell": F.FaceAnalyzer.NUM_ANCHORS},
        "arcface_template_112": F.ARCFACE_TEMPLATE.tolist(),
        "reid_input_hw": [R.INPUT_H, R.INPUT_W],
        "gallery_top_k": sig.parameters["top_k"].default,
        "arbiter_override_threshold": arb.parameters["override_threshold"].default,
        "pump_stale_ms": pump.parameters["stale_ms"].default,
        "identity_ttl_s": __import__("pursuit.pipeline", fromlist=["IDENTITY_TTL_S"]).IDENTITY_TTL_S,
        "c04_lens_640x480": {"fx": float(lens.fx), "fy": float(lens.fy), "tilt_deg": float(lens.tilt_deg),
                             "calibrated": bool(lens.calibrated)},
        "gallery": gal,
        "sources": ["vision/pursuit/config.py", "vision/pursuit/identity.py", "vision/pursuit/facequality.py",
                    "vision/pursuit/frontend.py", "vision/pursuit/link.py", "vision/pursuit/protocol.py",
                    "vision/pursuit/face.py", "vision/pursuit/reid.py", "vision/pursuit/gallery.py",
                    "vision/pursuit/arbiter.py", "vision/pursuit/pipeline.py",
                    "vision/configs/c04_uncalibrated.yaml", "vision/targets/*.npz (vector counts only)"],
    }


# ==================================================================================================== onnx ==
LEARNED_OPS = {"Conv", "Gemm", "MatMul", "BatchNormalization", "PRelu"}

# Block-level stages: (name, last node of the stage, in graph order). Read off the graph (Conv/Add sequence and the
# inferred shapes); every boundary node is checked to exist, and every learned initializer must land in a stage.
STAGES = {
    "scrfd": [("stem", "MaxPool_9"), ("stage 1", "Relu_30"), ("stage 2", "Relu_61"), ("stage 3", "Relu_78"),
              ("stage 4", "Relu_102"), ("neck", "Conv_154"), ("head, stride 8", "Reshape_177"),
              ("head, stride 16", "Reshape_200"), ("head, stride 32", "Reshape_223")],
    "arcface": [("stem", "PRelu_1"), ("stage 1", "Add_17"), ("stage 2", "Add_38"), ("stage 3", "Add_109"),
                ("stage 4", "Add_125"), ("embedding", "BatchNormalization_129")],
    "reid": [("stem", "MaxPool_3"), ("stage 1", "Relu_35"), ("stage 2", "Relu_77"), ("stage 3", "Relu_139"),
             ("stage 4", "Relu_171"), ("head", "BatchNormalization_176")],
}
YOLO_GROUPS = [("backbone", range(0, 11)), ("neck", range(11, 23)), ("head", range(23, 24))]
YOLO_LEVELS = [("P1/2", [0]), ("P2/4", [1, 2]), ("P3/8", [3, 4]), ("P4/16", [5, 6]), ("P5/32", [7, 8, 9, 10]),
               ("top-down P4", [11, 12, 13]), ("top-down P3", [14, 15, 16]), ("bottom-up P4", [17, 18, 19]),
               ("bottom-up P5", [20, 21, 22]), ("Detect", [23])]

MODELS = [
    ("yolo", "person detector", "vision/models/yolo11s_480x640.onnx", (1, 3, 480, 640)),
    ("scrfd", "face detector", "vision/models/buffalo_l/det_10g_fixed192.onnx", (1, 3, 192, 192)),
    ("arcface", "face embedding", "vision/models/buffalo_l/w600k_r50.onnx", (1, 3, 112, 112)),
    ("reid", "person re-identification", "vision/models/person_reid.onnx", (1, 3, 256, 128)),
]


def dims(vi):
    return [d.dim_value if d.HasField("dim_value") else (d.dim_param or None)
            for d in vi.type.tensor_type.shape.dim]


def run_zeros(path, shape):
    so = ort.SessionOptions()
    so.intra_op_num_threads = 2
    so.inter_op_num_threads = 1
    so.log_severity_level = 3
    s = ort.InferenceSession(path, sess_options=so, providers=["CPUExecutionProvider"])
    feed = {s.get_inputs()[0].name: np.zeros(shape, dtype=np.float32)}
    outs = s.run(None, feed)
    return [{"name": o.name, "shape": list(v.shape)} for o, v in zip(s.get_outputs(), outs)]


def onnx_facts(key, role, path, in_shape):
    m = onnx.load(str(ROOT / path))
    g = m.graph
    inits = {t.name: t for t in g.initializer}
    size = {t.name: int(np.prod(t.dims)) if len(t.dims) else 1 for t in g.initializer}
    float_names = {n for n, t in inits.items() if t.data_type in (onnx.TensorProto.FLOAT, onnx.TensorProto.FLOAT16)}
    learned = set()
    for n in g.node:
        if n.op_type in LEARNED_OPS:
            learned.update(i for i in n.input[1:] if i in float_names)
    n_float = sum(size[n] for n in float_names)
    n_learned = sum(size[n] for n in learned)
    n_other = sum(size[n] for n in inits if n not in float_names)

    # shape inference with the batch fixed to 1
    mm = onnx.load(str(ROOT / path))
    for i in mm.graph.input:
        if i.name in inits:
            continue
        for d, v in zip(i.type.tensor_type.shape.dim, in_shape):
            d.ClearField("dim_param")
            d.dim_value = v
    mi = shape_inference.infer_shapes(mm)
    shapes = {vi.name: dims(vi) for vi in list(mi.graph.value_info) + list(mi.graph.output) + list(mi.graph.input)}

    inputs = [{"name": i.name, "shape": dims(i)} for i in g.input if i.name not in inits]
    outs_decl = [{"name": o.name, "shape": dims(o)} for o in g.output]
    outs_run = run_zeros(str(ROOT / path), in_shape)
    ops = Counter(n.op_type for n in g.node)

    # ---------------------------------------------------------------- stages
    nodes = list(g.node)
    names = [n.name for n in nodes]
    stage_of = {}
    stages = []
    if key == "yolo":
        idx_of = {}
        for i, n in enumerate(nodes):
            mt = re.match(r"/model\.(\d+)/", n.name)
            idx_of[i] = int(mt.group(1)) if mt else None
        assert all(v is not None for v in idx_of.values()), "a YOLO node outside /model.N/"
        groups = [(nm, set(rg)) for nm, rg in YOLO_GROUPS]
        for nm, members in groups:
            sel = [i for i in range(len(nodes)) if idx_of[i] in members]
            stages.append({"name": nm, "nodes": sel})
        levels = []
        for nm, members in YOLO_LEVELS:
            sel = [i for i in range(len(nodes)) if idx_of[i] in members]
            last = sel[-1]
            levels.append({"name": nm, "modules": members,
                           "params": sum(size[t] for i in sel for t in nodes[i].input
                                         if t in learned),
                           "output": shapes.get(nodes[last].output[0]),
                           "ops": dict(Counter(nodes[i].op_type for i in sel))})
        # output of each backbone/neck level that feeds the head
        head_inputs = []
        head_first = min(i for i in range(len(nodes)) if idx_of[i] == 23)
        produced_by = {o: i for i, n in enumerate(nodes) for o in n.output}
        for i in range(head_first, len(nodes)):
            if idx_of[i] != 23:
                continue
            for t in nodes[i].input:
                j = produced_by.get(t)
                if j is not None and idx_of[j] != 23 and t not in [h["tensor"] for h in head_inputs]:
                    head_inputs.append({"tensor": t, "from_module": idx_of[j], "shape": shapes.get(t)})
    else:
        bounds = STAGES[key]
        start = 0
        for nm, last in bounds:
            assert last in names, f"{key}: boundary node {last} not in the graph"
            end = names.index(last)
            stages.append({"name": nm, "nodes": list(range(start, end + 1))})
            start = end + 1
        assert start == len(nodes), f"{key}: {len(nodes) - start} nodes after the last stage"
        levels, head_inputs = [], []

    covered = set()
    for st in stages:
        sel = st.pop("nodes")
        used = {t for i in sel for t in nodes[i].input if t in learned}
        covered |= used
        st["params"] = sum(size[t] for t in used)
        st["residual_adds"] = sum(1 for i in sel if nodes[i].op_type == "Add")
        st["convs"] = sum(1 for i in sel if nodes[i].op_type == "Conv")
        st["first_node"] = nodes[sel[0]].name
        st["last_node"] = nodes[sel[-1]].name
        st["output"] = shapes.get(nodes[sel[-1]].output[0])
        conv_out = [inits[n.input[1]].dims[0] for n in (nodes[i] for i in sel)
                    if n.op_type == "Conv" and n.input[1] in inits]
        st["max_conv_channels"] = int(max(conv_out)) if conv_out else None
        st["ops"] = dict(Counter(nodes[i].op_type for i in sel))
    assert covered == learned, f"{key}: {len(learned - covered)} learned initializers outside every stage"

    first_conv = next(n for n in nodes if n.op_type == "Conv")
    out = {
        "key": key, "role": role, "file": path, "bytes": (ROOT / path).stat().st_size,
        "producer": f"{m.producer_name} {m.producer_version}".strip(), "opset": [o.version for o in m.opset_import],
        "inputs": inputs, "outputs_declared": outs_decl, "outputs_run_on_zeros": outs_run,
        "initializers": len(g.initializer), "float_values": n_float, "learned_values": n_learned,
        "other_float_values": n_float - n_learned, "integer_values": n_other,
        "nodes": len(nodes), "ops": dict(ops.most_common()),
        "batchnorm_nodes": ops.get("BatchNormalization", 0),
        "stem_conv": {"name": first_conv.name, "weight": list(inits[first_conv.input[1]].dims)},
        "stages": stages, "levels": levels, "head_inputs": head_inputs,
    }
    if key == "scrfd":
        out["same_weights_as"] = {}
        for other in ("vision/models/buffalo_l/det_10g.onnx", "vision/models/buffalo_l/det_10g_fixed640.onnx"):
            mo = onnx.load(str(ROOT / other))
            a = {t.name: numpy_helper.to_array(t) for t in mo.graph.initializer
                 if t.data_type == onnx.TensorProto.FLOAT}
            b = {t.name: numpy_helper.to_array(t) for t in g.initializer if t.data_type == onnx.TensorProto.FLOAT}
            same = a.keys() == b.keys() and all(np.array_equal(a[k], b[k]) for k in a)
            out["same_weights_as"][other] = {"identical_float_initializers": bool(same),
                                             "input": [dims(i) for i in mo.graph.input
                                                       if i.name not in {t.name for t in mo.graph.initializer}][0],
                                             "bytes": (ROOT / other).stat().st_size}
        out["outputs_at_640"] = run_zeros(str(ROOT / "vision/models/buffalo_l/det_10g_fixed640.onnx"),
                                          (1, 3, 640, 640))
    return out


# ================================================================================================= latency ==
def latency(cfgd):
    t = json.load(open(TIMING))
    S = t["summary"]
    micro = t["microbenchmarks"]
    allf, facef = S["all_frames"], S["all_face_frames"]

    ntsc_field_ms = 1000.0 / 59.94                  # NTSC field period (59.94 fields a second)
    frame_ms = 2 * ntsc_field_ms                     # one woven frame = two fields
    fe = cfgd["frontend"]
    frame_bytes = fe["fpv_width"] * fe["fpv_height"] * 2           # YUYV: 2 bytes a pixel
    usb_iso_Bps = 3 * 1024 / 125e-6                                # USB 2.0 high-bandwidth isochronous maximum
    usb_ms = frame_bytes / usb_iso_Bps * 1e3
    msp_bytes = 6 + 2 * 4                                          # msp_v1_encode: 6 + payload; SET_RAW_RC, 4 ch
    msp_wire_ms = msp_bytes * 10 / 115200 * 1e3                    # 8N1: 10 bits a byte at 115200 baud
    serial_task_ms = 1000.0 / 500                                  # set serial_update_rate_hz = 500
    pid_ms = 1000.0 / 4000                                         # 8 kHz gyro, pid_process_denom 2
    dshot_ms = 16 / 300e3 * 1e3                                    # DShot300 frame: 16 bits at 300 kbit/s
    comp_ms = cfgd["companion_period_s"] * 1e3
    ow_ms = cfgd["control"]["one_way_default_s"] * 1e3
    vid_ms = cfgd["control"]["video_latency_s"] * 1e3
    reid1 = micro["reid_embed_many_1_boxes_ms"]["median"]
    reid3 = micro["reid_embed_many_3_boxes_ms"]["median"]

    T = []

    def term(key, group, label, nominal, upper, tag, basis, source):
        T.append({"key": key, "group": group, "label": label, "nominal_ms": r(nominal), "upper_ms": r(upper),
                  "tag": tag, "basis": basis, "source": source})

    term("exposure", "video", "exposure", ntsc_field_ms / 2, ntsc_field_ms / 2, "estimated",
         f"mean age of the light at read-out is half the exposure; exposure taken as one NTSC field, "
         f"{ntsc_field_ms:.1f} ms, the longest an analogue camera exposes", "C04 analogue camera, NTSC timing")
    term("analogue", "video", "analogue video link", frame_ms / 2, frame_ms, "estimated",
         f"the picture goes out line by line as it is read; a woven frame is complete one frame ({frame_ms:.1f} ms, "
         f"two fields) after its first line, half a frame on average for a subject at mid-height; the 5.8 GHz "
         f"radio itself adds microseconds", "NTSC timing; FrontEndConfig fpv 640 x 480 at 30 frames a second")
    term("usb", "video", "USB receiver", usb_ms, frame_ms, "estimated",
         f"{frame_bytes:,} bytes a 640 x 480 YUYV frame (FrontEndConfig.fpv_fourcc first choice); sent after the "
         f"whole frame is buffered at USB 2.0's isochronous maximum of 3 x 1024 bytes per 125 us "
         f"({usb_iso_Bps / 1e6:.1f} MB/s): {usb_ms:.1f} ms; paced over the frame interval: {frame_ms:.1f} ms; a "
         f"receiver that streams lines adds about 1 ms instead", "frontend.py FrontEndConfig; USB 2.0 timing")
    y = micro["yuyv_to_bgr_640x480_ms"]
    term("capture", "video", "capture", y["median"], y["max"], "measured",
         "YUYV to BGR conversion of a 640 x 480 frame, as a capture read does it, timed with cv2 on this laptop; "
         "the hand-over to the vision thread is a condition-variable wake (frontend.py LatestFrameCapture)",
         "tools/figures/arch_cv/stage_timing.py microbenchmarks")
    term("health", "ground", "frame health gate", allf["health"]["median"], allf["health"]["max"], "measured",
         "Timings.health, median and maximum over 250 frames", "stage_timing.json all_frames")
    term("detect", "ground", "person detector", allf["detect"]["median"],
         max(allf["detect"]["max"], 11.5), "measured",
         f"Timings.detect median over 250 frames; upper: 11.5 ms, YOLO11s on CoreML (config.py DetectorConfig "
         f"docstring, M5, 2026-11-18), above this run's maximum {allf['detect']['max']:.1f} ms; the display frames "
         f"measured 7.1 to 7.7 ms (docs/record/fig/cv_hud.json)", "stage_timing.json; config.py; cv_hud.json")
    term("track", "ground", "tracker", allf["track"]["median"], allf["track"]["max"], "measured",
         "Timings.track, median and maximum over 250 frames", "stage_timing.json all_frames")
    term("face", "ground", "face stage", facef["face"]["median"], facef["face"]["max"], "measured",
         f"Timings.face on the {facef['face']['n']} frames on which it ran (every frame unless LOCKED, then every "
         f"{cfgd['identity_resolved']['face_interval_s'] * 1e3:.0f} ms); the display frames measured 7.8 to 10.3 ms",
         "stage_timing.json all_face_frames; cv_hud.json")
    lk = allf["lock"]
    term("lock", "ground", "lock and identity", lk["median"] + reid1, lk["max"] + reid1 + reid3, "measured",
         f"Timings.lock median {lk['median']:.3f} ms (the photo runs never reach the body channel) plus one "
         f"re-identification crop, {reid1:.2f} ms (PersonReID.embed_many, 1 box); upper: the target plus 3 others in "
         f"one batch, {reid1:.2f} + {reid3:.2f} ms", "stage_timing.json all_frames and microbenchmarks")
    term("control", "ground", "target filter and follow law", allf["control"]["median"], allf["control"]["max"],
         "measured", "Timings.control (controller, status light, re-verify policy); arbiter and pump.submit "
         "follow on the same thread and are not timed", "stage_timing.json all_frames")
    term("wifi", "link", "Wi-Fi, UDP one way", ow_ms, ow_ms, "set in code",
         "ControlConfig.one_way_default_s, used until the link has measured a round trip; the deployment SIL "
         "assumes 3 ms with 2 ms of jitter", "vision/pursuit/config.py; sim/deploy_sil/README.md section 2")
    term("companion", "link", "companion, 50 Hz pass", comp_ms / 2, comp_ms, "set in code",
         f"a command waits 0 to {comp_ms:.0f} ms for the next pass of the 50 Hz loop, which reads every pending "
         f"packet at its start (link.COMPANION_PERIOD_S; main_companion.cpp PERIOD_MS)",
         "vision/pursuit/link.py; firmware/src/companion/main_companion.cpp")
    term("msp", "link", "MSP to Betaflight", msp_wire_ms + serial_task_ms / 2, msp_wire_ms + serial_task_ms,
         "set in code",
         f"MSP_SET_RAW_RC with 4 channels is {msp_bytes} bytes (msp.cpp msp_v1_encode), {msp_wire_ms:.2f} ms at "
         f"115200 baud 8N1 (FC.begin); then Betaflight's serial task at 500 Hz picks it up within "
         f"{serial_task_ms:.0f} ms (serial_update_rate_hz)",
         "firmware/src/companion/msp.cpp, main_companion.cpp; docs/deploy/betaflight_matrix1s.txt")
    term("betaflight", "link", "Betaflight to the motors", pid_ms / 2 + dshot_ms, 2 * pid_ms + dshot_ms,
         "estimated",
         f"the new stick value reaches the next PID pass of the {1000 / pid_ms:.0f} Hz loop (8 kHz gyro, "
         f"pid_process_denom 2), then a DShot300 frame, 16 bits in {dshot_ms * 1e3:.0f} us; upper: one more "
         f"scheduler pass for the receiver task. Any RC smoothing (not set in the CLI file) is a filter lag after "
         f"this and is not counted", "docs/deploy/betaflight_matrix1s.txt")

    nominal = sum(x["nominal_ms"] for x in T)
    upper = sum(x["upper_ms"] for x in T)
    video_nom = sum(x["nominal_ms"] for x in T if x["group"] == "video")
    video_up = sum(x["upper_ms"] for x in T if x["group"] == "video")
    video_stream = ntsc_field_ms / 2 + frame_ms / 2 + 1.0 + y["median"]
    ground_nom = sum(x["nominal_ms"] for x in T if x["group"] == "ground")
    code_model = vid_ms + ground_nom + sum(x["nominal_ms"] for x in T if x["group"] == "link")
    return {
        "requirement_ms": 150.0,
        "requirement": "docs/se/REQUIREMENTS.md VIS-03: end-to-end latency from camera frame to motor command "
                       "below 150 ms (status OPEN)",
        "terms": T,
        "total_nominal_ms": r(nominal), "total_upper_ms": r(upper),
        "video_nominal_ms": r(video_nom), "video_upper_ms": r(video_up), "video_streamed_ms": r(video_stream),
        "video_latency_s_in_code_ms": vid_ms,
        "ground_nominal_ms": r(ground_nom),
        "total_with_code_video_ms": r(code_model),
        "fc_response_s": cfgd["control"]["fc_response_s"],
        "note_upper": "upper total adds every term at its upper value at once: a bound, not an observed latency",
        "timing_measured_at": t["measured_at"], "timing_providers": t["providers"],
    }


def main():
    cfgd = read_config()
    out = {"config": cfgd,
           "onnx": [onnx_facts(*m) for m in MODELS],
           "latency": latency(cfgd)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
        fh.write("\n")
    for m in out["onnx"]:
        print(f"{m['key']:8} {m['bytes'] / 1e6:7.2f} MB  learned {m['learned_values']:>11,}  float "
              f"{m['float_values']:>11,}  in {m['inputs'][0]['shape']}  out {[o['shape'] for o in m['outputs_run_on_zeros']]}")
        for s in m["stages"]:
            print(f"     {s['name']:18} {s['params']:>11,}  adds {s['residual_adds']:2d}  convs {s['convs']:2d}  "
                  f"out {s['output']}")
    L = out["latency"]
    for x in L["terms"]:
        print(f"  {x['label']:30} {x['nominal_ms']:7.3f} {x['upper_ms']:7.3f}  {x['tag']}")
    print("total", L["total_nominal_ms"], L["total_upper_ms"], "video", L["video_nominal_ms"],
          L["video_streamed_ms"], "code video", L["video_latency_s_in_code_ms"], "with code video",
          L["total_with_code_video_ms"])
    print(f"wrote {rel(OUT)}")


if __name__ == "__main__":
    main()
