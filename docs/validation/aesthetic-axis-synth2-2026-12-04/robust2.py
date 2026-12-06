"""What do the new measures react to? (formulas doc §28.2) Perturb each poster, re-measure the added features, and
see how much values and 5-NN sets (base6 + added, same-designer excluded) move."""
import io, json, math, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image
from scipy.stats import spearmanr
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from groups_run import load
import lettering

PAPER = (236, 229, 212)


def perturb(im, kind):
    if kind == "margin":
        w, h = im.size; m = round(0.06 * max(w, h))
        c = Image.new("RGB", (w + 2 * m, h + 2 * m), PAPER); c.paste(im, (m, m)); return c
    if kind == "jpg60":
        b = io.BytesIO(); im.save(b, "JPEG", quality=60); b.seek(0); return Image.open(b).convert("RGB")
    if kind == "crop5":
        w, h = im.size; dx, dy = round(0.05 * w), round(0.05 * h); return im.crop((dx, dy, w - dx, h - dy))
    return im


ENG = None


def one(k):
    global ENG
    if ENG is None:
        from rapidocr_onnxruntime import RapidOCR
        ENG = RapidOCR()
    import text_run
    im0 = load(k).convert("RGB")
    out = {}
    for kind in ["orig", "margin", "jpg60", "crop5"]:
        im = perturb(im0, kind)
        rgb, lab = lettering._lab(im, lettering.N_T)
        v = dict(X_alpha=lettering.spectral_slope(lab[..., 0]), X_flat=lettering.flat_share(rgb))
        v.update(text_run.measure(ENG, im)[0])
        out[kind] = v
    return k, out


if __name__ == "__main__":
    G = json.load(open("groups_results.json")); keys = G["keys"]
    with Pool(2) as p:
        R = dict(p.map(one, keys, chunksize=4))
    json.dump(R, open("robust2_rows.json", "w"), indent=0)
    M = ["X_alpha", "X_flat", "T_n", "T_area", "T_lin", "T_flush", "T_scale", "T_busy"]
    res = {}
    for m in M:
        res[m] = {}
        for kind in ["margin", "jpg60", "crop5"]:
            pr = [(R[k]["orig"][m], R[k][kind][m]) for k in keys if R[k]["orig"][m] is not None and R[k][kind][m] is not None]
            a, b = np.array(pr, float).T
            res[m][kind] = round(float(spearmanr(a, b).statistic), 3)
        print(f"{m:8s}", res[m])
    json.dump(res, open("robust2_results.json", "w"), indent=1)
