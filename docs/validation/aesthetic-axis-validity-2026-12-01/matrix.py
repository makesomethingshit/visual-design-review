"""Specificity matrix: mean within-poster Spearman rho of each coordinate with
the intervention level. Target cells should be near +-1, others near 0."""
import json, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import synth as s
from run import spearman, COORDS
rows = json.load(open(Path(__file__).parent / "results.json"))
SHORT = {c: c.split("_")[0] for c in COORDS}
out = ["| 개입 (목표, 기대 방향) | " + " | ".join(SHORT[c] for c in COORDS) + " |", "| --- |" + " --- |" * len(COORDS)]
summary = []
for name, (target, sign, _) in s.IV.items():
    cells = []
    for c in COORDS:
        rs = [spearman(list(range(5)), [u[c] if u[c] is not None else float("nan") for u in r["u"]])
              for r in rows if r["iv"] == name]
        rs = [x for x in rs if x is not None and x == x]
        v = st.mean(rs) if rs else None
        txt = "—" if v is None else ("%.2f" % v).replace("-", "−")
        if c == target: txt = f"**{txt}**"
        cells.append(txt)
        if c == target: tv = v
    leaks = []
    for c, txt in zip(COORDS, cells):
        if c != target and txt != "—":
            v = float(txt.replace("−", "-"))
            if abs(v) >= 0.5: leaks.append(f"{SHORT[c]} {v:+.2f}")
    out.append(f"| {name} ({SHORT[target]}, {'+' if sign > 0 else '−'}) | " + " | ".join(cells) + " |")
    summary.append((name, SHORT[target], sign, tv, leaks))
print("\n".join(out)); print()
for name, t, sign, v, leaks in summary:
    ok = v is not None and v * sign >= 0.8
    print(f"{name:10s} 목표 {t} ρ={v:+.2f} {'통과' if ok else '실패'}  누수(|ρ|≥0.5): {', '.join(leaks) or '없음'}")

# effect size: mean change level 0 -> 4, in units of the coordinate's spread across base posters
base_sd = {}
for c in COORDS:
    # The margin intervention's level zero is the unmodified poster. Use one
    # measurement per seed so intervention copies do not enter the denominator
    # as if they were independent posters.
    by_seed = {}
    for r in rows:
        if r["iv"] != "margin":
            continue
        value = r["u"][0][c]
        if value is not None:
            by_seed.setdefault(r["seed"], value)
    v = list(by_seed.values())
    base_sd[c] = st.pstdev(v) or None
print("\n효과 크기 (단계 0→4 변화 / 바탕 포스터 간 표준편차)")
out = ["| 개입 | " + " | ".join(SHORT[c] for c in COORDS) + " |", "| --- |" + " --- |" * len(COORDS)]
for name, (target, sign, _) in s.IV.items():
    cells = []
    for c in COORDS:
        d = [r["u"][4][c] - r["u"][0][c] for r in rows if r["iv"] == name and r["u"][4][c] is not None and r["u"][0][c] is not None]
        if not d or not base_sd[c]: cells.append("—"); continue
        e = st.mean(d) / base_sd[c]
        t = ("%.1f" % e).replace("-", "−")
        cells.append(f"**{t}**" if c == target else t)
    out.append(f"| {name} | " + " | ".join(cells) + " |")
print("\n".join(out))
