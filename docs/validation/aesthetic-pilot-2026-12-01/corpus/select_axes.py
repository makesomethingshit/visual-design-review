"""Pick candidate axes without labels: reliability, spread, non-redundancy.

reliability: Spearman between the original measurement (1024px image, 400px,
no crop) and two re-measurements (512px image at 400px; 512px at 256px with a
3% inner crop). spread: share of the range covered by the middle 80% and the
largest gap between neighbours. redundancy: |Spearman| with the anchors and with
axes already picked."""
import csv, json, statistics as st
from pathlib import Path
H = Path(__file__).parent
K = ["density", "kappa", "offset", "colours", "colorfulness", "saturation", "hues", "lum_contrast", "edge_density", "texture",
     "ground_L", "ground_sat", "hue_entropy", "ortho", "orient_entropy", "hi_freq", "thin", "photo", "log_comps", "largest"]
a = {r["id"]: r for r in csv.DictReader(open(H / "moma39.tsv"), delimiter="\t")}
b = {r["id"]: r for r in csv.DictReader(open(H / "moma39_v2.tsv"), delimiter="\t")}
ids = list(a)
orig = {i: [float(a[i][k]) if k in a[i] else float(b[i][k]) for k in K] for i in ids}
rt = json.load(open(H / "retest.json"))

def rank(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]: j += 1
        for t in range(i, j + 1): r[o[t]] = (i + j) / 2
        i = j + 1
    return r

def sp(x, y):
    rx, ry = rank(x), rank(y); mx, my = st.mean(rx), st.mean(ry)
    num = sum((p - mx) * (q - my) for p, q in zip(rx, ry))
    den = (sum((p - mx) ** 2 for p in rx) * sum((q - my) ** 2 for q in ry)) ** .5
    return num / den if den else 0.0

col = lambda src, j: [src[i][j] for i in ids]
rows = []
for j, k in enumerate(K):
    o = col(orig, j)
    rel = min(sp(o, col(rt["a"], j)), sp(o, col(rt["b"], j)))
    s = sorted(o); lo, hi = s[0], s[-1]; rngv = (hi - lo) or 1
    mid = (s[int(0.9 * (len(s) - 1))] - s[int(0.1 * (len(s) - 1))]) / rngv
    gap = max(q - p for p, q in zip(s, s[1:])) / rngv
    distinct = len(set(o))
    rows.append((k, rel, mid, gap, distinct))
print("%-15s %6s %6s %6s %5s" % ("candidate", "재현", "중앙80%", "최대틈", "값수"))
for k, rel, mid, gap, dn in rows:
    print("%-15s %6.2f %6.2f %6.2f %5d" % (k, rel, mid, gap, dn))

ANCHORS = ["density", "kappa"]   # pixel stand-ins for axes the user already accepted (u1 area, u2 symmetry)
ok = [k for k, rel, mid, gap, dn in rows if rel >= 0.8 and mid >= 0.5 and gap <= 0.35 and dn >= 6 and k not in ANCHORS + ["offset"]]
print("\n1·2 기준 통과:", ok)
picked = []
order = sorted(ok, key=lambda k: -[r for r in rows if r[0] == k][0][1])
for k in order:
    j = K.index(k); o = col(orig, j)
    red = max([abs(sp(o, col(orig, K.index(x)))) for x in ANCHORS + picked] or [0])
    print("  %-15s 기존·선택 축과 최대 |ρ| = %.2f" % (k, red), "→ 채택" if red < 0.6 else "→ 중복")
    if red < 0.6: picked.append(k)
print("\n선정:", picked)
print("\n선정 축끼리 |ρ|")
for x in picked:
    print("  %-14s" % x + " ".join("%5.2f" % abs(sp(col(orig, K.index(x)), col(orig, K.index(y)))) for y in picked))
json.dump(picked, open(H / "picked_axes.json", "w"))
