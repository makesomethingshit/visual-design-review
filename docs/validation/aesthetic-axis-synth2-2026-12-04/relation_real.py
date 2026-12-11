"""R_over, R_split, R_edge on all 133 real posters, then the corrected evaluation (+R3)."""
import json, os, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from groups_run import load
import relation

ENG = None


def one(k):
    global ENG
    if ENG is None:
        from rapidocr_onnxruntime import RapidOCR
        ENG = RapidOCR()
    import text_run
    return k, relation.measure(ENG, load(k), text_run.measure)


if __name__ == "__main__":
    keys = json.load(open("groups_results.json"))["keys"]
    with Pool(2) as p:
        R = dict(p.map(one, keys, chunksize=4))
    json.dump(R, open("relation_real.json", "w"), indent=0)
    import numpy as np
    from scipy.stats import rankdata, kruskal
    import eval2 as E
    for m in ["R_over", "R_split", "R_edge"]:
        E.F[m] = E.rk([np.nan if R[k][m] is None else R[k][m] for k in keys])[E.idx]
        y = E.y; g = sorted(set(y)); h = kruskal(*[E.F[m][y == q] for q in g])
        print(m, "null", sum(R[k][m] is None for k in keys), "H", round(float(h.statistic), 1), "p", f"{h.pvalue:.1e}",
              {q: round(float(E.F[m][y == q].mean()), 2) for q in g})
    res = E.compare(["R_over", "R_split", "R_edge"]); print("+R3", res)
    json.dump(res, open("relation_real_eval.json", "w"), indent=1)
