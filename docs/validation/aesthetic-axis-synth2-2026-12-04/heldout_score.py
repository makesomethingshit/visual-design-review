"""Score held-out posters with formulas frozen on the 88 (gyeol doc §8)."""
import json, sys, warnings
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
warnings.filterwarnings("ignore")
import os
ND = os.environ.get("SET") == "newdesigner"
GI_MODE = "--gridillu" in sys.argv
sys.argv = [sys.argv[0], "--typeface"] + (["--gridillu"] if GI_MODE else [])
import style_formula as SF  # builds E.F (ranks over 133) and FEAT incl. typeface; prints the LODO table once
E = SF.E
keys = E.keys; idx = E.idx
SRC = {"K_": json.load(open("kobayashi.json")), "Z_": json.load(open("deep_Z.json")), "R_": json.load(open("relation_real.json")),
       "T_": json.load(open("text_materials.json")), "Y_": json.load(open("typeface.json"))}
M = json.load(open("groups_materials.json")); I = json.load(open("imgtype_materials.json"))


GIJ = json.load(open("gridillu.json")) if GI_MODE else {}


def ref_values(f):
    if f in ("G_align", "G_period", "G_rect", "I_rough", "I_stroke", "Y_lower", "Y_base"): return [GIJ[k][f] for k in keys]
    for p, d in SRC.items():
        if f.startswith(p): return [d[k][f] for k in keys]
    if f.startswith("X_"): return [I[k][f] for k in keys]
    return [M[k][f] for k in keys]


def pct(ref, x):
    r = np.array([v for v in ref if v is not None and not (isinstance(v, float) and np.isnan(v))], float)
    if x is None or (isinstance(x, float) and np.isnan(x)): return 0.5
    return float(np.clip(((r < x).sum() + 0.5 * (r == x).sum()) / (len(r) - 1), 0, 1))


Xtr = np.column_stack([E.F[f] for f in SF.FEAT]); mu, sd = Xtr.mean(0), Xtr.std(0)
Xtr = (Xtr - mu) / sd
HO = json.load(open("newdesigner_sample.json" if ND else "heldout_sample.json")); H = json.load(open("newdesigner_measures.json" if ND else "heldout_measures.json"))
if GI_MODE:
    HG = json.load(open("newdesigner_gridillu.json" if ND else "heldout_gridillu.json"))
    for i in H: H[i].update(HG[i])
hid = [x["id"] for v in HO.values() for x in v]; hy = np.array([g for g, v in HO.items() for x in v])
newd = np.array([x.get("new_designer", True) for v in HO.values() for x in v])
Xho = np.array([[pct(ref_values(f), H[i].get(f)) for f in SF.FEAT] for i in hid]); Xho = (Xho - mu) / sd
groups = sorted(set(E.y)); S = np.zeros((len(hid), len(groups))); out = {}
for gi, g in enumerate(groups):
    clf = LogisticRegression(penalty="l1", C=0.5, solver="liblinear", class_weight="balanced").fit(Xtr, (E.y == g).astype(int))
    S[:, gi] = clf.decision_function(Xho)
    yy = (hy == g).astype(int)
    out[g] = dict(n_pos=int(yy.sum()), auc=round(float(roc_auc_score(yy, S[:, gi])), 3) if 0 < yy.sum() < len(yy) else None)
acc = float((np.array(groups)[S.argmax(1)] == hy).mean())
rng = np.random.default_rng(20261205)
null = np.array([(np.array(groups)[S.argmax(1)] == rng.permutation(hy)).mean() for _ in range(2000)])
out["top1"] = round(acc, 3); out["top1_perm_p"] = float((null >= acc).mean()); out["n"] = len(hid)
print("\nHELD-OUT:")
for g in groups: print(f"  {g:15s} n+={out[g]['n_pos']:2d} AUC={out[g]['auc']}")
print("  top-1", out["top1"], "chance 0.125, permutation p", out["top1_perm_p"])
from collections import Counter
conf = Counter((a, b) for a, b in zip(hy, np.array(groups)[S.argmax(1)]))
out["confusion"] = {f"{a}->{b}": c for (a, b), c in sorted(conf.items())}
json.dump(out, open(("newdesigner" if ND else "heldout") + ("_results_gridillu.json" if GI_MODE else "_results.json"), "w"), indent=1, ensure_ascii=False)
# breakdown: posters by designers already in the 88 vs new designers (same-designer inflation check)
pred = np.array(groups)[S.argmax(1)]
out["top1_seen_designer"] = round(float((pred == hy)[~newd].mean()), 3); out["n_seen"] = int((~newd).sum())
out["new_designer"] = [dict(id=i, true=t, pred=p, rank_true=int((S[k] > S[k, groups.index(t)]).sum()) + 1)
                       for k, (i, t, p) in enumerate(zip(hid, hy, pred)) if newd[k]]
print("  top-1 seen-designer", out["top1_seen_designer"], "n", out["n_seen"])
for d in out["new_designer"]: print("  new designer", d)
json.dump(out, open(("newdesigner" if ND else "heldout") + ("_results_gridillu.json" if GI_MODE else "_results.json"), "w"), indent=1, ensure_ascii=False)

# designer-blocked permutation of per-style AUC (gyeol §14): shuffle the designer->style map
if ND:
    hart = np.array([x["artist"].split(",")[0].strip() for v in HO.values() for x in v])
    dsty = {a: hy[list(hart).index(a)] for a in set(hart)}; A = sorted(dsty)
    rng2 = np.random.default_rng(20261208); nulls = {g: [] for g in groups}
    for _ in range(2000):
        pm = dict(zip(A, rng2.permutation([dsty[a] for a in A]))); lab = np.array([pm[a] for a in hart])
        for gi, g in enumerate(groups):
            yy = lab == g
            if 0 < yy.sum() < len(yy): nulls[g].append(roc_auc_score(yy, S[:, gi]))
    out["perm_designer"] = {g: dict(n_pos=out[g]["n_pos"], auc=out[g]["auc"], p=round(float((np.array(nulls[g]) >= out[g]["auc"]).mean()), 4) if out[g]["auc"] is not None and nulls[g] else None)
                            for g in groups if out[g]["n_pos"] >= 10}
    print("designer-blocked:", out["perm_designer"])
    json.dump(out, open(("newdesigner" if ND else "heldout") + ("_results_gridillu.json" if GI_MODE else "_results.json"), "w"), indent=1, ensure_ascii=False)
