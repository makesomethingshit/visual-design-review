"""Style separation on the MoMA corpus with pixel-only measures (no annotation).

Same photo conditions for every poster (MoMA collection images, 1024 px).
Reports per-feature F, leave-one-out accuracy of nearest-neighbour and
nearest-centroid classifiers (all features, and with feature selection done
inside each fold), and label-permutation p values."""
import csv, math, random, statistics as st, sys
from pathlib import Path
HERE = Path(__file__).parent
rows = list(csv.DictReader(open(HERE / "moma39.tsv"), delimiter="\t"))
F = ["density", "kappa", "offset", "colours", "colorfulness", "saturation", "hues", "lum_contrast", "edge_density", "texture"]
X = [[float(r[f]) for f in F] for r in rows]
Y = [r["style"] for r in rows]
n = len(rows)

def zscore(train_idx, X):
    cols = list(zip(*[X[i] for i in train_idx]))
    mu = [st.mean(c) for c in cols]; sd = [st.pstdev(c) or 1 for c in cols]
    return lambda v: [(a - m) / s for a, m, s in zip(v, mu, sd)]

def fstat(idx, j, labels):
    v = [(labels[i], X[i][j]) for i in idx]; m = st.mean(x for _, x in v); g = {}
    for k, x in v: g.setdefault(k, []).append(x)
    bw = sum(len(a) * (st.mean(a) - m) ** 2 for a in g.values()) / (len(g) - 1)
    wi = sum((x - st.mean(a)) ** 2 for a in g.values() for x in a) / (len(v) - len(g))
    return bw / wi if wi else 0

def loo(labels, method, select=None):
    hit = 0
    for i in range(n):
        tr = [j for j in range(n) if j != i]
        feats = list(range(len(F)))
        if select:
            feats = sorted(feats, key=lambda j: -fstat(tr, j, labels))[:select]
        z = zscore(tr, X); zi = z(X[i])
        if method == "nn":
            j = min(tr, key=lambda j: sum((zi[k] - z(X[j])[k]) ** 2 for k in feats))
            pred = labels[j]
        else:
            cents = {}
            for j in tr: cents.setdefault(labels[j], []).append(z(X[j]))
            pred = min(cents, key=lambda c: sum((zi[k] - st.mean(v[k] for v in cents[c])) ** 2 for k in feats))
        hit += pred == labels[i]
    return hit

if __name__ == "__main__":
    perms = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    sizes = {}
    for y in Y: sizes[y] = sizes.get(y, 0) + 1
    print("표본", n, sizes)
    print("\n특징별 F (df 4, %d; 5%% 기준 약 2.65)" % (n - 5))
    for j, f in enumerate(F):
        g = {}
        for y, x in zip(Y, X): g.setdefault(y, []).append(x[j])
        print("  %-13s F=%5.2f  " % (f, fstat(range(n), j, Y)) + "  ".join("%s %.3f" % (k[:4], st.mean(v)) for k, v in g.items()))
    rng = random.Random(0)
    print("\n leave-one-out 정답 수 / %d, 순열 %d회 p" % (n, perms))
    for name, method, sel in (("최근접 이웃, 전체 10", "nn", None), ("최근접 중심, 전체 10", "nc", None),
                              ("최근접 중심, 폴드 안에서 F 상위 4", "nc", 4), ("최근접 이웃, 폴드 안에서 F 상위 4", "nn", 4)):
        obs = loo(Y, method, sel)
        ps = []
        for _ in range(perms):
            yy = Y[:]; rng.shuffle(yy); ps.append(loo(yy, method, sel))
        p = (1 + sum(h >= obs for h in ps)) / (1 + perms)
        print("  %-30s %2d  순열 평균 %.1f  p = %.3f" % (name, obs, st.mean(ps), p))
