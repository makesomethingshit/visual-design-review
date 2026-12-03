"""Run the three synthetic experiments (formulas doc §21.4) and score every hypothesis against the pass rule."""
import json, sys, os
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import synth, hyp

N = 400
EXP = {
    "curve": ([0, .25, .5, .75, 1], ["rot", "photo", "sat", "text"], ["C_e", "C_e0", "C_f", "C_g", "C_b", "O_a", "P_a"]),
    "module": ([1, 2, 3, 5, 8], ["sizevar", "text", "sat"], ["M_d", "M_e", "M_f", "M_g", "u5_box"]),
    "fill": ([0, .25, .5, .75, 1], ["sat", "many"], ["F_b", "F_c", "D_a"]),
}
EXP2 = {
    "curve": ([0, .25, .5, .75, 1], ["rot", "tone", "sat", "text"], ["C_e", "C_e0", "C_f", "C_g", "C_b", "P_a"]),
    "module": ([1, 2, 3, 5, 8], ["sizevar", "text", "sat"], ["M_e", "M_g", "M_h", "M_i", "u5_box"]),
}
SEED0, OUT = 0, ""
EXP3 = {"module": ([1, 2, 3, 5, 8], ["sizevar", "text", "sat"], ["M_e", "M_i", "M_j", "u5_box"])}
if "--round3" in sys.argv:
    EXP, SEED0, OUT = EXP3, 90000, "3"
    synth.STRICT = True
if "--round2" in sys.argv:
    EXP, SEED0, OUT = EXP2, 50000, "2"


def one(args):
    kind, i = args
    rng = np.random.default_rng(SEED0 + 1000 * list(EXP).index(kind) + i)
    levels, confs, names = EXP[kind]
    tgt = levels[i % len(levels)]
    conf = {c: int(rng.random() < 0.5) for c in confs}
    im, boxes = synth.poster(kind, rng, tgt, conf)
    if synth.STRICT and kind == "module":  # §23: the target is the number of types actually drawn
        tgt = len({b["type"] for b in boxes if b.get("type")})
    v = hyp.measure(im, [n for n in names if n != "u5_box"])
    if "u5_box" in names:
        v["u5_box"] = synth.u5_boxes(boxes)
    if i < 6:
        im.resize((200, 283)).save(f"samples/{kind}{OUT}_{i}.png")
    return dict(kind=kind, i=i, target=tgt, **conf, **v)


def spearman(x, y):
    from scipy.stats import spearmanr
    return float(spearmanr(x, y).statistic)


def score(rows, kind):
    levels, confs, names = EXP[kind]
    out = {}
    for h in names:
        r = [x for x in rows if x.get(h) is not None]
        y = np.array([x[h] for x in r], float)
        if len(r) < 30 or y.std() == 0:
            out[h] = dict(n=len(r), rho=None, beta={}, passed=False, note="degenerate")
            continue
        z = (y - y.mean()) / y.std()
        t = np.array([x["target"] for x in r], float)
        ts = (t - t.mean()) / t.std()
        X = np.column_stack([np.ones(len(r)), ts] + [np.array([x[c] for x in r], float) for c in confs])
        b = np.linalg.lstsq(X, z, rcond=None)[0]
        rho = spearman(y, t)
        beta = {c: round(float(b[2 + j]), 3) for j, c in enumerate(confs)}
        out[h] = dict(n=len(r), rho=round(rho, 3), beta_target=round(float(b[1]), 3), beta=beta,
                      passed=bool(abs(rho) >= 0.7 and all(abs(v) <= 0.3 for v in beta.values())))
    return out


if __name__ == "__main__":
    os.makedirs("samples", exist_ok=True)
    jobs = [(k, i) for k in EXP for i in range(N)]
    with Pool(max(1, os.cpu_count())) as p:
        rows = p.map(one, jobs, chunksize=8)
    json.dump(rows, open(f"rows{OUT}.json", "w"))
    res = {k: score([r for r in rows if r["kind"] == k], k) for k in EXP}
    json.dump(res, open(f"results{OUT}.json", "w"), indent=1)
    for k, v in res.items():
        print("==", k)
        for h, s in v.items():
            print(f"  {h:7s} n={s['n']:3d} rho={s['rho']} target_beta={s.get('beta_target')} conf={s['beta']} {'PASS' if s['passed'] else 'fail'}")
