"""L1 reliability for the measures that carry the style formulas (gyeol doc §12).
Perturbations: r800 (long side 800; OCR measures need text resolution, so 800 replaces the earlier 512), jpg60, crop1.
Pass: Spearman rho >= 0.9 against the original on all three."""
import io, json, sys, warnings
from multiprocessing import Pool
import numpy as np
from PIL import Image
from scipy.stats import spearmanr
warnings.filterwarnings("ignore")
import l1
NAMES = ["K_warm", "K_soft", "K_clear", "T_lin", "D_b", "Y_contrast", "Y_weight", "Y_terminal", "Y_cond", "Y_lower", "Y_base", "G_period", "G_align"]
KINDS = ["r800", "jpg60", "crop1"]; ENG = None


def perturb(im, k):
    if k == "r800":
        s = 800 / max(im.size); return im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    return l1.perturb(im, k)


def meas(im):
    import text_run, gyeol_run, typeface, gridillu, hyp
    from skimage.color import rgb2lab
    t, boxes = text_run.measure(ENG, im)
    v = {"T_lin": t.get("T_lin")}
    v.update(gyeol_run.feats(im)[2]); import materials; v["D_b"] = materials.measure(im).get("D_b")
    s = 1400 / max(im.size); r = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    L = rgb2lab(np.asarray(r, float) / 255)[..., 0]; acc = {}
    for b in boxes:
        m = typeface.box_mask(L, b["p"])
        if m is None: continue
        y = typeface.measure_box(m)
        if y is None: continue
        for k, x in y.items():
            if x is None: continue
            acc.setdefault(k, [0, 0]); acc[k][0] += m.size * x; acc[k][1] += m.size
    for k in ["Y_contrast", "Y_weight", "Y_terminal", "Y_cond"]: v[k] = acc[k][0] / acc[k][1] if k in acc else None
    ps = [b["p"] for b in boxes]
    g, _ = gridillu.grid_measures(im, ps); v.update(G_period=g["G_period"], G_align=g["G_align"])
    v.update(gridillu.text_case(boxes)); v.update(gridillu.baseline_wobble(im, ps))
    return v


def one(key):
    global ENG
    if ENG is None:
        from rapidocr_onnxruntime import RapidOCR
        ENG = RapidOCR()
    import groups_run
    im = groups_run.load(key).convert("RGB")
    return key, {k: meas(im if k == "orig" else perturb(im, k)) for k in ["orig"] + KINDS}


if __name__ == "__main__":
    keys = list(json.load(open("text_boxes.json")))
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as p:
        R = dict(p.map(one, keys, chunksize=2))
    json.dump(R, open("l1_gyeol_rows.json", "w"), indent=0)
    out = {}
    for h in NAMES:
        out[h] = {}
        for k in KINDS:
            pr = [(R[i]["orig"][h], R[i][k][h]) for i in R if R[i]["orig"][h] is not None and R[i][k][h] is not None]
            a, b = np.array(pr, float).T
            out[h][k] = dict(n=len(pr), rho=round(float(spearmanr(a, b).statistic), 3))
        out[h]["passed"] = all(out[h][k]["rho"] >= 0.9 for k in KINDS)
    json.dump(out, open("l1_gyeol_results.json", "w"), indent=1)
    for h, v in out.items(): print(h, "PASS" if v["passed"] else "fail", {k: (x["rho"], x["n"]) for k, x in v.items() if k != "passed"})
