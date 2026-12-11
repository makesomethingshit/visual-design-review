"""§17 tone families: clustering on the tone description only."""
import csv, json, warnings
from collections import Counter
import numpy as np
from scipy.stats import rankdata
from sklearn.cluster import AgglomerativeClustering, HDBSCAN
from sklearn.metrics import adjusted_rand_score
warnings.filterwarnings("ignore")
import tone
T = json.load(open("tone_real.json")); ids = sorted(T)
META = {}
for f in ["/home/claude/corpus2026/posters-2026/meta.csv", "/home/claude/corpus2026/posters-2026b/meta.csv"]:
    for r in csv.DictReader(open(f, encoding="utf-8")): META[r["file"][:-4]] = r
REL = json.load(open("genre_relabel.json"))["labels"]
genre = np.array([{"영화": "행사", "공공": "행사", "행사": "디자인쪽", "디자인·출판": "디자인쪽"}.get(REL.get(i) or META[i]["genre"], REL.get(i) or META[i]["genre"]) for i in ids])
maker = np.array([(META[i]["designer_or_studio"].strip() or ("기관:" + META[i]["source_site"])) for i in ids])
TF = [f"tone_{k}" for k in tone.TONES] + ["L_mean", "L_contrast", "L_high", "L_low", "C_mean", "C_p90", "achromatic", "hue_dispersion", "hue_count", "dh_12", "dL_12"]
M = np.array([[T[i][f] for f in TF] for i in ids], float)
for j in range(M.shape[1]): M[:, j] = (rankdata(M[:, j]) - 1) / (len(M) - 1)
hm = np.radians([T[i]["hue_main"] if T[i]["hue_main"] == T[i]["hue_main"] else 0 for i in ids])
chroma_w = np.array([1 - T[i]["achromatic"] for i in ids])  # hue matters only as far as there is chroma
X = np.hstack([M, (np.column_stack([np.sin(hm), np.cos(hm)]) * chroma_w[:, None] + 1) / 2]); X = (X - X.mean(0)) / X.std(0)
ward = lambda Z, k: AgglomerativeClustering(k, linkage="ward").fit_predict(Z)
rng = np.random.default_rng(20261212); st = {}
for k in range(4, 17):
    full = ward(X, k); a = []
    for _ in range(200):
        s = np.sort(rng.choice(len(ids), int(0.8 * len(ids)), replace=False)); a.append(adjusted_rand_score(full[s], ward(X[s], k)))
    st[k] = round(float(np.mean(a)), 3)
ks = sorted(st); best = max(st.items(), key=lambda kv: (kv[1], -kv[0]))[0]
rule = "max"
if best == ks[-1]:
    for a, b in zip(ks, ks[1:]):
        if st[b] - st[a] < 0.01: best, rule = a, "plateau"; break
lab = ward(X, best)
hd = HDBSCAN(min_cluster_size=15).fit(X); noise = float((hd.labels_ == -1).mean())
fam = []
for c in range(best):
    m = lab == c; mk = Counter(maker[m]); gc = Counter(genre[m])
    cen = {f: float(np.mean([T[i][f] for i in np.array(ids)[m]])) for f in TF}
    dom = sorted([(cen[f"tone_{t}"], t) for t in tone.TONES], reverse=True)[:3]
    name = f"{'·'.join(f'{t} {v:.0%}' for v, t in dom)} | L* {cen['L_mean']:.0f}, C*p90 {cen['C_p90']:.0f}, 무채색 {cen['achromatic']:.0%}, 색상 수 {cen['hue_count']:.1f}"
    near = [ids[j] for j in np.where(m)[0][np.argsort(((X[m] - X[m].mean(0)) ** 2).sum(1))][:12]]
    gtop = gc.most_common(1)[0]
    fam.append(dict(c=c, n=int(m.sum()), makers=len(mk), top_maker_share=round(mk.most_common(1)[0][1] / m.sum(), 2),
                    genres={g: int(v) for g, v in gc.items()}, genre_tone=bool(gtop[1] / m.sum() >= 0.7),
                    cross_genre=bool(gtop[1] / m.sum() < 0.7 and len(mk) >= 10), name=name, centre={k: round(v, 3) for k, v in cen.items()}, near=near))
out = dict(stability=st, k=best, rule=rule, hdbscan_noise=round(noise, 2), families=fam)
json.dump(out, open("tone_families.json", "w"), indent=1, ensure_ascii=False)
print("k", best, rule, "ARI", st[best], "| curve", st, "| hdbscan noise", round(noise, 2))
for f in fam: print(f["c"], f["n"], "makers", f["makers"], "cross" if f["cross_genre"] else ("GENRE" if f["genre_tone"] else "-"), f["genres"], "|", f["name"])
