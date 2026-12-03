import json, math, os, statistics as st, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3] / "visual-design-drafting/scripts"))
import measure_render as mr
from pathlib import Path
rows = json.load(open("results.json"))
C = ["u1_density","u2_asymmetry","u2b_offset","u3_hierarchy","u4_alignment","u5_module","u6_curvature","u8_fill"]
print("| 포스터 | 분류 | " + " | ".join(c.split("_")[0] for c in C) + " | 색 수 |")
print("|" + " --- |" * (len(C) + 3))
for r in rows:
    print(f"| {r['id']} | {r['label']} | " + " | ".join(f"{r['u'][c]:.2f}" if r['u'][c] is not None else "—" for c in C) + f" | {r['colours']} |")
# spread per coordinate
print("\n범위·표준편차")
for c in C:
    v = [r['u'][c] for r in rows if r['u'][c] is not None]
    print(c, "min %.2f max %.2f sd %.2f distinct %d" % (min(v), max(v), st.pstdev(v), len(set(round(x,2) for x in v))))
# correlations
def corr(a, b):
    ma, mb = st.mean(a), st.mean(b); sa = math.sqrt(sum((x-ma)**2 for x in a)); sb = math.sqrt(sum((y-mb)**2 for y in b))
    return sum((x-ma)*(y-mb) for x, y in zip(a, b)) / (sa*sb) if sa and sb else float('nan')
print("\n|r| ≥ 0.6 인 쌍")
for i, a in enumerate(C):
    for b in C[i+1:]:
        pairs = [(r['u'][a], r['u'][b]) for r in rows if r['u'][a] is not None and r['u'][b] is not None]
        rr = corr([x for x, _ in pairs], [y for _, y in pairs])
        if abs(rr) >= 0.6: print(f"{a} ~ {b}: r = {rr:.2f} (n={len(pairs)})")
u18 = [(r['u']['u1_density'], r['u']['u8_fill']) for r in rows]
print("u1_density ~ u8_fill: r = %.2f (픽셀 밀도는 바탕 기준, u8은 종이 기준)" % corr([x for x, _ in u18], [y for _, y in u18]))
# box form vs pixel form
print("\n상자 형식 → 픽셀 형식 (u1, u2, u2b)")
for c in ("u1_density", "u2_asymmetry", "u2b_offset"):
    bx = [r['box_form'][c] for r in rows]; px = [r['u'][c] for r in rows]
    ok = [(x, y) for x, y in zip(bx, px) if x is not None and y is not None]
    print("  %-13s 상자 sd %.2f → 픽셀 sd %.2f, 두 정의 사이 r = %.2f" % (
        c, st.pstdev([x for x, _ in ok]), st.pstdev([y for _, y in ok]),
        corr([x for x, _ in ok], [y for _, y in ok])))
# label separation: standardized distance within vs between labels (group Swiss incl. Crouwel)
for r in rows:
    r['g'] = ("스위스" if "스위스" in r['label'] else "일본" if "일본" in r['label']
              else "한국" if "한국" in r['label'] else "기타")
z = {}
for c in C:
    # null (u5 with fewer than three items) counts as the corpus mean: z = 0
    v = [r['u'][c] for r in rows if r['u'][c] is not None]; m, s = st.mean(v), st.pstdev(v) or 1
    for r in rows: z.setdefault(r['id'], []).append(0.0 if r['u'][c] is None else (r['u'][c]-m)/s)
def dist(a, b): return math.sqrt(sum((x-y)**2 for x, y in zip(z[a], z[b])))
within, between = [], []
for i, a in enumerate(rows):
    for b in rows[i+1:]:
        (within if a['g'] == b['g'] else between).append(dist(a['id'], b['id']))
print("\n표준화 거리: 같은 분류 평균 %.2f (n=%d), 다른 분류 평균 %.2f (n=%d)" % (st.mean(within), len(within), st.mean(between), len(between)))
# nearest neighbour label agreement
hit = 0
for a in rows:
    nb = min((b for b in rows if b is not a), key=lambda b: dist(a['id'], b['id']))
    hit += nb['g'] == a['g']
    print(f"  {a['id']} → 최근접 {nb['id']}")
print("최근접 이웃이 같은 분류인 비율 %d/%d" % (hit, len(rows)))
sizes = {}
for r in rows: sizes[r['g']] = sizes.get(r['g'], 0) + 1
expect = sum(k * (k - 1) for k in sizes.values()) / (len(rows) - 1)
print("계열 크기", sizes, "무작위 기대값 약 %.1f/%d" % (expect, len(rows)))
# Korean studios: Sulki & Min vs Everyday Practice
sm = [r for r in rows if r['id'].split('-')[1] == 'sm']; ep = [r for r in rows if r['id'].split('-')[1] == 'ep']
if sm and ep:
    w_sm = [dist(a['id'], b['id']) for i, a in enumerate(sm) for b in sm[i+1:]]
    w_ep = [dist(a['id'], b['id']) for i, a in enumerate(ep) for b in ep[i+1:]]
    btw = [dist(a['id'], b['id']) for a in sm for b in ep]
    print("슬기와 민 내부 %.2f, 일상의실천 내부 %.2f, 두 스튜디오 사이 %.2f" % (st.mean(w_sm), st.mean(w_ep), st.mean(btw)))
    for c in C:
        print("  %-14s 슬기와 민 %s | 일상의실천 %s" % (c, [r['u'][c] for r in sm], [r['u'][c] for r in ep]))
# tolerance sensitivity for u4
print("\nu4 허용 오차 민감도 (0.5% / 1% / 2%)")
for p in sorted(Path("layouts").glob("*.json")):
    lay = mr.load_layout(json.load(open(p)))
    vals = [mr.measure(lay, align_tol=t)["u"]["u4_alignment"] for t in (0.005, 0.01, 0.02)]
    print(p.stem, vals)
