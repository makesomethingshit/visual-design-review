"""Compute gyeol §9 measures on the 133 posters (text boxes from text_boxes.json, 1400px)."""
import json, sys, warnings
from multiprocessing import Pool
warnings.filterwarnings("ignore")
import groups_run, gridillu
TB = json.load(open("text_boxes.json"))


def one(k):
    im = groups_run.load(k); bx = [b for b in TB[k]]
    ps = [b["p"] for b in bx]
    v, tb = gridillu.grid_measures(im, ps)
    v.update(gridillu.illu_measures(im, tb)); v.update(gridillu.text_case(bx)); v.update(gridillu.baseline_wobble(im, ps))
    return k, v


if __name__ == "__main__":
    out = dict(Pool(4).map(one, list(TB), chunksize=4))
    json.dump(out, open("gridillu.json", "w"), indent=0)
    import numpy as np
    for m in ["G_align", "G_period", "G_rect", "I_rough", "I_stroke", "Y_lower", "Y_base"]:
        x = [v[m] for v in out.values() if v[m] is not None]
        print(m, len(x), np.round(np.percentile(x, [5, 50, 95]), 3))
