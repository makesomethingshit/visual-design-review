"""Corrected evaluation (formulas doc §28): same-designer neighbours excluded; improvement tested against
column-shuffled added features; paired bootstrap for the difference."""
import json, math
import numpy as np
from scipy.stats import rankdata

G = json.load(open("groups_results.json")); keys, lab = G["keys"], G["labels"]
S = json.load(open("groups_sample.json"))
artist = {f"G:{x['id']}": {a.strip() for a in x["artist"].split(",")} for v in S.values() for x in v}
I = json.load(open("imgtype_materials.json")); T = json.load(open("text_materials.json"))
idx = [i for i, k in enumerate(keys) if k in lab]
y = np.array([lab[keys[i]] for i in idx]); arts = [artist[keys[i]] for i in idx]
n = len(idx)
same_art = np.array([[bool(arts[i] & arts[j]) for j in range(n)] for i in range(n)])


def rk(x):
    x = np.array(x, float); x[np.isnan(x)] = np.nanmedian(x); return (rankdata(x) - 1) / (len(x) - 1)


F = {a: np.array(G["composite"][a]) for a in G["composite"]}
F["X_alpha"] = rk([I[k]["X_alpha"] for k in keys]); F["X_flat"] = rk([I[k]["X_flat"] for k in keys])
for m in ["T_n", "T_area", "T_lin", "T_flush", "T_scale", "T_busy"]:
    F[m] = rk([np.nan if T[k][m] is None else (math.log1p(T[k][m]) if m == "T_n" else T[k][m]) for k in keys])
F = {k: v[idx] for k, v in F.items()}
BASE = ["Om", "Ka", "Pi", "Th", "Up", "Ps"]


def per_item(cols, k=5):
    X = np.column_stack([F[c] for c in cols])
    D = ((X[:, None] - X[None]) ** 2).sum(-1)
    D[np.eye(n, dtype=bool) | same_art] = np.inf
    nn = np.argsort(D, 1)[:, :k]
    return (y[nn] == y[:, None]).mean(1)


def compare(add, reps=1000, rng=np.random.default_rng(20261204)):
    base = per_item(BASE).mean()
    obs_items = per_item(BASE + add); obs = obs_items.mean()
    # null: added columns shuffled across posters (keeps their marginal, breaks their link to the poster)
    null = []
    for _ in range(reps):
        perm = rng.permutation(n)
        saved = {c: F[c].copy() for c in add}
        for c in add: F[c] = saved[c][perm]
        null.append(per_item(BASE + add).mean())
        for c in add: F[c] = saved[c]
    null = np.array(null)
    diff = obs_items - per_item(BASE)
    boot = np.array([diff[rng.integers(0, n, n)].mean() for _ in range(2000)])
    return dict(base=round(float(base), 3), with_added=round(float(obs), 3), shuffled_mean=round(float(null.mean()), 3),
                p_vs_shuffled=float((null >= obs).mean()), diff=round(float(diff.mean()), 3),
                diff_ci95=[round(float(np.percentile(boot, 2.5)), 3), round(float(np.percentile(boot, 97.5)), 3)])


if __name__ == "__main__":
    out = {"chance": round(float(np.mean([((y == y[i]) & ~same_art[i]).sum() / (~same_art[i]).sum() for i in range(n)])), 3)}
    out["base6"] = round(float(per_item(BASE).mean()), 3)
    for name, add in [("+X_alpha", ["X_alpha"]), ("+X_flat", ["X_flat"]), ("+X_alpha+X_flat", ["X_alpha", "X_flat"]),
                      ("+text6", ["T_n", "T_area", "T_lin", "T_flush", "T_scale", "T_busy"]),
                      ("+text4(H>13.7)", ["T_n", "T_lin", "T_flush", "T_scale"]),
                      ("+X2+text4", ["X_alpha", "X_flat", "T_n", "T_lin", "T_flush", "T_scale"])]:
        out[name] = compare(add); print(name, out[name])
    print("chance", out["chance"], "base6", out["base6"])
    json.dump(out, open("eval2_results.json", "w"), indent=1)
