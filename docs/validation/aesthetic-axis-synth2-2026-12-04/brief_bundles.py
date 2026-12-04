"""Apply brief-to-style rules (PR #47) to three example briefs and pick reference bundles per track (gyeol doc §15).
Pool: the 133 posters (no genre labels, so BS-3x falls back to the un-genred pool). Score = sum of weight x (rank-0.5)."""
import json, os
import numpy as np
from scipy.stats import rankdata
import eval2 as E
G = json.load(open("groups_results.json")); keys = G["keys"]
SRC = dict(M=json.load(open("groups_materials.json")), K=json.load(open("kobayashi.json")), T=json.load(open("text_materials.json")),
           Y=json.load(open("typeface.json")), GI=json.load(open("gridillu.json")))


def col(f):
    if f == "Om": v = G["composite"]["Om"]
    elif f.startswith("K_"): v = [SRC["K"][k][f] for k in keys]
    elif f.startswith("T_"): v = [SRC["T"][k][f] for k in keys]
    elif f in ("Y_lower", "Y_base"): v = [SRC["GI"][k][f] for k in keys]
    elif f.startswith("Y_"): v = [SRC["Y"][k][f] for k in keys]
    else: v = [SRC["M"][k][f] for k in keys]
    x = np.array([np.nan if a is None else a for a in v], float); x[np.isnan(x)] = np.nanmedian(x)
    return (rankdata(x) - 1) / (len(x) - 1)


BRIEFS = [
    dict(id="b1", title="동네 도서관 '어르신 스마트폰 교실' 안내 포스터",
         rows={"대상": "65세 이상 지역 주민", "환경": "도서관·복지관 게시판, 가까이서 잠깐", "판단기준": "믿을 수 있고 따뜻하게"},
         rules=["BS-11", "BS-12", "BS-21", "BS-22", "BS-24↑", "BS-33"],
         shared={"L_a": 1, "Y_contrast": -1, "Y_weight": 0.5, "U_a": -0.5, "D_b": -0.5},
         axis=("K_warm", "판단기준 안의 긴장: '믿을 수 있고'(BS-21·22, 질서·절제) ↔ '따뜻하게'(BS-24)"),
         A=dict(terms={"Om": 1.5}, read="'믿을 수 있고'를 앞세운다. 질서를 높이고 따뜻함은 색 한두 곳에만."),
         B=dict(terms={"K_warm": 1.5}, read="'따뜻하게'를 앞세운다. 따뜻한 색을 밀고 질서는 기본만.")),
    dict(id="b2", title="인디 음악 페스티벌 포스터",
         rows={"대상": "20–30대", "환경": "거리 벽·지하철, 지나가며 몇 초", "판단기준": "실험적이고 활기차게"},
         rules=["BS-02", "BS-25↑", "BS-26", "BS-31", "§2.4 뉴웨이브·사이키델릭"],
         shared={"T_scale": 1, "K_clear": 1, "S_a": -1},
         axis=("D_b", "CONFLICT: BS-02(지나가며 봄 → 경계 밀도 ↓) ↔ '활기차게'를 사이키델릭 쪽으로 읽으면 경계 밀도 ↑"),
         A=dict(terms={"D_b": -1, "K_soft": 1}, read="BS-02를 지킨다. 화면은 비우고 비대칭과 밝은 색으로 실험성을 낸다(뉴웨이브 손잡이)."),
         B=dict(terms={"D_b": 1, "Y_lower": -0.5}, read="'활기'를 밀어붙인다. 경계가 빽빽하고 채도가 높은 화면, 대문자 장식 글자(사이키델릭 손잡이).")),
    dict(id="b3", title="건축 강연 시리즈 포스터",
         rows={"대상": "건축·디자인 전공 학생", "환경": "학교 게시판·SNS", "판단기준": "정돈되고 차갑게"},
         rules=["BS-22", "BS-24↓", "BS-32"],
         shared={"Om": 1, "Y_contrast": -1, "K_warm": -1, "K_clear": -0.5},
         axis=("K_soft", "규칙 5.3: 말 안의 긴장과 CONFLICT가 없다. 공통 항 상위 12장 사이에서 가장 크게 갈리는 항(K_soft 0.92, U_a와 동률; L1 통과한 K_soft를 고름)"),
         A=dict(terms={"K_soft": -1.5}, read="'차갑게'를 어둡고 단단한 바탕으로 읽는다."),
         B=dict(terms={"K_soft": 1.5}, read="'차갑게'를 밝은 여백과 옅은 무채색으로 읽는다.")),
]


def pick(w, n=6):
    s = sum(c * (col(f) - 0.5) for f, c in w.items())
    o = np.argsort(-s); return [(keys[i], round(float(s[i]), 3)) for i in o[:n]]


if __name__ == "__main__":
    out = []
    for b in BRIEFS:
        # check step 5.3 for b3: spread of candidate soft terms among top-12 on shared terms
        top = [keys.index(k) for k, _ in pick(b["shared"], 12)]
        spread = {f: round(float(np.ptp(col(f)[top])), 2) for f in ["Y_lower", "K_soft", "C_e", "T_scale", "U_a", "L_a"]}
        rec = dict(id=b["id"], title=b["title"], rows=b["rows"], rules=b["rules"], axis=b["axis"], spread_top12=spread)
        for t in "AB":
            w = dict(b["shared"]); [w.__setitem__(f, w.get(f, 0) + c) for f, c in b[t]["terms"].items()]
            refs = pick(w)
            rec[t] = dict(read=b[t]["read"], weights=w, refs=[dict(key=k, score=s, axis_rank=round(float(col(b["axis"][0])[keys.index(k)]), 2)) for k, s in refs])
        out.append(rec)
    json.dump(out, open("brief_bundles.json", "w"), indent=1, ensure_ascii=False)
    for r in out:
        print(r["id"], r["spread_top12"])
        for t in "AB": print(" ", t, [(x["key"], x["axis_rank"]) for x in r[t]["refs"]])
