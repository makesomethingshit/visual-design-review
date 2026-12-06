"""Can each style be written as a formula over interpretable measures? (gyeol doc §6)
One-vs-rest L1 logistic formulas per style, evaluated leave-one-designer-out so a designer's own works never train
the formula that scores them."""
import json, math, warnings
warnings.filterwarnings("ignore")
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
import eval2 as E

keys = E.keys; idx = E.idx
K = json.load(open("kobayashi.json")); Z = json.load(open("deep_Z.json")); Rr = json.load(open("relation_real.json"))
T = json.load(open("text_materials.json")); M = json.load(open("groups_materials.json"))
import sys
Y = json.load(open("typeface.json")); WITH_Y = "--typeface" in sys.argv
def put(name, vals): E.F[name] = E.rk(vals)[idx]
for m in ["K_warm", "K_soft", "K_clear"]: put(m, [K[k][m] for k in keys])
for m in ["Z_person", "Z_photo"]: put(m, [Z[k][m] for k in keys])
for m in ["R_over", "R_split", "R_edge"]: put(m, [np.nan if Rr[k][m] is None else Rr[k][m] for k in keys])
for m in ["T_lin", "T_flush", "T_scale", "T_area"]: put(m, [np.nan if T[k][m] is None else T[k][m] for k in keys])
for m in ["S_a", "B_a", "O_a", "D_a", "D_b", "U_a", "F_b", "C_e", "P_a", "L_a", "bleed"]: put(m, [M[k][m] if M[k][m] is not None else np.nan for k in keys])
for m in ["Y_contrast", "Y_weight", "Y_irreg", "Y_terminal", "Y_cond"]: put(m, [np.nan if Y[k][m] is None else Y[k][m] for k in keys])
FEAT = ["K_warm", "K_soft", "K_clear", "U_a", "X_flat", "X_alpha", "P_a", "Z_photo", "Z_person", "S_a", "B_a", "O_a", "C_e", "D_a", "D_b", "F_b", "L_a", "bleed",
        "T_area", "T_lin", "T_flush", "T_scale", "R_over", "R_split", "R_edge"]
if WITH_Y: FEAT += ["Y_contrast", "Y_weight", "Y_irreg", "Y_terminal", "Y_cond"]
WITH_G = "--gridillu" in sys.argv
GI_FEAT = ["G_align", "G_period", "G_rect", "I_rough", "I_stroke", "Y_lower", "Y_base"]
if WITH_G:
    GI = json.load(open("gridillu.json"))
    for m in GI_FEAT: put(m, [np.nan if GI[k][m] is None else GI[k][m] for k in keys])
    FEAT += GI_FEAT
NAMES = {"K_warm": "따뜻함", "K_soft": "부드러움(밝음)", "K_clear": "맑음(채도)", "U_a": "색 가짓수", "X_flat": "평면 색", "X_alpha": "평면성(스펙트럼)",
         "P_a": "연속 톤", "Z_photo": "사진", "Z_person": "사람", "S_a": "대칭", "B_a": "쏠림", "O_a": "수평·수직", "C_e": "곡선", "D_a": "잉크 면적",
         "D_b": "경계 밀도", "F_b": "색면", "L_a": "명도 대비", "bleed": "가장자리 잘림", "T_area": "글자 면적", "T_lin": "글줄 수평", "T_flush": "왼끝 맞춤",
         "T_scale": "글자 크기 대비", "R_over": "그림 위 글자", "R_split": "글자·그림 분리", "R_edge": "글자 가장자리 아님", "Y_contrast": "획 굵기 변화", "Y_weight": "글자 굵기", "Y_irreg": "손글씨성", "Y_terminal": "가로 끝획(세리프)", "Y_cond": "글자 폭",
         "G_align": "정렬 절약", "G_period": "단 주기", "G_rect": "사각 그림", "I_rough": "윤곽 거칠기", "I_stroke": "비글자 획 변화", "Y_lower": "소문자 비율", "Y_base": "밑선 흔들림"}
X = np.column_stack([E.F[f] for f in FEAT]); X = (X - X.mean(0)) / X.std(0)
y = E.y; groups = sorted(set(y))
designer = [min(E.arts[i]) for i in range(E.n)]
out = {"features": FEAT}
pred = np.zeros((E.n, len(groups)))
for gi, g in enumerate(groups):
    yy = (y == g).astype(int)
    for d in sorted(set(designer)):
        te = np.array([designer[i] == d or bool(E.arts[i] & E.arts[[designer.index(d)][0]]) for i in range(E.n)])
        clf = LogisticRegression(penalty="l1", C=0.5, solver="liblinear", class_weight="balanced").fit(X[~te], yy[~te])
        pred[te, gi] = clf.decision_function(X[te])
    auc = roc_auc_score(yy, pred[:, gi])
    full = LogisticRegression(penalty="l1", C=0.5, solver="liblinear", class_weight="balanced").fit(X, yy)
    w = full.coef_[0]
    top = [(NAMES[FEAT[j]], round(float(w[j]), 2)) for j in np.argsort(-np.abs(w)) if abs(w[j]) > 0.05][:6]
    out[g] = dict(auc_lodo=round(float(auc), 3), formula=top)
    print(f"{g:15s} AUC(leave-designer-out)={auc:.3f}  formula: " + ", ".join(f"{'+' if v > 0 else '−'}{abs(v)} {n}" for n, v in top))
acc = float((np.array(groups)[pred.argmax(1)] == y).mean())
out["top1_accuracy_lodo"] = round(acc, 3); out["chance"] = round(1 / len(groups), 3)
print("top-1 style from formulas (leave-designer-out):", round(acc, 3), "chance", round(1 / len(groups), 3))
json.dump(out, open("style_formula_gridillu.json" if WITH_G else ("style_formula_typeface.json" if WITH_Y else "style_formula.json"), "w"), indent=1, ensure_ascii=False)
