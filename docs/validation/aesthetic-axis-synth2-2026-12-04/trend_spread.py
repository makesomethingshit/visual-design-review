"""trend-clusters §11: maker spread, maker-excluded recovery AUC, signatures for the 6 judged pockets."""
import json, sys, warnings, io, contextlib
from collections import Counter
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
warnings.filterwarnings("ignore")
sys.argv = [sys.argv[0], "--v2"]
with contextlib.redirect_stdout(io.StringIO()):
    import trend_cluster as TC
ids, X, META = TC.ids, TC.SPACES["hand"], TC.META
idx = {i: j for j, i in enumerate(ids)}
maker = np.array([(META[i]["designer_or_studio"].strip() or ("기관:" + META[i]["source_site"])) for i in ids])
B = json.load(open("trend_pockets_board.json")); P = json.load(open("trend_pockets.json"))
full = lambda sp, p: [r for r in P[sp]["pockets"] if r["p"] == p][0]["members"]
MEM = {"k1": set(full("hand", 2)) | set(full("both", 2)) | set(full("deep", 3)), "k2": set(full("deep", 6)) | set(full("both", 1)),
       "k3": set(full("deep", 4)), "k4": set(full("both", 3)), "k5": set(full("deep", 7)), "k6": set(full("both", 6))}
fit = lambda Xa, ya: LogisticRegression(penalty="l1", C=0.5, solver="liblinear", class_weight="balanced").fit(Xa, ya)
rng = np.random.default_rng(20261208); out = {}


from sklearn.model_selection import GroupKFold
GKF = list(GroupKFold(n_splits=10).split(X, groups=maker))


def lomo_auc(y):
    """maker-grouped 10-fold: no maker is in both train and test."""
    s = np.zeros(len(ids))
    for tr, te in GKF:
        if y[tr].sum() < 2: s[te] = 0; continue
        s[te] = fit(X[tr], y[tr]).decision_function(X[te])
    return roc_auc_score(y, s)


for k, mem in MEM.items():
    y = np.array([i in mem for i in ids]).astype(int); mk = Counter(maker[y == 1])
    auc = lomo_auc(y)
    # null: shuffle pocket labels at maker level (keep pocket size approx by sampling makers)
    makers = sorted(set(maker)); null = []
    for _ in range(200):
        perm = rng.permutation(makers); sel = set(); n = 0
        for g in perm:
            if n >= y.sum(): break
            sel.add(g); n += int((maker == g).sum())
        yy = np.array([maker[j] in sel for j in range(len(ids))]).astype(int)
        null.append(lomo_auc(yy) if 2 <= yy.sum() < len(ids) - 2 else 0.5)
    p = float((np.array(null) >= auc).mean() + 1 / 201)
    w0 = fit(X, y).coef_[0]; top = [j for j in np.argsort(-np.abs(w0)) if abs(w0[j]) > 0.05][:6]; hits = np.zeros(len(top))
    U = sorted(set(maker))
    for _ in range(200):
        gs = rng.choice(U, len(U)); ii = np.concatenate([np.where(maker == g)[0] for g in gs])
        if y[ii].sum() < 2: continue
        w = fit(X[ii], y[ii]).coef_[0]; hits += np.sign(w[top]) == np.sign(w0[top])
    sig = [(TC.HAND[j], round(float(w0[j]), 2), round(float(h / 200), 2)) for j, h in zip(top, hits)]
    trend = len(mk) >= 5 and mk.most_common(1)[0][1] / y.sum() <= 0.4 and p < 0.05
    tags = Counter(t.strip().lower() for i in mem for t in META[i]["tags_original"].replace(";", ",").split(",") if t.strip())
    out[k] = dict(n=int(y.sum()), makers=len(mk), top_maker=mk.most_common(1)[0], top_share=round(mk.most_common(1)[0][1] / y.sum(), 2),
                  lomo_auc=round(float(auc), 3), p=round(p, 4), verdict="유행 후보" if trend else "템플릿·관습", signature=[s for s in sig if s[2] >= 0.8], signature_all=sig,
                  tags=tags.most_common(8))
    print(k, out[k]["n"], "makers", out[k]["makers"], "top", out[k]["top_share"], "AUC", out[k]["lomo_auc"], "p", out[k]["p"], out[k]["verdict"])
    print("    sig", out[k]["signature"], "| tags", out[k]["tags"][:6])
json.dump(out, open("trend_spread.json", "w"), indent=1, ensure_ascii=False)
