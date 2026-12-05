"""trend-clusters §10: dense pockets via HDBSCAN on the §9 sample (trimmed, series collapsed)."""
import json, sys, warnings
from collections import Counter
import numpy as np
from sklearn.cluster import HDBSCAN
warnings.filterwarnings("ignore")
sys.argv = [sys.argv[0], "--v2"]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import trend_cluster as TC  # rebuilds the §9 spaces (and reruns §9 once; output suppressed)
ids, SP, src, des = TC.ids, TC.SPACES, TC.src, TC.des
rng = np.random.default_rng(20261207); out = {}


def fit(X): return HDBSCAN(min_cluster_size=5, min_samples=3).fit(X)


for name, X in SP.items():
    m = fit(X); lab, prob = m.labels_, m.probabilities_
    pockets = sorted(set(lab) - {-1}); rec = []
    core = {p: np.where((lab == p) & (prob >= 0.5))[0] for p in pockets}
    hits = {p: [] for p in pockets}
    for _ in range(200):
        s = np.sort(rng.choice(len(ids), int(0.8 * len(ids)), replace=False)); pos = {j: q for q, j in enumerate(s)}
        l2 = fit(X[s]).labels_
        for p in pockets:
            c = [pos[j] for j in core[p] if j in pos]
            if len(c) < 2: continue
            cnt = Counter(l2[c]); top, n = cnt.most_common(1)[0]
            hits[p].append(n / len(c) if top != -1 else 0.0)
    for p in pockets:
        mm = lab == p; sc = Counter(src[mm]); dc = Counter(d for d in des[mm] if d)
        cen = X[mm].mean(0); members = [ids[j] for j in np.where(mm)[0][np.argsort(((X[mm] - cen) ** 2).sum(1))]]
        flag = ("출처" if sc.most_common(1)[0][1] / mm.sum() >= 0.8 else "") + (" 작가" if dc and dc.most_common(1)[0][1] / mm.sum() > 0.5 else "")
        rec.append(dict(p=int(p), n=int(mm.sum()), stability=round(float(np.mean(hits[p])) if hits[p] else 0, 2), flag=flag.strip(), top_source=sc.most_common(1)[0], members=members))
    out[name] = dict(noise=round(float((lab == -1).mean()), 2), n_pockets=len(pockets), pockets=rec,
                     eligible=[r["p"] for r in rec if r["stability"] >= 0.6 and not r["flag"]])
    print(name, "noise", out[name]["noise"], "pockets", len(pockets), "eligible", len(out[name]["eligible"]),
          [(r["n"], r["stability"], r["flag"]) for r in rec])
json.dump(out, open("trend_pockets.json", "w"), indent=1, ensure_ascii=False)
