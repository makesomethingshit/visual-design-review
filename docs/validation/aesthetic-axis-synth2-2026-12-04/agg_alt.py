"""gyeol §13: evaluate aggregation alternatives (L1 rho, rho to original, Kruskal-Wallis H over 8 styles)."""
import json, warnings
import numpy as np
from scipy.stats import spearmanr, kruskal
from scipy import ndimage as ndi
warnings.filterwarnings("ignore")
import eval2 as E
R = json.load(open("l1_boxes.json")); KINDS = ["r800", "jpg60", "crop1"]
lab = {E.keys[i]: y for i, y in zip(E.idx, E.y)}


def wmed(v, w):
    o = np.argsort(v); v, w = np.asarray(v)[o], np.asarray(w)[o]; c = np.cumsum(w); return float(v[np.searchsorted(c, c[-1] / 2)])


def agg(vals, ws, how):
    if not vals: return None
    v, w = np.array(vals, float), np.array(ws, float)
    if how == "A0": return float((v * w).sum() / w.sum())
    if how == "A1": return float(np.median(v))
    if how == "A2": return wmed(v, w)
    if how == "A3":
        o = np.argsort(-w)[:5]; return float((v[o] * w[o]).sum() / w[o].sum())


def ymeas(r, m, how):
    if m == "T_lin":
        b = r["boxes"]
        if not b: return None
        ax = [float(min(x["ang"], 180 - x["ang"]) < 3 or abs(x["ang"] - 90) < 3) for x in b]
        return agg(ax, [x["a"] for x in b], how)
    if m == "Y_base":
        pr = [(x["Y_base"], x["a"]) for x in r["boxes"] if x["Y_base"] is not None]
    else:
        pr = [(x["Y"][m], x["a"]) for x in r["boxes"] if x["Y"] and x["Y"].get(m) is not None]
    return agg([p[0] for p in pr], [p[1] for p in pr], how) if pr else None


def gper(r, how):
    W = r["W"]; tb = [x for x in r["boxes"] if min(x["ang"], 180 - x["ang"]) < 3]
    if how == "B2" and tb:
        mh = np.median([x["h"] for x in tb]); tb = [x for x in tb if x["h"] >= mh]
    el = [(x["x0"], x["x1"]) for x in tb] + [(p[0], p[1]) for p in r["pics"]]
    if len(el) < 4: return None
    sig = np.zeros(W)
    for a, b in el: sig[int(min(W - 1, max(0, a)))] = 1; sig[int(min(W - 1, max(0, b)))] = 1
    sig = ndi.gaussian_filter1d(sig, (0.005 if how == "B0" else 0.01) * W); sig -= sig.mean()
    ac = np.correlate(sig, sig, "full")[W - 1:]
    return float(ac[int(W / 12):int(W / 3)].max() / ac[0]) if ac[0] > 0 else None


def evaluate(fn):
    V = {k: {kd: fn(R[k][kd]) for kd in ["orig"] + KINDS} for k in R}
    l1 = {}
    for kd in KINDS:
        pr = [(V[k]["orig"], V[k][kd]) for k in V if V[k]["orig"] is not None and V[k][kd] is not None]
        l1[kd] = round(float(spearmanr(*np.array(pr).T).statistic), 3)
    g = {}
    for k in V:
        if k in lab and V[k]["orig"] is not None: g.setdefault(lab[k], []).append(V[k]["orig"])
    H = kruskal(*g.values()).statistic
    return V, l1, round(float(H), 1)


out = {}
for m in ["Y_contrast", "Y_weight", "Y_terminal", "Y_cond", "Y_base", "T_lin"]:
    base, _, _ = evaluate(lambda r: ymeas(r, m, "A0"))
    for how in ["A0", "A1", "A2", "A3"]:
        V, l1, H = evaluate(lambda r: ymeas(r, m, how))
        pr = [(base[k]["orig"], V[k]["orig"]) for k in V if base[k]["orig"] is not None and V[k]["orig"] is not None]
        rho0 = round(float(spearmanr(*np.array(pr).T).statistic), 3)
        out[f"{m}/{how}"] = dict(l1=l1, passed=min(l1.values()) >= 0.9, rho_to_A0=rho0, H=H)
base, _, _ = evaluate(lambda r: gper(r, "B0"))
for how in ["B0", "B1", "B2"]:
    V, l1, H = evaluate(lambda r: gper(r, how))
    pr = [(base[k]["orig"], V[k]["orig"]) for k in V if base[k]["orig"] is not None and V[k]["orig"] is not None]
    out[f"G_period/{how}"] = dict(l1=l1, passed=min(l1.values()) >= 0.9, rho_to_A0=round(float(spearmanr(*np.array(pr).T).statistic), 3), H=H)
json.dump(out, open("agg_alt_results.json", "w"), indent=1)
for k, v in out.items(): print(f"{k:18s} {'PASS' if v['passed'] else 'fail'} L1={v['l1']} rho0={v['rho_to_A0']} H={v['H']}")
