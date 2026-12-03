"""Significance and stability of per-style formulas (gyeol doc §10).
1) designer-blocked permutation of LODO AUC  2) designer-cluster bootstrap of AUC change typeface→gridillu
3) term stability under designer bootstrap  4) nested choice of C."""
import json, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
sys.argv = [sys.argv[0], "--typeface", "--gridillu"]
import style_formula as SF
E = SF.E; y = E.y; groups = sorted(set(y)); n = E.n
FEAT_ALL = SF.FEAT; FEAT_Y = [f for f in FEAT_ALL if f not in SF.GI_FEAT]
def mat(feats):
    X = np.column_stack([E.F[f] for f in feats]); return (X - X.mean(0)) / X.std(0)
XA, XY = mat(FEAT_ALL), mat(FEAT_Y)
designer = [min(E.arts[i]) for i in range(n)]
D = sorted(set(designer))
TE = [np.array([designer[i] == d or bool(E.arts[i] & E.arts[designer.index(d)]) for i in range(n)]) for d in D]
dof = np.array([D.index(d) for d in designer])
fit = lambda X, yy, C: LogisticRegression(penalty="l1", C=C, solver="liblinear", class_weight="balanced").fit(X, yy)


def lodo(X, labels, C=0.5, gl=groups):
    P = np.zeros((n, len(gl)))
    for gi, g in enumerate(gl):
        yy = (labels == g).astype(int)
        for te in TE:
            if yy[~te].sum() == 0: P[te, gi] = -9; continue
            P[te, gi] = fit(X[~te], yy[~te], C).decision_function(X[te])
    return P


rng = np.random.default_rng(20261206); out = {}
PA, PY = lodo(XA, y), lodo(XY, y)
obs = {s: {g: roc_auc_score(y == g, P[:, gi]) for gi, g in enumerate(groups)} for s, P in [("all", PA), ("typeface", PY)]}
for s, P in [("all", PA), ("typeface", PY)]: obs[s]["top1"] = float((np.array(groups)[P.argmax(1)] == y).mean())

# 1) designer-blocked permutation: shuffle the designer→style map
dstyle = {d: y[designer.index(d)] for d in D}
NPERM = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 200
null = {g: [] for g in groups}; null["top1"] = []
for b in range(NPERM):
    perm = dict(zip(D, rng.permutation([dstyle[d] for d in D])))
    lab = np.array([perm[d] for d in designer])
    P = lodo(XA, lab)
    for gi, g in enumerate(groups):
        null[g].append(roc_auc_score(lab == g, P[:, gi]) if 0 < (lab == g).sum() < n else 0.5)
    null["top1"].append(float((np.array(groups)[P.argmax(1)] == lab).mean()))
out["perm"] = {g: dict(auc=round(obs["all"][g], 3), p=round(float((np.array(null[g]) >= obs["all"][g]).mean() + 1 / (NPERM + 1)), 4),
                       null95=round(float(np.percentile(null[g], 95)), 3)) for g in groups + ["top1"]}
out["perm"]["n_perm"] = NPERM

# 2) designer-cluster bootstrap of AUC change (gridillu minus typeface), same LODO predictions
diff = {g: [] for g in groups}
for b in range(2000):
    ds = rng.integers(0, len(D), len(D)); ii = np.concatenate([np.where(dof == d)[0] for d in ds])
    for gi, g in enumerate(groups):
        yy = (y[ii] == g)
        if 0 < yy.sum() < len(ii): diff[g].append(roc_auc_score(yy, PA[ii, gi]) - roc_auc_score(yy, PY[ii, gi]))
out["gain_gridillu"] = {g: dict(delta=round(obs["all"][g] - obs["typeface"][g], 3), ci95=[round(float(x), 3) for x in np.percentile(diff[g], [2.5, 97.5])]) for g in groups}

# 3) term stability: refit on designer bootstrap, share of fits where the term has the full-fit sign
out["terms"] = {}
for g in groups:
    w0 = fit(XA, (y == g).astype(int), 0.5).coef_[0]; top = [j for j in np.argsort(-np.abs(w0)) if abs(w0[j]) > 0.05][:6]
    hits = np.zeros(len(top))
    for b in range(200):
        ds = rng.integers(0, len(D), len(D)); ii = np.concatenate([np.where(dof == d)[0] for d in ds])
        yy = (y[ii] == g).astype(int)
        if yy.sum() < 2: continue
        w = fit(XA[ii], yy, 0.5).coef_[0]; hits += np.sign(w[top]) == np.sign(w0[top])
    out["terms"][g] = [(SF.NAMES[FEAT_ALL[j]], round(float(w0[j]), 2), round(float(h / 200), 2)) for j, h in zip(top, hits)]

# 4) nested C: choose C per style by inner LODO, score the outer held-out designer
CS = [0.1, 0.25, 0.5, 1.0, 2.0]; PN = np.zeros((n, len(groups))); chosen = {g: [] for g in groups}
for oi, te in enumerate(TE):
    tr = np.where(~te)[0]
    for gi, g in enumerate(groups):
        yy = (y == g).astype(int)
        best, bestC = -1, 0.5
        for C in CS:
            pr = np.zeros(len(tr)); ok = True
            for d2 in set(dof[tr]):
                te2 = np.array([dof[i] == d2 or bool(E.arts[i] & E.arts[designer.index(D[d2])]) for i in tr])
                if yy[tr][~te2].sum() == 0 or yy[tr][~te2].sum() == len(tr[~te2]): continue
                pr[te2] = fit(XA[tr][~te2], yy[tr][~te2], C).decision_function(XA[tr][te2])
            if 0 < yy[tr].sum() < len(tr):
                a = roc_auc_score(yy[tr], pr)
                if a > best: best, bestC = a, C
        chosen[g].append(bestC)
        PN[te, gi] = fit(XA[tr], yy[tr], bestC).decision_function(XA[te]) if yy[tr].sum() else -9
out["nested_C"] = {g: dict(auc=round(float(roc_auc_score(y == g, PN[:, gi])), 3), C_mode=max(set(chosen[g]), key=chosen[g].count)) for gi, g in enumerate(groups)}
out["nested_C"]["top1"] = round(float((np.array(groups)[PN.argmax(1)] == y).mean()), 3)
out["obs"] = {s: {k: round(v, 3) for k, v in d.items()} for s, d in obs.items()}
json.dump(out, open("formula_sig.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(out, ensure_ascii=False, indent=1))
