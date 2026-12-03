"""Score the §29 synthetic placement test."""
import json
import numpy as np
from scipy.stats import rankdata
from sklearn.metrics import roc_auc_score

rows = json.load(open("relation_rows.json"))
det = np.mean([r["R_nbox"] > 0 for r in rows])
print("manipulation check: OCR found text in", round(float(det), 3), "of stimuli;",
      {p: round(float(np.mean([r["R_nbox"] > 0 for r in rows if r["place"] == p])), 2) for p in ("over", "column", "edge")})
TESTS = {"R_over": ("over", +1), "R_split": ("col+edge", +1), "R_edge": ("edge", -1)}


def auc(m, pos, sign):
    r = [x for x in rows if x[m] is not None]
    y = [1 if (x["place"] in ("column", "edge") if pos == "col+edge" else x["place"] == pos) else 0 for x in r]
    if pos == "col+edge":
        r2 = [(x, yy) for x, yy in zip(r, y)]; 
    s = [sign * x[m] for x in r]
    return roc_auc_score(y, s), len(r)


out = {"ocr_detect": float(det)}
for m, (pos, sign) in TESTS.items():
    a, n = auc(m, pos, sign)
    r = [x for x in rows if x[m] is not None]
    z = np.array([x[m] for x in r], float); z = (z - z.mean()) / (z.std() or 1)
    P = np.array([[x["place"] == p for p in ("over", "column", "edge")] for x in r], float)
    C = np.array([[x["kind"] == "photo", x["sat"], x["size"], x["frac"]] for x in r], float)
    C = (C - C.mean(0)) / np.where(C.std(0) > 0, C.std(0), 1)
    X = np.column_stack([P, C])
    b = np.linalg.lstsq(X, z, rcond=None)[0][3:]
    beta = dict(zip(["photo", "sat", "size", "frac"], [round(float(x), 3) for x in b]))
    ok = a >= 0.9 and all(abs(x) <= 0.3 for x in beta.values())
    out[m] = dict(auc=round(float(a), 3), n=n, beta=beta, passed=bool(ok))
    print(m, out[m])
# does the current 6-axis coordinate separate the placements? ranks within the 300 stimuli
def rk(k): x = np.array([r[k] if r[k] is not None else np.nan for r in rows], float); x[np.isnan(x)] = np.nanmedian(x); return (rankdata(x) - 1) / (len(x) - 1)
R = {k: rk(k) for k in ["S_a", "B_a", "O_a", "D_b", "U_a", "components", "P_a", "L_a", "bleed", "F_c", "F_b", "C_e"]}
COMP = {"Om": (R["S_a"] + 1 - R["B_a"] + R["O_a"]) / 3, "Ka": (R["D_b"] + R["U_a"] + R["components"]) / 3, "Pi": (R["P_a"] + 1 - R["L_a"]) / 2,
        "Th": (R["bleed"] + 1 - R["S_a"] + R["B_a"]) / 3, "Up": (R["F_c"] + 1 - R["components"] + R["F_b"]) / 3, "Ps": (R["C_e"] + 1 - R["O_a"]) / 2}
best = {}
for pos in ("over", "column", "edge"):
    y = [1 if r["place"] == pos else 0 for r in rows]
    aucs = {a: round(max(roc_auc_score(y, v), 1 - roc_auc_score(y, v)), 3) for a, v in COMP.items()}
    best[pos] = aucs; print("base6 AUC for", pos, aucs)
out["base6_auc"] = best
json.dump(out, open("relation_results.json", "w"), indent=1)
