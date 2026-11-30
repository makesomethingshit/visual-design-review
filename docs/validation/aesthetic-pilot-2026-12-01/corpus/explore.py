"""Exploration on the 39 (development set). Everything chosen here is fixed
before the held-out set is measured."""
import csv, math, random, statistics as st, itertools, sys
from pathlib import Path
H = Path(__file__).parent
a = {r["id"]: r for r in csv.DictReader(open(H / "moma39.tsv"), delimiter="\t")}
b = {r["id"]: r for r in csv.DictReader(open(H / "moma39_v2.tsv"), delimiter="\t")}
F1 = ["density", "kappa", "offset", "colours", "colorfulness", "saturation", "hues", "lum_contrast", "edge_density", "texture"]
F2 = ["ground_L", "ground_sat", "hue_entropy", "ortho", "orient_entropy", "hi_freq", "thin", "photo", "log_comps", "largest"]
ids = list(a)
FE = F1 + F2
X = [[float(a[i][f]) for f in F1] + [float(b[i][f]) for f in F2] for i in ids]
Y = [a[i]["style"] for i in ids]
n = len(ids)

def z_fit(rows):
    cols = list(zip(*rows)); return [st.mean(c) for c in cols], [st.pstdev(c) or 1 for c in cols]

def predict(tr, test_x, labels, feats, method, k=3):
    mu, sd = z_fit([X[j] for j in tr])
    zz = lambda v: [(v[f] - mu[f]) / sd[f] for f in feats]
    zt = zz(test_x)
    if method == "nc":
        cents = {}
        for j in tr: cents.setdefault(labels[j], []).append(zz(X[j]))
        return min(cents, key=lambda c: sum((p - st.mean(v[q] for v in cents[c])) ** 2 for q, p in enumerate(zt)))
    if method == "lda":  # diagonal LDA = nearest centroid with pooled within-class variance
        cents = {}
        for j in tr: cents.setdefault(labels[j], []).append(zz(X[j]))
        means = {c: [st.mean(v[q] for v in rows) for q in range(len(feats))] for c, rows in cents.items()}
        var = [sum((v[q] - means[c][q]) ** 2 for c, rows in cents.items() for v in rows) / (len(tr) - len(cents)) or 1 for q in range(len(feats))]
        return min(means, key=lambda c: sum((zt[q] - means[c][q]) ** 2 / var[q] for q in range(len(feats))))
    dists = sorted(((sum((p - q) ** 2 for p, q in zip(zt, zz(X[j]))), labels[j]) for j in tr))[:k]
    votes = {}
    for r, (dd, l) in enumerate(dists): votes[l] = votes.get(l, 0) + 1 + (0.1 if r == 0 else 0)
    return max(votes, key=votes.get)

def fstat(idx, j, labels):
    v = [(labels[i], X[i][j]) for i in idx]; m = st.mean(x for _, x in v); g = {}
    for k, x in v: g.setdefault(k, []).append(x)
    bw = sum(len(s) * (st.mean(s) - m) ** 2 for s in g.values()) / (len(g) - 1)
    wi = sum((x - st.mean(s)) ** 2 for s in g.values() for x in s) / (len(v) - len(g))
    return bw / wi if wi else 0

def loo(labels, feats, method, select=None, k=3):
    hit = 0
    for i in range(n):
        tr = [j for j in range(n) if j != i]
        fs = feats if not select else sorted(feats, key=lambda j: -fstat(tr, j, labels))[:select]
        hit += predict(tr, X[i], labels, fs, method, k) == labels[i]
    return hit

if __name__ == "__main__":
    print("특징별 F")
    for j, f in enumerate(FE): print("  %-15s %.2f" % (f, fstat(range(n), j, Y)))
    allf = list(range(len(FE)))
    for name, feats in (("기존 10", list(range(10))), ("새 10", list(range(10, 20))), ("전체 20", allf)):
        for m in ("nn1", "knn3", "nc", "lda"):
            meth = {"nn1": "knn", "knn3": "knn"}.get(m, m); k = 1 if m == "nn1" else 3
            print("  %-7s %-5s %2d/39" % (name, m, loo(Y, feats, meth, None, k)), end="")
            for s in (4, 6, 8):
                print("  F상위%d %2d" % (s, loo(Y, feats, meth, s, k)), end="")
            print()
