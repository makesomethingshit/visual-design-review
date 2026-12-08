"""§16.3: tone-only vs hand measures vs both, for genre (3-way) and recurring gyeol A/B; maker-grouped CV."""
import csv, json, warnings
import numpy as np
from scipy.stats import rankdata
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, balanced_accuracy_score
from sklearn.model_selection import GroupKFold
warnings.filterwarnings("ignore")
import trend_cluster_hand as TH, tone
T = json.load(open("tone_real.json")); ids = sorted(T)
H = {}; G = {}
for a, b in [("posters2026", ""), ("posters2026t", ""), ("posters2026b", "")]:
    H.update(json.load(open(f"{a}_measures.json"))); G.update(json.load(open(f"{a}_gridillu.json")))
META = {}
for f in ["/home/claude/corpus2026/posters-2026/meta.csv", "/home/claude/corpus2026/posters-2026b/meta.csv"]:
    for r in csv.DictReader(open(f, encoding="utf-8")): META[r["file"][:-4]] = r
REL = json.load(open("genre_relabel.json"))["labels"]
genre = lambda i: {"영화": "행사", "공공": "행사", "행사": "디자인쪽", "디자인·출판": "디자인쪽"}.get(REL.get(i) or META[i]["genre"], REL.get(i) or META[i]["genre"])
maker = np.array([(META[i]["designer_or_studio"].strip() or ("기관:" + META[i]["source_site"])) for i in ids])
TF = [f"tone_{k}" for k in tone.TONES] + ["L_mean", "L_contrast", "L_high", "L_low", "C_mean", "C_p90", "achromatic", "hue_dispersion", "hue_count", "dh_12", "dL_12"]


def rk(M):
    M = np.array(M, float)
    for j in range(M.shape[1]):
        c = M[:, j]; c[np.isnan(c)] = np.nanmedian(c); M[:, j] = (rankdata(c) - 1) / (len(c) - 1)
    return (M - M.mean(0)) / (M.std(0) + 1e-9)


hm = np.radians([T[i]["hue_main"] if T[i]["hue_main"] == T[i]["hue_main"] else 0 for i in ids])
Xa = np.hstack([rk([[T[i][f] for f in TF] for i in ids]), np.column_stack([np.sin(hm), np.cos(hm)])])
v = lambda i, f: (lambda x: np.nan if x is None else float(x))(G[i].get(f) if f in G[i] else H[i].get(f))
Xb = rk([[v(i, f) for f in TH.HAND] for i in ids]); Xc = np.hstack([Xa, Xb])
SETS = {"a_tone": Xa, "b_hand": Xb, "c_both": Xc}; NAMES = {"a_tone": TF + ["hue_sin", "hue_cos"], "b_hand": TH.HAND, "c_both": TF + ["hue_sin", "hue_cos"] + TH.HAND}
rng = np.random.default_rng(20261208); out = {}

# 1) genre
gl = np.array([genre(i) for i in ids]); m = np.isin(gl, ["공연", "전시", "디자인쪽"]); y = gl[m]; mk = maker[m]
folds = list(GroupKFold(10).split(Xa[m], groups=mk)); preds = {}
for k, X in SETS.items():
    p = np.empty(m.sum(), dtype=object)
    for tr, te in folds:
        p[te] = LogisticRegression(C=0.5, class_weight="balanced", max_iter=3000).fit(X[m][tr], y[tr]).predict(X[m][te])
    preds[k] = p
U = np.unique(mk); boot = {"a-b": [], "c-b": []}
for _ in range(1000):
    gs = rng.choice(U, len(U)); ii = np.concatenate([np.where(mk == g)[0] for g in gs])
    ba = {k: balanced_accuracy_score(y[ii], preds[k][ii]) for k in SETS}
    boot["a-b"].append(ba["a_tone"] - ba["b_hand"]); boot["c-b"].append(ba["c_both"] - ba["b_hand"])
out["genre"] = dict(n=int(m.sum()), counts={g: int((y == g).sum()) for g in np.unique(y)},
                    bal_acc={k: round(balanced_accuracy_score(y, preds[k]), 3) for k in SETS},
                    ci={k: [round(float(x), 3) for x in np.percentile(v_, [2.5, 97.5])] for k, v_ in boot.items()})
out["genre"]["ratio_a_over_b"] = round(out["genre"]["bal_acc"]["a_tone"] / out["genre"]["bal_acc"]["b_hand"], 3)
print("genre", out["genre"])

# 2) recurring gyeol A, B (members from trend1001 'both' space)
P = json.load(open("trend1001.json"))["spaces"]["both"]["pockets"]
A = [r for r in P if r["verdict"] == "유행 후보" and r["n"] == 28][0]["members"]; B = [r for r in P if r["verdict"] == "유행 후보" and r["n"] == 10][0]["members"]
folds_all = list(GroupKFold(10).split(Xa, groups=maker))
for name, mem in [("A_white_minimal_type", [i for i in A if i in T]), ("B_maximal_colour_illustration", [i for i in B if i in T])]:
    yy = np.array([i in set(mem) for i in ids]).astype(int); sc = {}
    for k, X in SETS.items():
        s = np.zeros(len(ids))
        for tr, te in folds_all:
            s[te] = LogisticRegression(penalty="l1", C=0.5, solver="liblinear", class_weight="balanced").fit(X[tr], yy[tr]).decision_function(X[te]) if yy[tr].sum() >= 2 else 0
        sc[k] = s
    bt = {"a-b": [], "c-b": []}
    for _ in range(1000):
        gs = rng.choice(np.unique(maker), len(np.unique(maker))); ii = np.concatenate([np.where(maker == g)[0] for g in gs])
        if 0 < yy[ii].sum() < len(ii):
            au = {k: roc_auc_score(yy[ii], sc[k][ii]) for k in SETS}; bt["a-b"].append(au["a_tone"] - au["b_hand"]); bt["c-b"].append(au["c_both"] - au["b_hand"])
    w = LogisticRegression(penalty="l1", C=0.5, solver="liblinear", class_weight="balanced").fit(Xa, yy).coef_[0]
    sig = [(NAMES["a_tone"][j], round(float(w[j]), 2)) for j in np.argsort(-np.abs(w)) if abs(w[j]) > 0.05][:8]
    prof = {f: round(float(np.mean([T[i][f] for i in mem])), 3) for f in TF}; base = {f: round(float(np.mean([T[i][f] for i in ids])), 3) for f in TF}
    out[name] = dict(n=int(yy.sum()), auc={k: round(roc_auc_score(yy, sc[k]), 3) for k in SETS},
                     ci={k: [round(float(x), 3) for x in np.percentile(v_, [2.5, 97.5])] for k, v_ in bt.items()},
                     tone_signature=sig, profile=prof, baseline=base)
    print(name, out[name]["auc"], out[name]["ci"]); print("   sig", sig)
json.dump(out, open("tone_eval.json", "w"), indent=1, ensure_ascii=False)
