"""Family separation with form coordinates, material measures, or both.

Reports per-axis F ratios, leave-one-out nearest-neighbour agreement and a
label-permutation p value for each feature set. Labels come from
labels.json (style labels, once confirmed) or else the designer families."""
import json, math, os, random, statistics as st, sys
from pathlib import Path
os.chdir(os.path.dirname(os.path.abspath(__file__)))
rows = json.load(open("results.json"))
spec = {json.loads(p.read_text())["id"]: json.loads(p.read_text()) for p in Path("specs").glob("*.json")}
FORM = ["u1_density", "u2_asymmetry", "u2b_offset", "u3_hierarchy", "u4_alignment", "u5_module", "u6_curvature", "u8_fill"]
MAT = ["colorfulness", "saturation", "hues", "lum_contrast", "edge_density", "texture", "stroke_weight", "stroke_contrast"]
for r in rows:
    m = spec[r["id"]]["pixels"]["material"]
    r["x"] = dict(r["u"]); r["x"].update({k: m[k] for k in MAT}); r["x"]["colours"] = r["colours"]
labels_file = Path("labels.json")
mode = sys.argv[1] if len(sys.argv) > 1 else "family"
if mode == "style":
    lab = json.loads(labels_file.read_text())
    for r in rows: r["g"] = lab[r["id"]]["style"]
else:
    for r in rows:
        r["g"] = ("스위스" if "스위스" in r["label"] else "일본" if "일본" in r["label"]
                  else "한국" if "한국" in r["label"] else "기타")

def z(cols):
    out = {r["id"]: [] for r in rows}
    for c in cols:
        v = [r["x"][c] for r in rows if r["x"][c] is not None]; m, s = st.mean(v), st.pstdev(v) or 1
        for r in rows: out[r["id"]].append(0.0 if r["x"][c] is None else (r["x"][c] - m) / s)
    return out

def nn_hits(zz, groups):
    hit = 0
    for i, a in enumerate(rows):
        j = min((j for j in range(len(rows)) if j != i),
                key=lambda j: sum((p - q) ** 2 for p, q in zip(zz[a["id"]], zz[rows[j]["id"]])))
        hit += groups[j] == groups[i]
    return hit

def F(c):
    v = [(r["g"], r["x"][c]) for r in rows if r["x"][c] is not None]
    m = st.mean(x for _, x in v); gs = {}
    for k, x in v: gs.setdefault(k, []).append(x)
    if len(gs) < 2 or len(v) <= len(gs): return float("nan")
    bw = sum(len(xs) * (st.mean(xs) - m) ** 2 for xs in gs.values()) / (len(gs) - 1)
    wi = sum((x - st.mean(xs)) ** 2 for xs in gs.values() for x in xs) / (len(v) - len(gs))
    return bw / wi if wi else float("inf")

sizes = {}
for r in rows: sizes[r["g"]] = sizes.get(r["g"], 0) + 1
print("라벨:", mode, sizes)
print("\n축별 F (계열 사이 분산 / 계열 안 분산)")
for c in FORM + ["colours"] + MAT:
    print("  %-16s %.2f" % (c, F(c)))
groups = [r["g"] for r in rows]
rng = random.Random(0)
print("\n최근접 이웃 일치 (leave-one-out) 와 라벨 순열 p (2000회)")
for name, cols in (("형식 8", FORM), ("재료 8+색수", MAT + ["colours"]), ("전체 17", FORM + ["colours"] + MAT)):
    zz = z(cols); obs = nn_hits(zz, groups)
    perm = []
    for _ in range(2000):
        g = groups[:]; rng.shuffle(g); perm.append(nn_hits(zz, g))
    p = (1 + sum(h >= obs for h in perm)) / (1 + len(perm))
    print("  %-10s %d/%d  순열 평균 %.1f  p = %.3f" % (name, obs, len(rows), st.mean(perm), p))
