#!/usr/bin/env python3
"""Data for the face-verification charts of the PURSUIT-1 design record.

    ml/.venv/bin/python tools/figures/record/prep_ml.py

Writes ml_training_curves, ml_confusion, ml_roc_det, ml_split, ml_threshold, ml_far and ml_ablations, each as
docs/record/fig/data/<name>.csv (long format: panel, series, x, y, label) and docs/record/fig/<name>.json (the
source of every number drawn). tools/figures/record/run_ml.m draws them in MATLAB. Nothing here plots and nothing
is trained.

Read
  ml/runs/history.json, eval.npz (allow_pickle=False), ablations.json, arcface.json, face_embed.pt
  ml/train_face_embed.py and ml/plot_training.py, imported for their data split and pair code
  Labeled Faces in the Wild through sklearn's local cache, as train_face_embed.py loads it
  vision/models/buffalo_l/w600k_r50.onnx, the pretrained ArcFace of the flight face stage
  docs/media/verification_roc.csv, the flight face stage on the enrolled gallery (vision/tools/verify_eval.py)
  vision/tools/far_eval.py (VIS-001 headline, from its docstring) and vision/pursuit/config.py (thresholds)
  ~/Documents/pursuit_vision_report/main_public.tex, the VIS-001 report: per-dataset table and impostor histogram

Computed here, each checked before it is used
  1. The held-out pairs. train_face_embed.py saved their scores but not which images they were. They are rebuilt
     by replaying its numpy draws (identity split, validation cut, 40 epochs of shuffles and flips, make_pairs);
     scored with face_embed.pt they must reproduce eval.npz to 1e-4.
  2. ArcFace on those pairs. arcface.json came from plot_training.py, which skips the epoch draws, so its 3,000
     pairs are a different sample of the same 31 people. The scoring here is plot_training.py's (62 x 47 crops,
     no landmark alignment); on plot_training.py's pairs it must reproduce arcface.json.
  3. The image split: pairs among the 558 validation photos of the training people (never used for a weight
     update), drawn with seed 1 by make_pairs and scored with face_embed.pt.
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from recdata import ROOT, drawn, r5, write  # noqa: E402

PREP = "prep_ml.py"
HISTORY = "ml/runs/history.json"
EVAL = "ml/runs/eval.npz"
ABL = "ml/runs/ablations.json"
ARCJ = "ml/runs/arcface.json"
WEIGHTS = "ml/runs/face_embed.pt"
TRAIN = "ml/train_face_embed.py"
PLOTTR = "ml/plot_training.py"
ARCFACE = "vision/models/buffalo_l/w600k_r50.onnx"
GALLERY = "docs/media/verification_roc.csv"
FAREVAL = "vision/tools/far_eval.py"
CONFIG = "vision/pursuit/config.py"
VIS001 = Path.home() / "Documents" / "pursuit_vision_report" / "main_public.tex"
VIS001_NAME = "pursuit_vision_report/main_public.tex (VIS-001 Rev. A, outside the repository)"
LFW = "Labeled Faces in the Wild, sklearn.datasets.fetch_lfw_people(min_faces_per_person=10, resize=0.5, color=True)"

MEASURED_LFW = ("Measured on public photographs (Labeled Faces in the Wild) with the recorded training run in "
                "ml/runs. Not flight data.")


class Stop(Exception):
    """A source disagrees with a figure it should reproduce."""


def module(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def flat(rel_or_path):
    p = rel_or_path if isinstance(rel_or_path, Path) else ROOT / rel_or_path
    return " ".join(p.read_text(encoding="utf-8").split())


def num(s):
    return float(s.replace("{,}", "").replace(",", ""))


def counts(scores, labels, thr):
    pos, neg = scores[labels == 1], scores[labels == 0]
    return dict(tp=int((pos >= thr).sum()), fn=int((pos < thr).sum()),
                fp=int((neg >= thr).sum()), tn=int((neg < thr).sum()))


def roc(scores, labels):
    """Same construction as train_face_embed.verify_metrics: cumulative over pairs sorted by score."""
    order = np.argsort(-scores)
    ls = labels[order]
    tpr = np.cumsum(ls) / max(labels.sum(), 1)
    fpr = np.cumsum(1 - ls) / max((1 - labels).sum(), 1)
    return fpr, tpr, float(np.trapezoid(tpr, fpr))


def best_acc(scores, labels):
    """train_face_embed.verify_metrics: best accuracy on a 401-point grid from -1 to 1."""
    ths = np.linspace(-1, 1, 401)
    accs = [((scores >= t) == labels).mean() for t in ths]
    i = int(np.argmax(accs))
    return float(accs[i]), float(ths[i])


def eer(scores, labels):
    """Equal error rate: the threshold over the observed scores where false accepts and false rejects meet."""
    pos, neg = np.sort(scores[labels == 1]), np.sort(scores[labels == 0])
    best = (2.0, 0.0, 0.0)
    for t in np.unique(scores):
        far = 1.0 - np.searchsorted(neg, t, side="left") / neg.size
        frr = np.searchsorted(pos, t, side="left") / pos.size
        if abs(far - frr) < best[0]:
            best = (abs(far - frr), 0.5 * (far + frr), float(t))
    return best[1], best[2]


def sweep(scores, labels, grid):
    pos, neg = scores[labels == 1], scores[labels == 0]
    far = np.array([(neg >= t).mean() for t in grid])
    frr = np.array([(pos < t).mean() for t in grid])
    return far, frr


def cp_upper0(n, conf=0.95):
    """One-sided Clopper-Pearson upper bound on a rate when 0 events were seen in n trials."""
    return 1.0 - (1.0 - conf) ** (1.0 / n)


def face_thresholds():
    """match_thres and veto_thres of FaceConfig in vision/pursuit/config.py."""
    txt = (ROOT / CONFIG).read_text(encoding="utf-8")
    block = txt[txt.index("class FaceConfig"):]
    block = block[:block.index("\nclass ", 1)]
    m = float(re.search(r"match_thres: float = ([\d.]+)", block).group(1))
    v = float(re.search(r"veto_thres: float = ([\d.]+)", block).group(1))
    return m, v


# ------------------------------------------------------------------------------------------------ the data --
def load_runs():
    H = json.loads((ROOT / HISTORY).read_text())
    E = np.load(ROOT / EVAL, allow_pickle=False)
    A = json.loads((ROOT / ABL).read_text())
    AJ = json.loads((ROOT / ARCJ).read_text())
    return H, {k: E[k] for k in E.files}, A, AJ


def rebuild_pairs(tfe):
    """The exact draws of train_face_embed.main(), without training."""
    rng = np.random.default_rng(tfe.SEED)
    X, y, names, tr, te, tr_ids, te_ids = tfe.load_identity_split(rng)
    perm = rng.permutation(len(tr))
    cut = int(len(tr) * 0.85)
    itr, iva = perm[:cut], perm[cut:]
    for _ in range(tfe.EPOCHS):
        rng.permutation(cut)                     # epoch order
        for _ in range(0, cut, tfe.BATCH):
            rng.random()                         # flip or not, once per batch
    pairs_te, lab_te = tfe.make_pairs(y, te, rng)
    pairs_tr, lab_tr = tfe.make_pairs(y, tr, rng)

    # plot_training.py's draw: only the validation permutation is burned before make_pairs
    rng2 = np.random.default_rng(tfe.SEED)
    tfe.load_identity_split(rng2)
    rng2.permutation(len(tr))
    pairs_pt, lab_pt = tfe.make_pairs(y, te, rng2)
    return dict(X=X, y=y, names=names, tr=tr, te=te, tr_ids=tr_ids, te_ids=te_ids, itr=itr, iva=iva,
                pairs_te=pairs_te, lab_te=lab_te, pairs_tr=pairs_tr, lab_tr=lab_tr,
                pairs_pt=pairs_pt, lab_pt=lab_pt)


def embed_trained(tfe, X, n_classes):
    import torch
    torch.set_num_threads(4)
    model = tfe.Embedder(n_classes=n_classes)
    model.load_state_dict(torch.load(ROOT / WEIGHTS, map_location="cpu", weights_only=True))
    return tfe.embed_all(model, X, torch.device("cpu"))


def embed_arcface(indices):
    """plot_training.arcface_on_same_pairs, keeping the embeddings: 62 x 47 LFW crops upscaled to 112 x 112,
    no landmark alignment, CPU."""
    import cv2
    import onnxruntime as ort
    from sklearn.datasets import fetch_lfw_people
    d = fetch_lfw_people(min_faces_per_person=10, resize=0.5, color=True)
    imgs = (d.images * 255).astype(np.uint8)
    opts = ort.SessionOptions()
    opts.log_severity_level = 3
    opts.intra_op_num_threads = 4
    sess = ort.InferenceSession(str(ROOT / ARCFACE), opts, providers=["CPUExecutionProvider"])
    iname = sess.get_inputs()[0].name
    need = sorted({int(i) for i in indices})
    emb = {}
    for s in range(0, len(need), 64):
        chunk = need[s:s + 64]
        batch = np.stack([cv2.resize(imgs[i], (112, 112), interpolation=cv2.INTER_CUBIC)
                          for i in chunk]).astype(np.float32)
        batch = np.transpose((batch - 127.5) / 127.5, (0, 3, 1, 2))
        out = sess.run(None, {iname: np.ascontiguousarray(batch)})[0]
        out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)
        for k, i in enumerate(chunk):
            emb[i] = out[k]
    return emb


def pair_scores(emb, pairs):
    if isinstance(emb, dict):
        return np.array([float(emb[int(a)] @ emb[int(b)]) for a, b in pairs])
    return np.sum(emb[pairs[:, 0]] * emb[pairs[:, 1]], axis=1)


def gallery_csv():
    import csv
    rows = list(csv.DictReader(open(ROOT / GALLERY, encoding="utf-8")))
    meta = {r["series"]: float(r["y"]) for r in rows if r["panel"] == "meta"}
    g = lambda s: np.array([[float(r["x"]), float(r["y"])] for r in rows  # noqa: E731
                            if r["panel"] == "rates" and r["series"] == s])
    h = lambda s: np.array([[float(r["x"]), float(r["y"])] for r in rows  # noqa: E731
                            if r["panel"] == "hist" and r["series"] == s])
    return meta, g("false_accept"), g("false_reject"), h("same"), h("different")


def vis001():
    """VIS-001 numbers from the far_eval.py docstring and the report."""
    d = flat(FAREVAL)
    m = re.search(r"ZERO false accepts in ([\d,]+) impostor faces at the shipped match_thres = (\d+\.\d+)", d)
    if not m:
        raise Stop(f"{FAREVAL}: the VIS-001 sentence in the docstring changed")
    n_doc, thr_doc = int(num(m.group(1))), float(m.group(2))
    if not VIS001.exists():
        raise Stop(f"{VIS001} not found: the VIS-001 report holds the per-dataset table and histogram")
    t = flat(VIS001)
    rows = {}
    for name in ("LFW", "FairFace", "Combined"):
        mm = re.search(name + r" & ([\d{},]+) & ([\d.]+) & ([\d.]+) & (\d+) \\\\", t)
        if not mm:
            raise Stop(f"VIS-001 report: no table row for {name}")
        rows[name] = dict(n=int(num(mm.group(1))), mean=float(mm.group(2)), max=float(mm.group(3)),
                          fa=int(mm.group(4)))
    hb = re.search(r"\\addplot coordinates \{(.*?)\};", t)
    hist = [(float(a), float(b)) for a, b in re.findall(r"\(([-\d.]+),([\d.]+)\)", hb.group(1))]
    mg = re.search(r"highest impostor score is (\d+\.\d+) against a lowest genuine score of (\d+\.\d+)", t)
    hi_imp, lo_gen = float(mg.group(1)), float(mg.group(2))
    if rows["LFW"]["n"] + rows["FairFace"]["n"] != rows["Combined"]["n"] or rows["Combined"]["n"] != n_doc:
        raise Stop("VIS-001: LFW + FairFace does not equal the combined count, or the docstring disagrees")
    if abs(sum(p for _, p in hist) - 100.0) > 0.05:
        raise Stop("VIS-001 histogram does not sum to 100 %")
    return dict(n_doc=n_doc, thr_doc=thr_doc, rows=rows, hist=hist, hi_imp=hi_imp, lo_gen=lo_gen)


# ----------------------------------------------------------------------------------------------- the charts --
def scale_check(P):
    """The photos must reach the network as 0 to 1. train_face_embed.py once divided them by 255 a second time
    (sklearn already returns 0 to 1), which fed the network values of at most 0.004; stop if that comes back. Also
    read the first batch-norm layer's stored variance against its 1e-5 epsilon."""
    import torch
    sd = torch.load(ROOT / WEIGHTS, map_location="cpu", weights_only=True)
    out = {"input_min": float(P["X"].min()), "input_max": float(P["X"].max()),
           "bn1_running_var_median": float(sd["features.0.1.running_var"].median()), "bn_eps": 1e-5}
    if not 0.5 < out["input_max"] <= 1.0:
        raise Stop(f"network input reaches {out['input_max']:.4g}: the photos are not on the 0 to 1 scale")
    return out


def chart_training(H, P, scale):
    h = H["history"]
    d = H["dataset"]
    ep = [r["epoch"] for r in h]
    rows = []
    for key, series in (("train_loss", ("loss", "train")), ("val_loss", ("loss", "validation")),
                        ("train_acc", ("accuracy", "train")), ("val_acc", ("accuracy", "validation")),
                        ("lr", ("lr", "lr"))):
        rows += [(series[0], series[1], e, r[key], "") for e, r in zip(ep, h)]
    n_val = int(len(P["iva"]))
    tl = np.array([r["train_loss"] for r in h])
    vl = np.array([r["val_loss"] for r in h])
    rows += [("meta", "val_images", 0, n_val, ""), ("meta", "train_identities", 0, d["train_identities"], ""),
             ("meta", "fit_images", 0, len(P["itr"]), "")]
    side = {
        "shows": "Loss and identity accuracy per epoch of the recorded run, on the photos it trained on and on "
                 "the 558 held-back photos of the same 127 people.",
        "status": MEASURED_LFW,
        "drawn": [
            drawn("epochs", len(ep), "", HISTORY, "history[*].epoch"),
            drawn("first training loss", h[0]["train_loss"], "", HISTORY, "history[0].train_loss"),
            drawn("final training loss", h[-1]["train_loss"], "", HISTORY, "history[39].train_loss"),
            drawn("first validation loss", h[0]["val_loss"], "", HISTORY, "history[0].val_loss"),
            drawn("final validation loss", h[-1]["val_loss"], "", HISTORY, "history[39].val_loss"),
            drawn("final training accuracy", h[-1]["train_acc"], "fraction", HISTORY, "history[39].train_acc"),
            drawn("final validation accuracy", h[-1]["val_acc"], "fraction", HISTORY, "history[39].val_acc"),
            drawn("largest gap, validation loss over training loss", float((vl - tl).max()), "", HISTORY,
                  "history[*].val_loss - train_loss"),
            drawn("validation photos", n_val, "photos", TRAIN, "train(): 15 % of the 3,720 training photos",
                  "3720 - int(3720 * 0.85)"),
        ],
        "checks": {"what": "photos on the 0 to 1 scale, and the first batch-norm layer of the final weights",
                   "file": WEIGHTS, "by": "tools/figures/record/prep_ml.py scale_check()", **scale}}
    write("ml_training_curves", rows, side, [HISTORY, TRAIN, WEIGHTS], PREP)
    return dict(n_val=n_val, final_train_loss=h[-1]["train_loss"], final_val_loss=h[-1]["val_loss"],
                final_train_acc=h[-1]["train_acc"], final_val_acc=h[-1]["val_acc"],
                max_val_over_train_loss=float((vl - tl).max()))


def chart_confusion(H, E, s_af, lab, gal, thr_match):
    thr_t = float(H["verification"]["held_out"]["thr"])
    ct = counts(E["te_scores"], E["te_labels"].astype(int), thr_t)
    ca = counts(s_af, lab, thr_match)
    meta, fa, fr, _, _ = gallery_csv() if gal is None else gal
    i = int(np.argmin(np.abs(fa[:, 0] - thr_match)))
    ns, nd = int(meta["n_same"]), int(meta["n_different"])
    cg = dict(tp=int(round((1 - fr[i, 1]) * ns)), fn=int(round(fr[i, 1] * ns)),
              fp=int(round(fa[i, 1] * nd)), tn=int(round((1 - fa[i, 1]) * nd)))
    rows = []
    for key, c, thr in (("trained", ct, thr_t), ("arcface", ca, thr_match), ("gallery", cg, thr_match)):
        rows += [(key, cell, 0, c[cell], "") for cell in ("tp", "fn", "fp", "tn")]
        rows += [(key, "thr", 0, thr, "")]
    acc_t = (ct["tp"] + ct["tn"]) / 3000
    if abs(acc_t - H["verification"]["held_out"]["acc"]) > 1e-9:
        raise Stop("confusion counts of the trained model do not give history.json's accuracy")
    side = {
        "shows": "Decisions at the operating threshold, counted on pairs. Left: the model trained here on 3,000 "
                 "pairs of 31 people it never saw, at its chosen threshold. Middle: pretrained ArcFace on the "
                 "same 3,000 pairs at the flight threshold. Right: the flight face stage on the enrolled-gallery "
                 "pairs at the flight threshold.",
        "status": "Left and middle measured on public photographs (Labeled Faces in the Wild); right measured on "
                  "the enrolled gallery and the four faces in the repository's test images. Not flight data.",
        "drawn": [
            drawn("trained model threshold", thr_t, "cosine", HISTORY, "verification.held_out.thr",
                  "best accuracy on a 401-point grid, chosen on these same pairs"),
            *[drawn(f"trained model {k}", v, "pairs", EVAL, "te_scores, te_labels",
                    f"te_scores >= {thr_t:.3f}") for k, v in ct.items()],
            drawn("ArcFace threshold", thr_match, "cosine", CONFIG, "FaceConfig.match_thres"),
            *[drawn(f"ArcFace {k}", v, "pairs", ARCFACE, "scored on the rebuilt held-out pairs",
                    "see prep_ml.py, item 2") for k, v in ca.items()],
            *[drawn(f"gallery {k}", v, "pairs", GALLERY, f"rates at threshold {fa[i, 0]:.3f}",
                    f"rate x n_same ({ns}) or n_different ({nd})") for k, v in cg.items()],
        ]}
    write("ml_confusion", rows, side, [HISTORY, EVAL, GALLERY, CONFIG, ARCFACE], PREP)
    return ct, ca, cg, ns, nd


def chart_roc_det(H, E, s_af, lab, thr_match):
    fpr_t, tpr_t = E["te_fpr"], E["te_tpr"]
    fpr_a, tpr_a, auc_a = roc(s_af, lab)
    auc_t = float(H["verification"]["held_out"]["auc"])
    eer_t, teer_t = eer(E["te_scores"], E["te_labels"].astype(int))
    eer_a, teer_a = eer(s_af, lab)
    thr_t = float(H["verification"]["held_out"]["thr"])
    ct = counts(E["te_scores"], E["te_labels"].astype(int), thr_t)
    ca = counts(s_af, lab, thr_match)
    rows = []
    rows += [("roc", "trained", a, b, "") for a, b in zip(fpr_t, tpr_t)]
    rows += [("roc", "arcface", a, b, "") for a, b in zip(fpr_a, tpr_a)]
    for key, f, t in (("trained", fpr_t, tpr_t), ("arcface", fpr_a, tpr_a)):
        k = (f > 0) & (1 - t > 0)
        rows += [("det", key, a, 1 - b, "") for a, b in zip(f[k], t[k])]
    rows += [("op", "trained", ct["fp"] / 1500, ct["fn"] / 1500, f"{thr_t:.3f}"),
             ("op", "arcface", ca["fp"] / 1500, ca["fn"] / 1500, f"{thr_match:.2f}"),
             ("meta", "auc_trained", 0, auc_t, ""), ("meta", "auc_arcface", 0, auc_a, ""),
             ("meta", "eer_trained", teer_t, eer_t, ""), ("meta", "eer_arcface", teer_a, eer_a, ""),
             ("meta", "n_pos", 0, int(lab.sum()), ""), ("meta", "n_neg", 0, int((1 - lab).sum()), "")]
    side = {
        "shows": "ROC and DET (both error rates on log axes) on the same 3,000 held-out pairs of 31 unseen "
                 "people: the model trained here against pretrained ArcFace, with each model's operating point.",
        "status": MEASURED_LFW + " ArcFace gets the same unaligned 62 x 47 crops, which understates it.",
        "drawn": [
            drawn("AUC, trained model", auc_t, "", HISTORY, "verification.held_out.auc"),
            drawn("AUC, ArcFace on the same pairs", auc_a, "", ARCFACE, "rebuilt held-out pairs",
                  "trapezoid over the cumulative ROC, as train_face_embed.verify_metrics"),
            drawn("equal error rate, trained model", eer_t, "fraction", EVAL, "te_scores, te_labels"),
            drawn("equal error rate, ArcFace", eer_a, "fraction", ARCFACE, "rebuilt held-out pairs"),
            drawn("ROC of the trained model", len(fpr_t), "points", EVAL, "te_fpr, te_tpr"),
        ]}
    write("ml_roc_det", rows, side, [HISTORY, EVAL, ARCFACE], PREP)
    return auc_a, eer_t, eer_a, teer_t, teer_a


def chart_split(H, E, P, emb_t):
    tfe_pairs = P["tr"][P["iva"]]
    # make_pairs from train_face_embed with a fresh generator: imported via P["tfe"]
    tfe = P["tfe"]
    pv, lv = tfe.make_pairs(P["y"], tfe_pairs, np.random.default_rng(1))
    sv = pair_scores(emb_t, pv)
    fpr_v, tpr_v, auc_v = roc(sv, lv)
    acc_v, thr_v = best_acc(sv, lv)
    ids_v = len(set(P["y"][tfe_pairs].tolist()))
    v = H["verification"]
    d = H["dataset"]
    rows = []
    rows += [("roc", "identity", a, b, "") for a, b in zip(E["te_fpr"], E["te_tpr"])]
    rows += [("roc", "image", a, b, "") for a, b in zip(fpr_v, tpr_v)]
    rows += [("roc", "trained_photos", a, b, "") for a, b in zip(E["tr_fpr"], E["tr_tpr"])]
    rows += [("auc", "identity", 1, v["held_out"]["auc"], ""), ("auc", "image", 2, auc_v, ""),
             ("auc", "trained_photos", 3, v["seen_in_training"]["auc"], ""),
             ("acc", "identity", 1, v["held_out"]["acc"], f"{v['held_out']['thr']:.3f}"),
             ("acc", "image", 2, acc_v, f"{thr_v:.3f}"),
             ("acc", "trained_photos", 3, v["seen_in_training"]["acc"], f"{v['seen_in_training']['thr']:.3f}"),
             ("meta", "people_identity", 0, d["test_identities"], ""), ("meta", "people_image", 0, ids_v, ""),
             ("meta", "people_trained", 0, d["train_identities"], ""),
             ("meta", "photos_identity", 0, d["test_images"], ""), ("meta", "photos_image", 0, len(tfe_pairs), ""),
             ("meta", "photos_trained", 0, d["train_images"], "")]
    side = {
        "shows": "The same trained model scored three ways: on people it never saw (identity split), on new "
                 "photos of people it trained on (image split) and on photos of the training people, most of "
                 "which it trained on. 3,000 balanced pairs each.",
        "status": MEASURED_LFW,
        "drawn": [
            drawn("AUC, unseen people", v["held_out"]["auc"], "", HISTORY, "verification.held_out.auc"),
            drawn("accuracy, unseen people", v["held_out"]["acc"], "fraction", HISTORY, "verification.held_out.acc"),
            drawn("AUC, new photos of training people", auc_v, "", WEIGHTS,
                  "pairs among the 558 validation photos, seed 1", "computed by prep_ml.py, item 3"),
            drawn("accuracy, new photos of training people", acc_v, "fraction", WEIGHTS,
                  "same pairs", f"best accuracy on the 401-point grid, threshold {thr_v:.3f}"),
            drawn("people among the validation photos", ids_v, "people", TRAIN, "rebuilt split"),
            drawn("AUC, photos of the training people", v["seen_in_training"]["auc"], "", HISTORY,
                  "verification.seen_in_training.auc"),
            drawn("accuracy, photos of the training people", v["seen_in_training"]["acc"], "fraction", HISTORY,
                  "verification.seen_in_training.acc"),
        ]}
    write("ml_split", rows, side, [HISTORY, EVAL, WEIGHTS, TRAIN], PREP)
    return dict(auc=auc_v, acc=acc_v, thr=thr_v, people=ids_v, photos=len(tfe_pairs))


def chart_threshold(s_af, lab, gal, thr_match, thr_veto):
    meta, fa, fr, hs, hd = gal
    grid = np.linspace(-0.2, 1.0, 601)
    far_l, frr_l = sweep(s_af, lab, grid)
    rows = []
    rows += [("gallery", "false_accept", x, y, "") for x, y in fa]
    rows += [("gallery", "false_reject", x, y, "") for x, y in fr]
    rows += [("lfw", "false_accept", x, y, "") for x, y in zip(grid, far_l)]
    rows += [("lfw", "false_reject", x, y, "") for x, y in zip(grid, frr_l)]
    at = lambda arr, t: float(arr[int(np.argmin(np.abs(grid - t)))])  # noqa: E731
    pos, neg = s_af[lab == 1], s_af[lab == 0]
    vals = dict(lfw_far_match=at(far_l, thr_match), lfw_frr_match=at(frr_l, thr_match),
                lfw_far_veto=at(far_l, thr_veto), lfw_frr_veto=at(frr_l, thr_veto),
                lfw_neg_max=float(neg.max()), lfw_pos_min=float(pos.min()),
                gal_far_match=float(fa[np.argmin(np.abs(fa[:, 0] - thr_match)), 1]),
                gal_frr_match=float(fr[np.argmin(np.abs(fr[:, 0] - thr_match)), 1]),
                gal_frr_veto=float(fr[np.argmin(np.abs(fr[:, 0] - thr_veto)), 1]),
                gal_far_veto=float(fa[np.argmin(np.abs(fa[:, 0] - thr_veto)), 1]),
                gal_neg_hi=float(hd[hd[:, 1] > 0, 0].max() + meta["bin_width"]),
                gal_pos_lo=float(hs[hs[:, 1] > 0, 0].min()))
    rows += [("meta", "match_thres", 0, thr_match, ""), ("meta", "veto_thres", 0, thr_veto, ""),
             ("meta", "n_same_gallery", 0, meta["n_same"], ""), ("meta", "n_diff_gallery", 0, meta["n_different"], ""),
             ("meta", "n_same_lfw", 0, int(lab.sum()), ""), ("meta", "n_diff_lfw", 0, int((1 - lab).sum()), "")]
    rows += [("meta", k, 0, v, "") for k, v in vals.items()]
    side = {
        "shows": "False accepts and false rejects of ArcFace against the decision threshold, on the enrolled "
                 "gallery and on the 3,000 held-out public pairs, with the flight thresholds marked.",
        "status": "Left measured on the enrolled gallery and the test-image faces; right on public photographs "
                  "(Labeled Faces in the Wild, unaligned 62 x 47 crops). Single image pairs, while flight "
                  "averages the top 3 matches against the enrolled vectors. Not flight data.",
        "drawn": [
            drawn("match threshold", thr_match, "cosine", CONFIG, "FaceConfig.match_thres"),
            drawn("veto threshold", thr_veto, "cosine", CONFIG, "FaceConfig.veto_thres"),
            drawn("gallery same-person pairs", meta["n_same"], "pairs", GALLERY, "meta n_same"),
            drawn("gallery different-person pairs", meta["n_different"], "pairs", GALLERY, "meta n_different"),
            drawn("gallery rates", len(fa), "thresholds", GALLERY, "rates false_accept, false_reject"),
            drawn("public pairs, false reject at the match threshold", vals["lfw_frr_match"], "fraction",
                  ARCFACE, "rebuilt held-out pairs"),
            drawn("public pairs, false accept at the veto threshold", vals["lfw_far_veto"], "fraction",
                  ARCFACE, "rebuilt held-out pairs"),
            drawn("public pairs, false reject at the veto threshold", vals["lfw_frr_veto"], "fraction",
                  ARCFACE, "rebuilt held-out pairs"),
            drawn("public pairs, highest different-person score", vals["lfw_neg_max"], "cosine", ARCFACE,
                  "rebuilt held-out pairs"),
        ]}
    write("ml_threshold", rows, side, [GALLERY, CONFIG, ARCFACE], PREP)
    return vals


def chart_far(V, gal_meta, thr_match, thr_veto):
    rows = [("hist", "impostors", c, p, "") for c, p in V["hist"]]
    sets = [("gallery", int(gal_meta["n_different"]), "enrolled gallery pairs", GALLERY),
            ("lfw", V["rows"]["LFW"]["n"], "LFW faces", VIS001_NAME),
            ("fairface", V["rows"]["FairFace"]["n"], "FairFace faces", VIS001_NAME),
            ("combined", V["rows"]["Combined"]["n"], "VIS-001, both sets", VIS001_NAME)]
    dr = []
    for i, (key, n, label, file) in enumerate(sets):
        cp, r3 = cp_upper0(n), 3.0 / n
        rows += [("bound", key, n, cp, label), ("rule3", key, n, r3, label)]
        dr += [drawn(f"{label}: comparisons", n, "", file, "n"),
               drawn(f"{label}: 95 % upper bound, Clopper-Pearson", cp, "per comparison", file,
                     "0 false accepts", f"1 - 0.05^(1/{n})"),
               drawn(f"{label}: rule of three", r3, "per comparison", file, "0 false accepts", f"3/{n}")]
    rows += [("meta", "hi_impostor", 0, V["hi_imp"], ""), ("meta", "lo_genuine", 0, V["lo_gen"], ""),
             ("meta", "match_thres", 0, thr_match, ""), ("meta", "veto_thres", 0, thr_veto, ""),
             ("meta", "n_total", 0, V["n_doc"], ""), ("meta", "bin_width", 0, 0.025, "")]
    side = {
        "shows": "VIS-001 (2026-08-17): every public face run through the flight face code against the owner's "
                 "enrolled vectors, as a histogram, and the 95 % upper bound on the false-accept rate at the "
                 "match threshold from each body of evidence. No false accept was seen in any of them.",
        "status": "Measured: VIS-001 report and far_eval.py; gallery bound from docs/media/verification_roc.csv. "
                  "Not flight data.",
        "drawn": [drawn("impostor faces, VIS-001", V["n_doc"], "faces", FAREVAL, "docstring, 'What was actually run'"),
                  drawn("false accepts at the match threshold", 0, "faces", FAREVAL, "docstring"),
                  drawn("highest impostor score", V["hi_imp"], "cosine", VIS001_NAME, "impostor figure caption"),
                  drawn("lowest genuine score", V["lo_gen"], "cosine", VIS001_NAME,
                        "impostor figure caption, leave-one-out over the enrolled vectors"),
                  drawn("histogram bins", len(V["hist"]), "bins of 0.025", VIS001_NAME, "impostor figure data"),
                  *dr]}
    write("ml_far", rows, side, [FAREVAL, GALLERY, CONFIG, VIS001], PREP)


def chart_ablations(H, A):
    rows = []
    for r in A["data_scaling"]:
        rows += [("scaling", "acc", r["images"], r["acc"] * 100, f"{r['frac']:.2f}"),
                 ("scaling", "auc", r["images"], r["auc"], "")]
    for r in A["embedding_width"]:
        rows += [("width", "acc", r["emb"], r["acc"] * 100, f"{r['mb']:.6f}"),
                 ("width", "auc", r["emb"], r["auc"], "")]
    v = H["verification"]["held_out"]
    rows += [("full", "acc", H["dataset"]["train_images"], v["acc"] * 100, "40 epochs"),
             ("meta", "epochs", 0, A["epochs"], ""), ("meta", "full_epochs", 0, H["training"]["epochs"], ""),
             ("meta", "full_emb", 0, H["model"]["emb_dim"], "")]
    dr = [drawn(f"data scaling, {r['images']} photos, accuracy", r["acc"], "fraction", ABL,
                f"data_scaling[{i}].acc") for i, r in enumerate(A["data_scaling"])]
    dr += [drawn(f"embedding {r['emb']}, accuracy", r["acc"], "fraction", ABL, f"embedding_width[{i}].acc")
           for i, r in enumerate(A["embedding_width"])]
    dr += [drawn("full-length run, accuracy", v["acc"], "fraction", HISTORY, "verification.held_out.acc")]
    side = {"shows": "Verification accuracy on unseen people against the number of training photos and against "
                     "the embedding width. Each point is one 25-epoch training run with seed 0; the hollow point is "
                     "the 40-epoch run of the other charts.",
            "status": MEASURED_LFW + " One run per point: no spread between seeds is measured.",
            "drawn": dr}
    write("ml_ablations", rows, side, [ABL, HISTORY], PREP)


def main():
    try:
        H, E, A, AJ = load_runs()
        thr_match, thr_veto = face_thresholds()
        gal = gallery_csv()
        if abs(gal[0]["match_thres"] - thr_match) > 1e-9 or abs(gal[0]["veto_thres"] - thr_veto) > 1e-9:
            raise Stop(f"{GALLERY} was written with different thresholds from {CONFIG}")

        tfe = module("tfe", TRAIN)
        P = rebuild_pairs(tfe)
        P["tfe"] = tfe
        lab = P["lab_te"].astype(int)
        if not np.array_equal(lab, E["te_labels"].astype(int)):
            raise Stop("rebuilt held-out labels differ from eval.npz")

        emb_t = embed_trained(tfe, P["X"], len(P["tr_ids"]))
        s_te = pair_scores(emb_t, P["pairs_te"])
        dmax = float(np.abs(s_te - E["te_scores"]).max())
        if dmax > 1e-4:
            raise Stop(f"rebuilt pairs do not reproduce eval.npz (largest difference {dmax:.2e})")
        same_pt = float(np.mean(np.all(P["pairs_pt"] == P["pairs_te"], axis=1)))
        print(f"held-out pairs rebuilt: scores match eval.npz to {dmax:.1e}; "
              f"plot_training.py pairs identical: {same_pt * 100:.1f} %")

        emb_a = embed_arcface(np.concatenate([P["pairs_te"].ravel(), P["pairs_pt"].ravel()]))
        s_pt = pair_scores(emb_a, P["pairs_pt"])
        _, _, auc_pt = roc(s_pt, P["lab_pt"].astype(int))
        if abs(auc_pt - AJ["auc"]) > 1e-6:
            raise Stop(f"ArcFace scoring does not reproduce arcface.json ({auc_pt:.6f} against {AJ['auc']:.6f})")
        s_af = pair_scores(emb_a, P["pairs_te"])
        print(f"ArcFace on plot_training.py's pairs reproduces arcface.json (AUC {auc_pt:.6f})")

        scale = scale_check(P)
        tr_info = chart_training(H, P, scale)
        ct, ca, cg, ns, nd = chart_confusion(H, E, s_af, lab, gal, thr_match)
        auc_a, eer_t, eer_a, teer_t, teer_a = chart_roc_det(H, E, s_af, lab, thr_match)
        sp = chart_split(H, E, P, emb_t)
        th = chart_threshold(s_af, lab, gal, thr_match, thr_veto)
        V = vis001()
        chart_far(V, gal[0], thr_match, thr_veto)
        chart_ablations(H, A)
    except Stop as e:
        print(f"STOPPED: {e}", file=sys.stderr)
        return 1

    acc_a036 = (ca["tp"] + ca["tn"]) / 3000
    acc_af, thr_af = best_acc(s_af, lab)
    summary = {
        "rebuilt_pairs_max_abs_diff": dmax, "plot_training_pairs_identical_share": same_pt,
        "arcface_auc_on_plot_training_pairs": auc_pt, "arcface_auc_same_pairs": auc_a,
        "arcface_best_acc_same_pairs": acc_af, "arcface_best_thr_same_pairs": thr_af,
        "arcface_acc_at_match": acc_a036, "eer_trained": eer_t, "eer_trained_thr": teer_t,
        "eer_arcface": eer_a, "eer_arcface_thr": teer_a,
        "confusion_trained": ct, "confusion_arcface_at_match": ca, "confusion_gallery_at_match": cg,
        "gallery_pairs": {"same": ns, "different": nd}, "image_split": sp, "training": tr_info,
        "threshold": th, "scale_check": scale}
    print(json.dumps(summary, indent=1, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
