"""X_alpha, X_flat on all 133 posters and the §26 tests."""
import json, os, sys
from multiprocessing import Pool
import numpy as np
from scipy.stats import rankdata, kruskal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lettering
from groups_run import load


def one(k):
    rgb, lab = lettering._lab(load(k), lettering.N_T)
    return k, dict(X_alpha=lettering.spectral_slope(lab[..., 0]), X_flat=lettering.flat_share(rgb))


if __name__ == "__main__":
    G = json.load(open("groups_results.json"))
    keys, lab = G["keys"], G["labels"]
    with Pool(2) as p:
        R = dict(p.map(one, keys))
    json.dump(R, open("imgtype_materials.json", "w"), indent=0)
    idx = [i for i, k in enumerate(keys) if k in lab]
    y = np.array([lab[keys[i]] for i in idx]); groups = sorted(set(y))
    out = {}
    for m in ["X_alpha", "X_flat"]:
        x = np.array([R[k][m] for k in keys]); r = (rankdata(x) - 1) / (len(x) - 1)
        h = kruskal(*[r[idx][y == g] for g in groups])
        out[m] = dict(H=round(float(h.statistic), 1), p=float(h.pvalue), means={g: round(float(np.mean(x[idx][y == g])), 3) for g in groups}, r=r)
        print(m, "H", out[m]["H"], "p", f"{out[m]['p']:.1e}", out[m]["means"])
    from groups_test import knn_rate
    Xc = np.column_stack([np.array(G["composite"][a]) for a in G["composite"]])[idx]
    X8 = np.column_stack([Xc, out["X_alpha"]["r"][idx], out["X_flat"]["r"][idx]])
    rng = np.random.default_rng(20261204)
    obs = knn_rate(X8, y); null = np.array([knn_rate(X8, rng.permutation(y)) for _ in range(1000)])
    print("composite6+2 knn", round(obs, 3), "null", round(float(null.mean()), 3), "p", float((null >= obs).mean()), "(composite6 alone 0.168)")
    json.dump({m: {k: v for k, v in o.items() if k != "r"} for m, o in out.items()} | {"knn8": dict(knn=obs, null=float(null.mean()), p=float((null >= obs).mean()))},
              open("imgtype_results.json", "w"), indent=1)
