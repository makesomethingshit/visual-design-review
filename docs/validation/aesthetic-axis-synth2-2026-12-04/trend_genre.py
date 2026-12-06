"""trend-clusters §13: pockets + spread + signatures on 1,001 posters."""
import csv, json, warnings
from collections import Counter
import numpy as np
from scipy.stats import rankdata
from sklearn.cluster import HDBSCAN
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
warnings.filterwarnings("ignore")
import trend_cluster_hand as TH  # HAND list only
H = json.load(open("posters2026_measures.json")); G = json.load(open("posters2026_gridillu.json"))
H.update(json.load(open("posters2026t_measures.json"))); G.update(json.load(open("posters2026t_gridillu.json")))
H.update(json.load(open("posters2026b_measures.json"))); G.update(json.load(open("posters2026b_gridillu.json")))
META = {}
for f in ["/home/claude/corpus2026/posters-2026/meta.csv", "/home/claude/corpus2026/posters-2026b/meta.csv"]:
    for r in csv.DictReader(open(f, encoding="utf-8")): META[r["file"][:-4]] = r
import sys
REL = json.load(open("genre_relabel.json"))["labels"]
def genre(i):
    g = REL.get(i) or META[i]["genre"]
    return {"영화": "행사", "공공": "행사"}.get(g, g)
GROUPS = {"공연": {"공연"}, "전시": {"전시"}, "디자인쪽": {"행사", "디자인·출판"}}
GNAME = sys.argv[1]
ids = sorted(k for k in H if k in META and genre(k) in GROUPS[GNAME])
HAND = TH.HAND
val = lambda i, f: (lambda v: np.nan if v is None else float(v))(G[i].get(f) if f in G[i] else H[i].get(f))
Xh = np.array([[val(i, f) for f in HAND] for i in ids])
for j in range(Xh.shape[1]):
    c = Xh[:, j]; c[np.isnan(c)] = np.nanmedian(c); Xh[:, j] = (rankdata(c) - 1) / (len(c) - 1)
EMB = np.array([H[i]["_emb"] for i in ids])
src = [META[i]["source_site"] for i in ids]
En = EMB / np.linalg.norm(EMB, axis=1, keepdims=True); S = En @ En.T; drop = set()
for a in range(len(ids)):
    for b in range(a):
        if src[a] == src[b] and S[a, b] >= 0.92 and ids[b] not in drop: drop.add(ids[a]); break
keep = [j for j, i in enumerate(ids) if i not in drop]
ids = [ids[j] for j in keep]; Xh = Xh[keep]; EMB = EMB[keep]
Xh = (Xh - Xh.mean(0)) / Xh.std(0)
Xd = PCA(20, random_state=0).fit_transform(EMB); Xd = (Xd - Xd.mean(0)) / Xd.std(0)
SP = {"hand": Xh, "deep": Xd, "both": np.hstack([Xh / np.sqrt(Xh.shape[1]), Xd / np.sqrt(Xd.shape[1])])}
src = np.array([META[i]["source_site"] for i in ids])
maker = np.array([(META[i]["designer_or_studio"].strip() or ("기관:" + META[i]["source_site"])) for i in ids])
GKF = list(GroupKFold(n_splits=10).split(Xh, groups=maker))
fit = lambda Xa, ya: LogisticRegression(penalty="l1", C=0.5, solver="liblinear", class_weight="balanced").fit(Xa, ya)
hd = lambda X: HDBSCAN(min_cluster_size=8, min_samples=4).fit(X)
rng = np.random.default_rng(20261209)


def grp_auc(y):
    s = np.zeros(len(ids))
    for tr, te in GKF:
        s[te] = fit(Xh[tr], y[tr]).decision_function(Xh[te]) if y[tr].sum() >= 2 else 0
    return roc_auc_score(y, s)


P10 = json.load(open("trend_pockets.json")); full = lambda sp, p: [r for r in P10[sp]["pockets"] if r["p"] == p][0]["members"]
OLDMEM = {"k1": set(full("hand", 2)) | set(full("both", 2)) | set(full("deep", 3)), "k2": set(full("deep", 6)) | set(full("both", 1))}
out = {"group": GNAME, "n": len(ids), "series_dropped": len(drop), "spaces": {}}
for name, X in SP.items():
    m = hd(X); lab, prob = m.labels_, m.probabilities_; pockets = sorted(set(lab) - {-1})
    core = {p: np.where((lab == p) & (prob >= 0.5))[0] for p in pockets}; hits = {p: [] for p in pockets}
    for _ in range(100):
        s = np.sort(rng.choice(len(ids), int(0.8 * len(ids)), replace=False)); pos = {j: q for q, j in enumerate(s)}
        l2 = hd(X[s]).labels_
        for p in pockets:
            c = [pos[j] for j in core[p] if j in pos]
            if len(c) < 2: continue
            top, n = Counter(l2[c]).most_common(1)[0]; hits[p].append(n / len(c) if top != -1 else 0.0)
    rec = []
    for p in pockets:
        mm = lab == p; y = mm.astype(int); mk = Counter(maker[mm]); st = float(np.mean(hits[p])) if hits[p] else 0
        r = dict(p=int(p), n=int(mm.sum()), stability=round(st, 2), makers=len(mk), top_maker=mk.most_common(1)[0], top_share=round(mk.most_common(1)[0][1] / mm.sum(), 2),
                 top_source=Counter(src[mm]).most_common(1)[0])
        cen = X[mm].mean(0); r["members"] = [ids[j] for j in np.where(mm)[0][np.argsort(((X[mm] - cen) ** 2).sum(1))]]
        r["old_overlap"] = {k: round(len(OLDMEM[k] & set(r["members"])) / max(1, len(OLDMEM[k] & set(ids))), 2) for k in OLDMEM}
        if st >= 0.6 and len(mk) >= 5 and r["top_share"] <= 0.4:
            auc = grp_auc(y); null = []
            makers = sorted(set(maker))
            for _ in range(100):
                perm = rng.permutation(makers); sel = set(); n = 0
                for g in perm:
                    if n >= y.sum(): break
                    sel.add(g); n += int((maker == g).sum())
                yy = np.isin(maker, list(sel)).astype(int); null.append(grp_auc(yy))
            r["auc"] = round(float(auc), 3); r["p"] = round(float((np.array(null) >= auc).mean() + 1 / 101), 3)
            r["verdict"] = "유행 후보" if r["p"] < 0.05 else "퍼졌지만 재현 약함"
            w0 = fit(Xh, y).coef_[0]; top = [j for j in np.argsort(-np.abs(w0)) if abs(w0[j]) > 0.05][:6]; hh = np.zeros(len(top)); U = sorted(set(maker))
            for _ in range(100):
                gs = rng.choice(U, len(U)); ii = np.concatenate([np.where(maker == g)[0] for g in gs])
                if y[ii].sum() < 2: continue
                hh += np.sign(fit(Xh[ii], y[ii]).coef_[0][top]) == np.sign(w0[top])
            r["signature"] = [(HAND[j], round(float(w0[j]), 2), round(float(h / 100), 2)) for j, h in zip(top, hh) if h / 100 >= 0.8]
        else:
            r["verdict"] = "불안정" if st < 0.6 else "템플릿·관습"
        rec.append(r)
    out["spaces"][name] = dict(noise=round(float((lab == -1).mean()), 2), pockets=rec)
    print(GNAME, len(ids), name, "noise", out["spaces"][name]["noise"], "pockets", len(rec), Counter(r["verdict"] for r in rec))
    for r in rec:
        if r["verdict"] == "유행 후보": print("   ", r["p"], r["n"], r["makers"], r["top_share"], r["auc"], r["old_overlap"], r["signature"][:4])
json.dump(out, open(f"trend_genre_{GNAME}.json", "w"), indent=1, ensure_ascii=False)
