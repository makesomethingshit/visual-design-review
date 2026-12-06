"""Pick triplets where adding the new measures (X_alpha, X_flat, R_over, R_split, R_edge) changed a poster's 5 nearest
neighbours (formulas doc §30). Labels are never shown to the judge."""
import json, math, random
import numpy as np
from scipy.stats import rankdata

G = json.load(open("groups_results.json")); keys = G["keys"]
S = json.load(open("groups_sample.json"))
artist = {f"G:{x['id']}": {a.strip() for a in x["artist"].split(",")} for v in S.values() for x in v}
I = json.load(open("imgtype_materials.json")); Rr = json.load(open("relation_real.json"))


def rk(x):
    x = np.array(x, float); x[np.isnan(x)] = np.nanmedian(x); return (rankdata(x) - 1) / (len(x) - 1)


base = np.column_stack([np.array(G["composite"][a]) for a in ["Om", "Ka", "Pi", "Th", "Up", "Ps"]])
new = np.column_stack([base, rk([I[k]["X_alpha"] for k in keys]), rk([I[k]["X_flat"] for k in keys])] +
                      [rk([np.nan if Rr[k][m] is None else Rr[k][m] for k in keys]) for m in ["R_over", "R_split", "R_edge"]])
n = len(keys)
same = np.array([[i == j or bool(artist.get(keys[i], set()) & artist.get(keys[j], set())) for j in range(n)] for i in range(n)])


def nn(X):
    D = ((X[:, None] - X[None]) ** 2).sum(-1); D[same] = np.inf
    return np.argsort(D, 1), D


ob, Db = nn(base); on, Dn = nn(new)
cands = []
for i in range(n):
    b5, n5 = list(ob[i, :5]), list(on[i, :5])
    came = [j for j in n5 if j not in b5]; left = [j for j in b5 if j not in n5]
    if came and left:
        cands.append(dict(q=keys[i], new=keys[came[0]], old=keys[left[-1]]))
rnd = random.Random(20261204); rnd.shuffle(cands)
pick = cands[:30]
rep = rnd.sample(pick, 4)
trials = [dict(t, kind="main") for t in pick] + [dict(t, kind="repeat") for t in rep]
rnd.shuffle(trials)
for k, t in enumerate(trials):
    t["n"] = k + 1; t["new_left"] = rnd.random() < 0.5
json.dump(dict(n_changed=len(cands), n_total=n, trials=trials), open("triplets.json", "w"), indent=1)
print(len(cands), "of", n, "posters had a changed neighbour;", len(trials), "trials")
