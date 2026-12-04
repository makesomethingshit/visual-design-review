import numpy as np


def knn_rate(X, y, k=5):
    D = ((X[:, None] - X[None]) ** 2).sum(-1); np.fill_diagonal(D, np.inf)
    nn = np.argsort(D, 1)[:, :k]
    return float((y[nn] == y[:, None]).mean())




if __name__ == "__main__":
    """Do named style groups cluster in the coordinate spaces? (formulas doc §25)"""
    import json, numpy as np
    from scipy.stats import rankdata, kruskal
    from sklearn.metrics import silhouette_score

    R = json.load(open("groups_materials.json"))
    GRP = json.load(open("groups_sample.json"))
    lab = {f"G:{x['id']}": g for g, v in GRP.items() for x in v}
    keys = sorted(R)
    MAT = ["D_a", "D_b", "S_a", "B_a", "O_a", "U_a", "K_a", "L_a", "G_a", "components", "F_c", "F_b", "P_a", "C_e"]
    raw = {m: np.array([R[k][m] if R[k][m] is not None else 0 for k in keys], float) for m in MAT + ["bleed"]}
    r = {m: (rankdata(x) - 1) / (len(x) - 1) for m, x in raw.items()}
    COMP = {
        "Om": (r["S_a"] + 1 - r["B_a"] + r["O_a"]) / 3,
        "Ka": (r["D_b"] + r["U_a"] + r["components"]) / 3,
        "Pi": (r["P_a"] + 1 - r["L_a"]) / 2,
        "Th": (r["bleed"] + 1 - r["S_a"] + r["B_a"]) / 3,
        "Up": (r["F_c"] + 1 - r["components"] + r["F_b"]) / 3,
        "Ps": (r["C_e"] + 1 - r["O_a"]) / 2,
    }
    idx = [i for i, k in enumerate(keys) if k in lab]
    y = np.array([lab[keys[i]] for i in idx])
    Xc = np.column_stack([COMP[a] for a in COMP])[idx]
    Xm = np.column_stack([r[m] for m in MAT])[idx]
    Z = np.column_stack([r[m] for m in MAT]); Z = Z - Z.mean(0); _, S, Vt = np.linalg.svd(Z, full_matrices=False)
    Xp = (Z @ Vt[:6].T)[idx]
    rng = np.random.default_rng(20261204)


    out = {}
    for name, X in [("composite6", Xc), ("materials14", Xm), ("pca6", Xp)]:
        obs = knn_rate(X, y); null = np.array([knn_rate(X, rng.permutation(y)) for _ in range(1000)])
        sil = float(silhouette_score(X, y)); nsil = np.array([silhouette_score(X, rng.permutation(y)) for _ in range(200)])
        out[name] = dict(knn=round(obs, 3), knn_null=round(float(null.mean()), 3), knn_p=float((null >= obs).mean()),
                         sil=round(sil, 3), sil_null=round(float(nsil.mean()), 3))
        print(name, out[name])
    groups = sorted(set(y))
    H = {}
    for a in COMP:
        v = COMP[a][idx]; h = kruskal(*[v[y == g] for g in groups])
        H[a] = dict(H=round(float(h.statistic), 1), p=float(h.pvalue), means={g: round(float(v[y == g].mean()), 2) for g in groups})
    for m in MAT + ["bleed"]:
        v = r[m][idx]; h = kruskal(*[v[y == g] for g in groups]); H[m] = dict(H=round(float(h.statistic), 1), p=float(h.pvalue))
    print("\nKruskal-Wallis by axis (higher H = separates styles more):")
    for a, s in sorted(H.items(), key=lambda kv: -kv[1]["H"]):
        print(f"  {a:10s} H={s['H']:5.1f} p={s['p']:.1e}")
    print("\ncomposite means by group:")
    print("            " + " ".join(f"{a:>5}" for a in COMP))
    for g in groups:
        print(f"  {g:14s}" + " ".join(f"{H[a]['means'][g]:5.2f}" for a in COMP))
    # per-group kNN in composite space
    D = ((Xc[:, None] - Xc[None]) ** 2).sum(-1); np.fill_diagonal(D, np.inf); nn = np.argsort(D, 1)[:, :5]
    print("\nper-group same-style rate in composite6 (chance ~ (n_g-1)/87):")
    for g in groups:
        m = y == g; print(f"  {g:14s} {float((y[nn[m]] == g).mean()):.2f}  chance {((m.sum()-1)/(len(y)-1)):.2f}")
    json.dump(dict(spaces=out, kruskal=H, keys=keys, composite={a: [round(float(x), 4) for x in v] for a, v in COMP.items()},
                   materials={m: [round(float(x), 5) for x in raw[m]] for m in raw}, labels=lab), open("groups_results.json", "w"), ensure_ascii=False)

