"""trend-clusters §3: label-free clustering of the 2025–2026 posters, stability-chosen k, confound check."""
import csv, json, warnings
from collections import Counter
import numpy as np
from scipy.stats import rankdata, chi2_contingency
from sklearn.cluster import AgglomerativeClustering
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score
warnings.filterwarnings("ignore")
import sys
V2 = "--v2" in sys.argv
H = json.load(open("posters2026_measures.json")); HG = json.load(open("posters2026_gridillu.json"))
if V2:  # §8: trimmed re-measures replace originals
    H.update(json.load(open("posters2026t_measures.json"))); HG.update(json.load(open("posters2026t_gridillu.json")))
META = {r["file"][:-4]: r for r in csv.DictReader(open("/home/claude/corpus2026/posters-2026/meta.csv", encoding="utf-8"))}
ids_all = sorted(H)
ids = ids_all
HAND = ["K_warm", "K_soft", "K_clear", "D_b", "Y_lower", "U_a", "X_flat", "X_alpha", "P_a", "Z_photo", "Z_person", "S_a", "B_a", "O_a", "C_e",
        "D_a", "F_b", "L_a", "bleed", "T_area", "T_scale", "T_flush", "R_over", "R_split", "R_edge", "Y_contrast", "Y_weight", "Y_terminal", "G_align", "I_rough", "I_stroke"]


def val(i, f):
    v = HG[i].get(f) if f in HG[i] else H[i].get(f)
    return np.nan if v is None else float(v)


Xh = np.array([[val(i, f) for f in HAND] for i in ids])
for j in range(Xh.shape[1]):
    c = Xh[:, j]; c[np.isnan(c)] = np.nanmedian(c); Xh[:, j] = (rankdata(c) - 1) / (len(c) - 1)
Xh = (Xh - Xh.mean(0)) / Xh.std(0)
EMB = np.array([H[i]["_emb"] for i in ids])
series_drop = []
if V2:  # §8: collapse same-source series (cosine >= 0.92), keep earliest number
    En = EMB / np.linalg.norm(EMB, axis=1, keepdims=True); S = En @ En.T; srcs = [META[i]["source_site"] for i in ids]
    for a in range(len(ids)):
        for b in range(a):
            if srcs[a] == srcs[b] and S[a, b] >= 0.92 and ids[b] not in series_drop: series_drop.append(ids[a]); break
    keep = [j for j, i in enumerate(ids) if i not in series_drop]
    ids = [ids[j] for j in keep]; Xh = Xh[keep]; EMB = EMB[keep]
    Xh = (Xh - Xh.mean(0)) / Xh.std(0)
Xd = PCA(20, random_state=0).fit_transform(EMB); Xd = (Xd - Xd.mean(0)) / Xd.std(0)
SPACES = {"hand": Xh, "deep": Xd, "both": np.hstack([Xh / np.sqrt(Xh.shape[1]), Xd / np.sqrt(Xd.shape[1])])}
src = np.array([META[i]["source_site"] for i in ids]); kor = np.array([("KR" if META[i]["country"].strip().lower() in ("korea", "south korea", "republic of korea", "대한민국", "한국") else ("?" if not META[i]["country"].strip() or META[i]["country"].strip().lower() == "unknown" else "other")) for i in ids])
des = np.array([META[i]["designer_or_studio"] or "" for i in ids])


def ward(X, k): return AgglomerativeClustering(k, linkage="ward").fit_predict(X)


def cramer(a, b):
    t = np.array([[np.sum((a == x) & (b == y)) for y in np.unique(b)] for x in np.unique(a)])
    c = chi2_contingency(t)[0]; return float(np.sqrt(c / (t.sum() * (min(t.shape) - 1))))


rng = np.random.default_rng(20261206); out = {}
for name, X in SPACES.items():
    st = {}
    for k in range(6, 21 if V2 else 15):
        full = ward(X, k); a = []
        for _ in range(200):
            s = np.sort(rng.choice(len(ids), int(0.8 * len(ids)), replace=False))
            a.append(adjusted_rand_score(full[s], ward(X[s], k)))
        st[k] = round(float(np.mean(a)), 3)
    best = max(st.items(), key=lambda kv: (kv[1], -kv[0]))[0]
    lab = ward(X, best)
    clusters = []
    for c in range(best):
        m = lab == c; sc = Counter(src[m]); dc = Counter(d for d in des[m] if d)
        cen = X[m].mean(0); near = [ids[j] for j in np.where(m)[0][np.argsort(((X[m] - cen) ** 2).sum(1))][:12]]
        clusters.append(dict(c=c, n=int(m.sum()), top_source=sc.most_common(1)[0], source_share=round(sc.most_common(1)[0][1] / m.sum(), 2),
                             korea=round(float((kor[m] == "KR").mean()), 2), top_designer=(dc.most_common(1)[0] if dc else None), near=near,
                             flag=("출처" if sc.most_common(1)[0][1] / m.sum() >= 0.8 else "") + (" 작가" if dc and dc.most_common(1)[0][1] / m.sum() > 0.5 else "")))
    out[name] = dict(stability=st, k=best, cramer_source=round(cramer(lab, src), 3), cramer_korea=round(cramer(lab, kor), 3), labels=dict(zip(ids, map(int, lab))), clusters=clusters)
    print(name, "k", best, "ARI", st[best], "V_src", out[name]["cramer_source"], "V_kor", out[name]["cramer_korea"], "flags", [c["flag"] for c in clusters if c["flag"]])
    print("   stability", st)
out["series_drop"] = series_drop
json.dump(out, open("trend_cluster_v2.json" if V2 else "trend_cluster.json", "w"), indent=1, ensure_ascii=False)
print("series dropped", len(series_drop))
