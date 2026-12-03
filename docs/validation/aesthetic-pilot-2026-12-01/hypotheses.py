"""Compute every hypothesis of aesthetic-axis-formulas-2026-12-01.md that can be
computed here, and compare competing hypotheses within each axis.

Inputs: formula_pixels.json (browser probe output, ids 'P:<pilot id>' with
layouts and 'M:<MoMA id>' without), specs/*.json and layouts/*.json for the
annotation hypotheses. Output: hypotheses.json and hypotheses_report.txt."""
import json, math, statistics as st, sys
from pathlib import Path

H = Path(__file__).parent
PIX = json.loads((H / "formula_pixels.json").read_text())
ALIGN_TOL_HAND = 0.01


def spearman(x, y):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]: j += 1
            for t in range(i, j + 1): r[o[t]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = rank(x), rank(y); mx, my = st.mean(rx), st.mean(ry)
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return sum((a - mx) * (b - my) for a, b in zip(rx, ry)) / den if den else float("nan")


def groups(values, tol=0.05):
    """Greedy grouping of positive values within a relative tolerance; returns group sizes."""
    out = []
    for v in sorted(values):
        if out and abs(v - out[-1][0]) <= tol * max(v, out[-1][0]):
            out[-1][1] += 1
        else:
            out.append([v, 1])
    return [n for _, n in out]


def union_area(boxes, W, H_):
    xs = sorted({0, W, *[max(0, min(W, b[0])) for b in boxes], *[max(0, min(W, b[0] + b[2])) for b in boxes]})
    area = 0.0
    for a, b in zip(xs, xs[1:]):
        if b <= a: continue
        ivs = sorted((max(0, bb[1]), min(H_, bb[1] + bb[3])) for bb in boxes if bb[0] < b and bb[0] + bb[2] > a)
        cov, end = 0.0, -1e9
        for s, e in ivs:
            if e <= end: continue
            cov += e - max(s, end); end = e
        area += (b - a) * cov
    return area / (W * H_)


def annotation_hypotheses(spec, layout, pix):
    W, Hh = layout["canvas"]["width"], layout["canvas"]["height"]
    els = layout["elements"]; texts = [e for e in els if e["kind"] == "text"]
    out = {}
    # 1 D-c
    out["D_c"] = union_area([(e["x"], e["y"], e["w"], e["h"]) for e in els], W, Hh)
    # 4 hierarchy
    boxes = pix.get("boxes") or []
    fp = [b[0] if b else 0 for b in boxes]
    def hier(sizes):
        pairs = [(s, e.get("chars", 1) or 1) for s, e in zip(sizes, texts) if s > 0]
        if len(pairs) < 2: return None
        head = max(s for s, _ in pairs)
        grp = {}
        for s, n in pairs:
            k = next((g for g in grp if abs(g - s) <= 0.05 * max(g, s)), s); grp[k] = grp.get(k, 0) + n
        body = max(grp, key=grp.get)
        return 1 - body / head
    out["H_a"] = hier([e["font_size"] for e in texts])
    out["H_a2"] = hier(fp)
    if len(texts) >= 2 and boxes:
        g = sorted(((b[0] * (1 + 2 * b[1]) * b[2]) if b else 0 for b in boxes), reverse=True)
        out["H_c"] = 1 - g[1] / g[0] if g[0] > 0 else None
    else:
        out["H_c"] = None
    # 5 alignment
    tau = ALIGN_TOL_HAND * W
    if len(els) >= 2:
        anc = [(e["x"], e["x"] + e["w"] / 2, e["x"] + e["w"]) for e in els]
        dmin = [min(abs(a[t] - b[t]) for j, b in enumerate(anc) if j != i for t in range(3)) for i, a in enumerate(anc)]
        out["A_a"] = 1 - st.mean(min(1, max(0, d - tau) / (0.05 * W)) for d in dmin)
        n = len(els)
        R = sum(1 for i in range(n) for j in range(n) if i != j and min(abs(anc[i][t] - anc[j][t]) for t in range(3)) <= tau) / (n * (n - 1))
        Q = st.mean((2 / math.pi) * math.atan(max(0, d - tau) / tau) if d <= 0.05 * W else 0.0 for d in dmin)
        out["A_b"] = R * (1 - Q)
        # greedy line cover
        uncovered = set(range(n)); K = 0
        cand = sorted({v for a in anc for v in a})
        while uncovered:
            bestv = max(cand, key=lambda v: sum(1 for i in uncovered if min(abs(a - v) for a in anc[i]) <= tau))
            hit = {i for i in uncovered if min(abs(a - bestv) for a in anc[i]) <= tau}
            if not hit: K += len(uncovered); break
            uncovered -= hit; K += 1
        out["A_c"] = 1 - (K - 1) / (n - 1)
    # 6 module
    parts_a, parts_c = [], []
    sizes = [b[0] for b in boxes if b and b[0] > 0] + [e["h"] for e in els if e["kind"] != "text"]
    widths = [e["w"] for e in els]
    order = sorted(els, key=lambda e: e["y"]); gaps = []
    for a, b in zip(order, order[1:]):
        g = b["y"] - (a["y"] + a["h"])
        if g > 0: gaps.append(g)
    for vals in (sizes, widths, gaps):
        if len(vals) < 3: continue
        gs = groups(vals); m = len(vals)
        parts_a.append(1 - (len(gs) - 1) / (m - 1))
        p = [c / m for c in gs]; Hs = -sum(q * math.log(q) for q in p)
        parts_c.append(1 - Hs / math.log(m))
    out["M_a"] = st.mean(parts_a) if parts_a else None
    out["M_c"] = st.mean(parts_c) if parts_c else None
    rects = [(e["w"], e["h"]) for e in els]
    if len(rects) >= 3:
        best = 0
        for w0, h0 in rects:
            s = sum(w * h for w, h in rects if abs(w - w0) <= 0.05 * max(w, w0) and abs(h - h0) <= 0.05 * max(h, h0))
            best = max(best, s)
        out["M_b"] = best / sum(w * h for w, h in rects)
    else:
        out["M_b"] = None
    # 7 C-a, 9 F-a: the existing coordinates
    res = {r["id"]: r for r in json.loads((H / "results.json").read_text())}[spec["id"]]
    out["C_a"] = res["u"]["u6_curvature"]
    out["F_a"] = res["u"]["u8_fill"]
    # 8 T-b, T-c
    if boxes and any(boxes):
        areas = [e["w"] * e["h"] for e in texts]
        ok = [(b, a) for b, a in zip(boxes, areas) if b]
        out["T_b"] = sum(b[3] * a for b, a in ok) / sum(a for _, a in ok)
        out["T_c"] = sum(b[1] * a for b, a in ok) / sum(a for _, a in ok)
    return out


AXES = [
    ("1 여백↔밀도", ["D_a", "D_b", "D_c"]),
    ("2 대칭↔비대칭", ["S_a", "S_b"]),
    ("3 중심↔쏠림·균형", ["B_a", "B_b", "B_c", "B_d"]),
    ("4 위계", ["H_a", "H_a2", "H_c"]),
    ("5 정렬", ["A_a", "A_b", "A_c"]),
    ("6 모듈", ["M_a", "M_b", "M_c"]),
    ("7 직각↔곡선", ["C_a", "C_b", "C_c"]),
    ("8 획 굵기(픽셀)", ["T_b", "T_c"]),
    ("9 선·글자↔색면", ["F_a", "F_b", "F_c"]),
    ("10 선명함", ["K_a", "K_b", "K_c"]),
    ("11 명도 대비", ["L_a", "L_b", "L_c"]),
    ("12 색상 다양성", ["U_a", "U_b", "U_c"]),
    ("13 연속 톤", ["P_a", "P_b", "P_c"]),
    ("14 경계 방향", ["O_a", "O_c"]),
    ("15 바탕 명도", ["G_a", "G_b"]),
]

if __name__ == "__main__":
    rows = {}
    for key, r in PIX.items():
        v = dict(r["v"])
        if key.startswith("P:"):
            pid = key[2:]
            sp = next(p for p in (H / "specs").glob("*.json") if json.loads(p.read_text())["id"] == pid)
            spec, layout = json.loads(sp.read_text()), json.loads((H / "layouts" / sp.name).read_text())
            v.update(annotation_hypotheses(spec, layout, r))
        rows[key] = v
    (H / "hypotheses.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    lines = []
    for sample, pre in (("파일럿 18장 (주석 있음)", "P:"), ("MoMA 39장 (주석 없음)", "M:")):
        ids = [k for k in rows if k.startswith(pre)]
        lines.append(f"\n## {sample}, n={len(ids)}")
        for name, hs in AXES:
            have = [h for h in hs if sum(rows[i].get(h) is not None for i in ids) >= 8]
            if len(have) < 2:
                if have: lines.append(f"{name}: {have[0]}만 계산됨")
                continue
            cells = []
            for i, a in enumerate(have):
                for b in have[i + 1:]:
                    both = [k for k in ids if rows[k].get(a) is not None and rows[k].get(b) is not None]
                    rho = spearman([rows[k][a] for k in both], [rows[k][b] for k in both])
                    cells.append(f"{a}~{b} ρ={rho:+.2f} (n={len(both)})")
            lines.append(f"{name}: " + "; ".join(cells))
    # retest: 12 MoMA posters measured twice (pilot 2000px image vs 1024px image)
    pair = {"01-tanaka": "7848", "02-yokoo": "7862", "03-mb-musica-viva": "7233", "04-mb-tonhalle": "6257", "05-hofmann-giselle": "6775",
            "06-hofmann-plakate": "7767", "07-crouwel-vormgevers": "8735", "08-weingart-kunstkredit": "101455", "09-scher-noise": "8838",
            "10-scher-diva": "8837", "11-kamekura-tokyo": "8780", "12-glaser-dylan": "8108"}
    keys = [(f"P:{a}", f"M:{b}") for a, b in pair.items() if f"P:{a}" in rows and f"M:{b}" in rows]
    lines.append(f"\n## 재측정 (같은 포스터, 2000px 이미지 vs 1024px 이미지), n={len(keys)}")
    pixel_h = [h for _, hs in AXES for h in hs if keys and rows[keys[0][1]].get(h) is not None]
    lines.append("; ".join(f"{h} ρ={spearman([rows[a][h] for a, _ in keys], [rows[b][h] for _, b in keys]):+.2f}" for h in pixel_h))
    (H / "hypotheses_report.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
