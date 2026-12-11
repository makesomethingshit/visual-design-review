"""gyeol §17: manipulation check (target measure moves) and style-score shift per handle pair; §9 formulas frozen on the 88."""
import json, sys, warnings
import numpy as np
from scipy.stats import binomtest
from sklearn.linear_model import LogisticRegression
warnings.filterwarnings("ignore")
sys.argv = [sys.argv[0], "--typeface", "--gridillu"]
import style_formula as SF
E = SF.E; keys = E.keys
SRC = {"K_": json.load(open("kobayashi.json")), "Z_": json.load(open("deep_Z.json")), "R_": json.load(open("relation_real.json")),
       "T_": json.load(open("text_materials.json")), "Y_": json.load(open("typeface.json"))}
M = json.load(open("groups_materials.json")); I = json.load(open("imgtype_materials.json")); GIJ = json.load(open("gridillu.json"))
GI = ("G_align", "G_period", "G_rect", "I_rough", "I_stroke", "Y_lower", "Y_base")


def ref_values(f):
    if f in GI: return [GIJ[k][f] for k in keys]
    for p, d in SRC.items():
        if f.startswith(p): return [d[k][f] for k in keys]
    if f.startswith("X_"): return [I[k][f] for k in keys]
    return [M[k][f] for k in keys]


REF = {f: np.array([v for v in ref_values(f) if v is not None and not (isinstance(v, float) and np.isnan(v))], float) for f in SF.FEAT}
def pct(f, x):
    r = REF[f]
    if x is None or (isinstance(x, float) and np.isnan(x)): return 0.5
    return float(np.clip(((r < x).sum() + 0.5 * (r == x).sum()) / (len(r) - 1), 0, 1))


Xtr = np.column_stack([E.F[f] for f in SF.FEAT]); mu, sd = Xtr.mean(0), Xtr.std(0); Xtr = (Xtr - mu) / sd
groups = sorted(set(E.y)); CLF = {g: LogisticRegression(penalty="l1", C=0.5, solver="liblinear", class_weight="balanced").fit(Xtr, (E.y == g).astype(int)) for g in groups}
H = json.load(open("handles_measures.json")); HG = json.load(open("handles_gridillu.json"))
for i in H: H[i].update(HG[i])
SPEC = {"S1_lower": ("Y_lower", {"swiss": +1, "psychedelic": -1}), "S2_warm": ("K_warm", {"constructivist": +1}),
        "S3_soft": ("K_soft", {"newwave": +1}), "S4_edges": ("D_b", {"psychedelic": +1})}


def score(pid):
    x = (np.array([pct(f, H[pid].get(f)) for f in SF.FEAT]) - mu) / sd
    return {g: float(CLF[g].decision_function(x[None])[0]) for g in groups}


out = {}
for name, (meas, targets) in SPEC.items():
    ids = sorted({p[:-3] for p in H if p.startswith(name)})
    dm = [(H[i + "_hi"].get(meas), H[i + "_lo"].get(meas)) for i in ids]
    ok = [hi is not None and lo is not None and hi > lo for hi, lo in dm]
    S = {i: (score(i + "_lo"), score(i + "_hi")) for i in ids}
    rec = dict(n=len(ids), manip_ok=round(float(np.mean(ok)), 3), manip_none=int(sum(hi is None or lo is None for hi, lo in dm)), styles={})
    for g in groups:
        d = np.array([S[i][1][g] - S[i][0][g] for i in ids])
        k = int((d > 0).sum()); nz = int((d != 0).sum())
        rec["styles"][g] = dict(median_delta=round(float(np.median(d)), 3), up=round(k / len(d), 3), p_sign=float(binomtest(k, nz).pvalue) if nz else 1.0,
                                target=targets.get(g, 0))
    for g, sgn in targets.items():
        st = rec["styles"][g]; frac = st["up"] if sgn > 0 else 1 - st["up"]
        st["passed"] = bool(frac >= 0.8 and st["p_sign"] < 0.01)
    out[name] = rec
json.dump(out, open("handles_results.json", "w"), indent=1)
for name, r in out.items():
    print(name, "manip", r["manip_ok"], "none", r["manip_none"])
    for g, st in r["styles"].items():
        flag = ("TARGET " + ("PASS" if st.get("passed") else "fail")) if st["target"] else ("side" if st["p_sign"] < 0.01 else "")
        print(f"   {g:15s} med Δ {st['median_delta']:+.2f} up {st['up']:.2f} p {st['p_sign']:.3g} {flag}")
# how often the target style becomes / stays the top style
top = {}
for name, (meas, targets) in SPEC.items():
    ids = sorted({p[:-3] for p in H if p.startswith(name)})
    for g, sgn in targets.items():
        lo = np.mean([max(score(i + "_lo"), key=score(i + "_lo").get) == g for i in ids]); hi = np.mean([max(score(i + "_hi"), key=score(i + "_hi").get) == g for i in ids])
        top[f"{name}/{g}"] = dict(top1_lo=round(float(lo), 2), top1_hi=round(float(hi), 2))
from collections import Counter
base = Counter(max(score(i), key=score(i).get) for i in H if i.endswith("_lo") and i.startswith("S4"))
out["top1_share"] = top; out["base_top_style_S4lo"] = dict(base)
json.dump(out, open("handles_results.json", "w"), indent=1)
print(top); print("baseline top style (S4 lo):", dict(base))
