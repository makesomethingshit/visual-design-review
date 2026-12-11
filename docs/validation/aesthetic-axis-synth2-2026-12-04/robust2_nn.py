"""5-NN set stability under perturbation (base6 fixed, added features perturbed; same-designer excluded)."""
import json, math
import numpy as np
from scipy.stats import rankdata
import eval2 as E

R = json.load(open("robust2_rows.json")); keys = E.keys; idx = E.idx; n = E.n


def rk(x):
    x = np.array(x, float); x[np.isnan(x)] = np.nanmedian(x); return (rankdata(x) - 1) / (len(x) - 1)


def feats(kind, cols):
    out = {}
    for m in cols:
        out[m] = rk([np.nan if R[k][kind][m] is None else (math.log1p(R[k][kind][m]) if m == "T_n" else R[k][kind][m]) for k in keys])[idx]
    return out


def nnsets(cols, kind):
    f = feats(kind, cols)
    X = np.column_stack([E.F[c] for c in E.BASE] + [f[c] for c in cols])
    D = ((X[:, None] - X[None]) ** 2).sum(-1); D[np.eye(n, dtype=bool) | E.same_art] = np.inf
    return [set(r) for r in np.argsort(D, 1)[:, :5]]


res = {}
for name, cols in [("X2", ["X_alpha", "X_flat"]), ("text6", ["T_n", "T_area", "T_lin", "T_flush", "T_scale", "T_busy"])]:
    a = nnsets(cols, "orig"); res[name] = {}
    for kind in ["margin", "jpg60", "crop5"]:
        b = nnsets(cols, kind)
        res[name][kind] = round(float(np.mean([len(x & z) / len(x | z) for x, z in zip(a, b)])), 3)
    print(name, "mean 5-NN Jaccard vs original:", res[name])
json.dump(res, open("robust2_nn.json", "w"), indent=1)
