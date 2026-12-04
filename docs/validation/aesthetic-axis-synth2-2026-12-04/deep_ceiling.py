"""gyeol §16: ResNet-50 embedding vs hand formulas, leave-one-designer-out on the 88."""
import json, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
sys.argv = [sys.argv[0], "--typeface", "--gridillu"]
import style_formula as SF
E = SF.E; y = E.y; groups = sorted(set(y)); n = E.n
EM = np.load("deep_E.npy")[E.idx]
X = np.column_stack([E.F[f] for f in SF.FEAT]); X = (X - X.mean(0)) / X.std(0)
designer = [min(E.arts[i]) for i in range(n)]; D = sorted(set(designer)); dof = np.array([D.index(d) for d in designer])
TE = [np.array([designer[i] == d or bool(E.arts[i] & E.arts[designer.index(d)]) for i in range(n)]) for d in D]


def lodo_deep(lab):
    P = np.zeros((n, len(groups)))
    for te in TE:
        pca = PCA(20, random_state=0).fit(EM[~te]); Ztr, Zte = pca.transform(EM[~te]), pca.transform(EM[te])
        mu, sd = Ztr.mean(0), Ztr.std(0); Ztr, Zte = (Ztr - mu) / sd, (Zte - mu) / sd
        for gi, g in enumerate(groups):
            yy = (lab[~te] == g).astype(int)
            P[te, gi] = LogisticRegression(C=0.1, class_weight="balanced", max_iter=2000).fit(Ztr, yy).decision_function(Zte) if 0 < yy.sum() < len(yy) else -9
    return P


def lodo_hand(lab):
    P = np.zeros((n, len(groups)))
    for gi, g in enumerate(groups):
        yy = (lab == g).astype(int)
        for te in TE:
            P[te, gi] = LogisticRegression(penalty="l1", C=0.5, solver="liblinear", class_weight="balanced").fit(X[~te], yy[~te]).decision_function(X[te]) if 0 < yy[~te].sum() < (~te).sum() else -9
    return P


auc = lambda lab, P: {g: roc_auc_score(lab == g, P[:, gi]) for gi, g in enumerate(groups)}
PD, PH = lodo_deep(y), lodo_hand(y); aD, aH = auc(y, PD), auc(y, PH)
top = lambda lab, P: float((np.array(groups)[P.argmax(1)] == lab).mean())
rng = np.random.default_rng(20261209)
dsty = {d: y[designer.index(d)] for d in D}; null = {g: [] for g in groups}; nt = []
NP = 200
for _ in range(NP):
    pm = dict(zip(D, rng.permutation([dsty[d] for d in D]))); lab = np.array([pm[d] for d in designer])
    P = lodo_deep(lab); a = auc(lab, P)
    for g in groups: null[g].append(a[g])
    nt.append(top(lab, P))
diff = {g: [] for g in groups}
for _ in range(2000):
    ds = rng.integers(0, len(D), len(D)); ii = np.concatenate([np.where(dof == d)[0] for d in ds])
    for gi, g in enumerate(groups):
        yy = y[ii] == g
        if 0 < yy.sum() < len(ii): diff[g].append(roc_auc_score(yy, PD[ii, gi]) - roc_auc_score(yy, PH[ii, gi]))
# combined: hand + deep scores averaged (rank)
from scipy.stats import rankdata
PC = np.column_stack([(rankdata(PD[:, i]) + rankdata(PH[:, i])) / 2 for i in range(len(groups))]); aC = auc(y, PC)
out = {g: dict(deep=round(aD[g], 3), p_deep=round(float((np.array(null[g]) >= aD[g]).mean() + 1 / (NP + 1)), 4), hand=round(aH[g], 3),
               diff_ci=[round(float(v), 3) for v in np.percentile(diff[g], [2.5, 97.5])], combined=round(aC[g], 3)) for g in groups}
out["top1"] = dict(deep=round(top(y, PD), 3), p_deep=round(float((np.array(nt) >= top(y, PD)).mean() + 1 / (NP + 1)), 4), hand=round(top(y, PH), 3))
json.dump(out, open("deep_ceiling.json", "w"), indent=1)
for k, v in out.items(): print(k, v)
