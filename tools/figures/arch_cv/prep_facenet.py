#!/usr/bin/env python3
"""Layer table of the face-embedding network trained here, for arch_ml_facenet.

    ml/.venv/bin/python tools/figures/arch_cv/prep_facenet.py

Writes tools/figures/arch_cv/data/arch_facenet.json.

The network is the Embedder class of ml/train_face_embed.py, built with the classifier width found in the checkpoint
and loaded from ml/runs/face_embed.pt the way the repository loads it (tools/figures/record/prep_ml.py:
torch.load(..., map_location="cpu", weights_only=True), which accepts tensors only, then load_state_dict with
strict matching). One forward pass of a zero image of the training size (3 x 62 x 47, ml/runs/history.json
dataset.image_shape, channels first) records every layer's output shape; parameters are counted per layer from the module and checked
against the checkpoint and history.json.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "ml"))

import torch  # noqa: E402

torch.set_num_threads(2)

import train_face_embed as tfe  # noqa: E402

WEIGHTS = ROOT / "ml" / "runs" / "face_embed.pt"
HISTORY = ROOT / "ml" / "runs" / "history.json"
OUT = HERE / "data" / "arch_facenet.json"


def describe(mod):
    t = type(mod).__name__
    if t == "Conv2d":
        return f"Conv {mod.kernel_size[0]} x {mod.kernel_size[1]}, {mod.in_channels} to {mod.out_channels}, " \
               f"padding {mod.padding[0]}"
    if t == "BatchNorm2d":
        return f"batch norm, {mod.num_features}"
    if t == "ReLU":
        return "ReLU"
    if t == "MaxPool2d":
        return f"max pool {mod.kernel_size}"
    if t == "AdaptiveAvgPool2d":
        return "global average pool"
    if t == "Linear":
        return f"linear, {mod.in_features} to {mod.out_features}"
    return t


def main():
    H = json.load(open(HISTORY))
    sd = torch.load(WEIGHTS, map_location="cpu", weights_only=True)
    n_classes, emb = sd["head.weight"].shape
    assert emb == tfe.EMB_DIM, "checkpoint embedding width differs from train_face_embed.EMB_DIM"
    model = tfe.Embedder(n_classes=int(n_classes))
    model.load_state_dict(sd, strict=True)
    model.eval()

    c, h, w = H["dataset"]["image_shape"]           # (3, 62, 47): channels first, as the network takes it
    rows = []
    hooks = []
    for name, mod in model.named_modules():
        if len(list(mod.children())) == 0:
            def hook(m, inp, out, name=name):
                rows.append({"name": name, "type": type(m).__name__, "what": describe(m),
                             "input": list(inp[0].shape[1:]), "output": list(out.shape[1:]),
                             "params": int(sum(p.numel() for p in m.parameters())),
                             "buffers": int(sum(b.numel() for b in m.buffers()))})
            hooks.append(mod.register_forward_hook(hook))
    x = torch.zeros(1, c, h, w)
    with torch.no_grad():
        z = model.embed(x)                       # features -> pool -> fc -> unit length
        logits = model.head(z)                   # the training-only classifier
    for hk in hooks:
        hk.remove()
    assert [r["name"] for r in rows][-1] == "head"

    n_params = sum(p.numel() for p in model.parameters())
    n_buffers = sum(b.numel() for b in model.buffers())
    n_sd = sum(v.numel() for v in sd.values())
    assert n_params == H["model"]["params"], (n_params, H["model"]["params"])
    assert sum(r["params"] for r in rows) == n_params
    blocks = []
    for b in range(3):
        sel = [r for r in rows if r["name"].startswith(f"features.{b}.")]
        blocks.append({"block": b + 1, "params": sum(r["params"] for r in sel), "output": sel[-1]["output"]})
    out = {
        "source": {"code": "ml/train_face_embed.py Embedder", "weights": "ml/runs/face_embed.pt",
                   "history": "ml/runs/history.json"},
        "input": [c, h, w],
        "input_note": "LFW photos at resize 0.5: 62 x 47 px colour, pixel values 0 to 1 (history.json dataset)",
        "rows": rows,
        "blocks": blocks,
        "embedding": {"values": int(z.shape[1]), "norm": float(z.norm()),
                      "op": "torch.nn.functional.normalize(fc(h), dim=1) in Embedder.embed"},
        "classifier": {"classes": int(logits.shape[1]), "params": int(sum(p.numel() for p in model.head.parameters())),
                       "loss": H["training"]["loss"]},
        "params_total": int(n_params),
        "params_without_classifier": int(n_params - sum(p.numel() for p in model.head.parameters())),
        "bytes_fp32": int(n_params * 4),
        "mb_fp32_history": H["model"]["mb_fp32"],
        "buffers": int(n_buffers),
        "state_dict_values": int(n_sd),
        "checkpoint_bytes": WEIGHTS.stat().st_size,
        "train_identities": H["dataset"]["train_identities"],
        "training": {k: H["training"][k] for k in ("epochs", "batch", "lr", "seed", "device", "seconds", "augment")},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
        fh.write("\n")
    for r in rows:
        print(f"{r['name']:14} {r['what']:34} {str(r['output']):18} {r['params']:>8,}")
    print("total", n_params, "embedding-only", out["params_without_classifier"], "fp32 bytes", n_params * 4,
          "checkpoint", out["checkpoint_bytes"], "state values", n_sd, "classes", out["classifier"]["classes"])
    print(f"wrote {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()
