"""§32 evaluation."""
import json, math
import numpy as np
from scipy.stats import spearmanr
import eval2 as E

keys = E.keys; idx = E.idx; n = E.n
Z = json.load(open("deep_Z.json")); EM = np.load("deep_E.npy")
Rr = json.load(open("relation_real.json"))
for m in ["Z_person", "Z_obj", "Z_photo"]:
    E.F[m] = E.rk([Z[k][m] for k in keys])[idx]
for m in ["R_over", "R_split", "R_edge"]:
    E.F[m] = E.rk([np.nan if Rr[k][m] is None else Rr[k][m] for k in keys])[idx]
CUR = ["X_alpha", "X_flat", "R_over", "R_split", "R_edge"]
E.BASE = ["Om", "Ka", "Pi", "Th", "Up", "Ps"] + CUR
out = {"current11": round(float(E.per_item(E.BASE).mean()), 3), "chance": 0.098}
out["+Z3"] = E.compare(["Z_person", "Z_obj", "Z_photo"])
print("current11", out["current11"], "+Z3", out["+Z3"])
# embedding kNN on the labelled set (cosine), same designer excluded
Eg = EM[idx]; Dg = 1 - Eg @ Eg.T; Dg[np.eye(n, dtype=bool) | E.same_art] = np.inf
nn = np.argsort(Dg, 1)[:, :5]; out["resnet_knn"] = round(float((E.y[nn] == E.y[:, None]).mean()), 3)
print("resnet50 knn", out["resnet_knn"])
# agreement with the judge's decisive answers (§30, §31)
pos = {k: i for i, k in enumerate(keys)}
Dall = 1 - EM @ EM.T
G = json.load(open("groups_results.json"))
I = json.load(open("imgtype_materials.json"))
def col(vals): return E.rk(vals)
cur = np.column_stack([np.array(G["composite"][a]) for a in ["Om", "Ka", "Pi", "Th", "Up", "Ps"]] +
                      [col([I[k]["X_alpha"] for k in keys]), col([I[k]["X_flat"] for k in keys])] +
                      [col([np.nan if Rr[k][m] is None else Rr[k][m] for k in keys]) for m in ["R_over", "R_split", "R_edge"]])
curZ = np.column_stack([cur] + [col([Z[k][m] for k in keys]) for m in ["Z_person", "Z_obj", "Z_photo"]])
base6 = cur[:, :6]
def d(X, a, b): return float(((X[pos[a]] - X[pos[b]]) ** 2).sum())
cases = []
for t in json.load(open("triplet/judged.json")):
    if t["kind"] == "main" and t["judged"] != "same":
        cases.append((t["q"], t["new"] if t["judged"] == "new" else t["old"], t["old"] if t["judged"] == "new" else t["new"]))
for t in json.load(open("nnr/judged.json")):
    if t["kind"] == "main" and t["judged"] != "same":
        cases.append((t["q"], t["nn"] if t["judged"] == "nn" else t["rand"], t["rand"] if t["judged"] == "nn" else t["nn"]))
agree = {}
for name, f in [("base6", lambda a, b: d(base6, a, b)), ("current11", lambda a, b: d(cur, a, b)), ("current11+Z3", lambda a, b: d(curZ, a, b)),
                ("resnet50", lambda a, b: float(Dall[pos[a], pos[b]]))]:
    agree[name] = sum(f(q, ch) < f(q, ot) for q, ch, ot in cases)
out["judge_agreement"] = dict(cases=len(cases), **agree); print("agreement with judge's decisive picks", out["judge_agreement"])
# Mantel: interpretable distance vs embedding distance
tri = np.triu_indices(len(keys), 1)
def dist(X): return ((X[:, None] - X[None]) ** 2).sum(-1)[tri]
De = Dall[tri]
rng = np.random.default_rng(20261204)
for name, X in [("current11", cur), ("current11+Z3", curZ)]:
    r = spearmanr(dist(X), De).statistic
    null = []
    for _ in range(200):
        p = rng.permutation(len(keys)); null.append(spearmanr(dist(X[p]), De).statistic)
    out["mantel_" + name] = dict(rho=round(float(r), 3), p=float((np.array(null) >= r).mean()))
    print("mantel", name, out["mantel_" + name])
# single features vs embedding distance
single = {}
for j, m in enumerate(["Om", "Ka", "Pi", "Th", "Up", "Ps", "X_alpha", "X_flat", "R_over", "R_split", "R_edge", "Z_person", "Z_obj", "Z_photo"]):
    single[m] = round(float(spearmanr(dist(curZ[:, [j]]), De).statistic), 3)
out["mantel_single"] = single; print("single-feature rho with embedding distance", dict(sorted(single.items(), key=lambda kv: -kv[1])))
json.dump(out, open("deep_results.json", "w"), indent=1)
