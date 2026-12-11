"""§15 synthetic evaluation incl. amended cross-reactivity (false-positive rate above the positives' 10th percentile)."""
import json, sys
import numpy as np
from sklearn.metrics import roc_auc_score
R = json.load(open(sys.argv[1])); KINDS = ["grain", "grad", "dot", "chrome", "pixel", "duo", "ink", "stretch"]
out = {}
for k in KINDS:
    det = "TR_" + k
    pos = np.array([r[det] for r in R if r["kind"] == k and r[det] is not None]); neg = np.array([r[det] for r in R if r["kind"] == "none" and r[det] is not None])
    auc = roc_auc_score([1] * len(pos) + [0] * len(neg), list(pos) + list(neg)); thr = np.percentile(pos, 10)
    fpr = {"none": float((neg >= thr).mean())}
    for k2 in KINDS:
        if k2 == k: continue
        v = np.array([r[det] for r in R if r["kind"] == k2 and r[det] is not None]); fpr[k2] = float((v >= thr).mean())
    worst = max(fpr.items(), key=lambda kv: kv[1])
    out[k] = dict(auc=round(float(auc), 3), thr=round(float(thr), 4), worst_fpr=(worst[0], round(worst[1], 2)), passed=bool(auc >= 0.9 and worst[1] <= 0.10))
    print(f"{k:8s} AUC {out[k]['auc']:.3f}  worst FPR {out[k]['worst_fpr']}  {'PASS' if out[k]['passed'] else 'fail'}")
json.dump(out, open(sys.argv[1].replace("rows", "eval"), "w"), indent=1)
