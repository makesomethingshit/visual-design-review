"""Saleh-style colour-histogram + HOG similarity and Kobayashi 3 axes (gyeol prior-work doc §4)."""
import json, math
import numpy as np
from PIL import Image
from skimage.color import rgb2lab
from skimage.feature import hog
from scipy.stats import kruskal
from groups_run import load
import eval2 as E

keys = E.keys


def feats(im):
    im = im.convert("RGB")
    s = 400 / max(im.size); r = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    lab = rgb2lab(np.asarray(r, float) / 255).reshape(-1, 3)
    q = np.clip(((lab + [0, 128, 128]) / [100.01, 256, 256] * 8).astype(int), 0, 7)
    h = np.bincount(q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2], minlength=512).astype(float); h /= h.sum()
    g = np.asarray(im.convert("L").resize((192, 256), Image.LANCZOS), float) / 255
    hg = hog(g, orientations=9, pixels_per_cell=(16, 16), cells_per_block=(2, 2))
    L, a, b = lab.T; C = np.hypot(a, b); hue = np.arctan2(b, a)
    m = C > 8
    warm = float((C[m] * np.cos(hue[m] - math.radians(50))).sum() / C[m].sum()) if m.any() else 0.0
    return h, hg, dict(K_warm=warm, K_soft=float(L.mean() / 100), K_clear=float(min(1, C.mean() / 60)))


if __name__ == "__main__":
    H, G, K = [], [], {}
    for k in keys:
        h, g, kk = feats(load(k)); H.append(h); G.append(g); K[k] = kk
    H, G = np.array(H), np.array(G)
    chi = 0.5 * ((H[:, None] - H[None]) ** 2 / (H[:, None] + H[None] + 1e-12)).sum(-1)
    l2 = np.sqrt(((G[:, None] - G[None]) ** 2).sum(-1))
    tri = np.triu_indices(len(keys), 1)
    D = chi / np.median(chi[tri]) + l2 / np.median(l2[tri])
    np.save("saleh_D.npy", D.astype(np.float32)); json.dump(K, open("kobayashi.json", "w"), indent=0)
    out = {}
    idx = E.idx; n = E.n
    def knn(Dm):
        Dg = Dm[np.ix_(idx, idx)].copy(); Dg[np.eye(n, dtype=bool) | E.same_art] = np.inf
        nn = np.argsort(Dg, 1)[:, :5]; return round(float((E.y[nn] == E.y[:, None]).mean()), 3)
    out["saleh_knn"] = knn(D)
    Dch = chi.copy(); Dhg = l2.copy()
    out["colorhist_only_knn"] = knn(Dch); out["hog_only_knn"] = knn(Dhg)
    for m in ["K_warm", "K_soft", "K_clear"]:
        E.F[m] = E.rk([K[k][m] for k in keys])[idx]
        hh = kruskal(*[E.F[m][E.y == g] for g in sorted(set(E.y))])
        out[m] = dict(H=round(float(hh.statistic), 1), p=float(hh.pvalue), means={g: round(float(np.mean([K[keys[i]][m] for j, i in enumerate(idx) if E.y[j] == g])), 2) for g in sorted(set(E.y))})
    Xk = np.column_stack([E.F[m] for m in ["K_warm", "K_soft", "K_clear"]])
    Dk = ((Xk[:, None] - Xk[None]) ** 2).sum(-1); Dk[np.eye(n, dtype=bool) | E.same_art] = np.inf
    out["kobayashi3_knn"] = round(float((E.y[np.argsort(Dk, 1)[:, :5]] == E.y[:, None]).mean()), 3)
    pos = {k: i for i, k in enumerate(keys)}
    cases = []
    for t in json.load(open("triplet/judged.json")):
        if t["kind"] == "main" and t["judged"] != "same":
            cases.append((t["q"], t["new"] if t["judged"] == "new" else t["old"], t["old"] if t["judged"] == "new" else t["new"]))
    for t in json.load(open("nnr/judged.json")):
        if t["kind"] == "main" and t["judged"] != "same":
            cases.append((t["q"], t["nn"] if t["judged"] == "nn" else t["rand"], t["rand"] if t["judged"] == "nn" else t["nn"]))
    Kall = np.array([[E.rk([K[k][m] for k in keys])[i] for m in ["K_warm", "K_soft", "K_clear"]] for i in range(len(keys))])
    for name, Dm in [("saleh", D), ("colorhist", chi), ("hog", l2), ("kobayashi3", ((Kall[:, None] - Kall[None]) ** 2).sum(-1))]:
        out["judge_" + name] = int(sum(Dm[pos[q], pos[c]] < Dm[pos[q], pos[o]] for q, c, o in cases))
    out["judge_cases"] = len(cases)
    json.dump(out, open("gyeol_results.json", "w"), indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    for k, v in out.items(): print(k, v)
