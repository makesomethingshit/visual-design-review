"""Compare the line-count u4 with a graded alternative on the alignment and
module interventions (layouts only; no pixels needed).

graded u4 = 1 - mean_i min(1, d_i / (S * W)), d_i = distance from element i's
left, centre or right edge to the nearest same-kind edge of another element,
S = 0.05 (Schoelgens et al. use 5% for alignment)."""
import statistics as st, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import synth as s
from run import spearman
mr = s.mr
S = 0.05

def graded(layout):
    els = layout["elements"]; W = layout["canvas"]["width"]
    if len(els) < 2: return None
    anchors = [(e["x"], e["x"] + e["w"] / 2, e["x"] + e["w"]) for e in els]
    ds = []
    for i, a in enumerate(anchors):
        d = min(abs(a[k] - b[k]) for j, b in enumerate(anchors) if j != i for k in range(3))
        ds.append(min(1.0, d / (S * W)))
    return 1 - st.mean(ds)

tmp = Path(tempfile.mkdtemp())
for iv in ("alignment", "module", "margin", "weight", "symmetry"):
    fn = s.IV[iv][2]; lines, grads, rl, rg = [], [], [], []
    for seed in range(1, 11):
        a, b = [], []
        for t in range(5):
            p = s.base(seed); fn(p, t); lay = s.render(p, tmp / "x.png")
            L = mr.load_layout(lay)
            a.append(mr.measure(L)["coordinate_detail"]["alignment_line_score"]); b.append(graded(lay))
        lines.append(a); grads.append(b)
        rl.append(spearman(list(range(5)), a)); rg.append(spearman(list(range(5)), b))
    m = lambda X: [round(st.mean(x[t] for x in X), 3) for t in range(5)]
    f = lambda R: round(st.mean([r for r in R if r is not None]), 2) if any(r is not None for r in R) else None
    print(f"{iv:10s} 선 개수 u4 {m(lines)} ρ={f(rl)} | 연속 u4 {m(grads)} ρ={f(rg)}")
