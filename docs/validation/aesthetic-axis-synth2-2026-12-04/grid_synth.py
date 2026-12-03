"""Synthetic check for G-align / G-period (gyeol doc §9): same elements on a 4-column grid vs random x."""
import json, os, sys, warnings
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from sklearn.metrics import roc_auc_score
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import synth
W, H = 1000, 1414
WORDS = "MODERN ART MUSEUM CONCERT THEATER SPRING FESTIVAL DESIGN EXHIBITION PRINT CITY HALL OPENING NIGHT MUSIC GALLERY".split()


def poster(seed, grid):
    rng = np.random.default_rng(seed)
    im = Image.new("RGB", (W, H), (243, 242, 238)); d = ImageDraw.Draw(im)
    m = 60; colw = (W - 2 * m) / 4
    starts = [m + i * colw for i in range(4)]
    n_t, n_p = int(rng.integers(6, 11)), int(rng.integers(1, 4))
    f = ImageFont.truetype(synth.FONT, int(rng.integers(26, 40)))
    y = m
    items = []
    for _ in range(n_p):
        w = int(colw * rng.integers(1, 3) - 20); h = int(rng.uniform(150, 300)); items.append(("p", w, h))
    for _ in range(n_t):
        items.append(("t", " ".join(rng.choice(WORDS, int(rng.integers(1, 3)))), None))
    rng.shuffle(items)
    for kind, a, b in items:
        if kind == "p":
            w, h = a, b
            x = starts[int(rng.integers(0, 4 - max(0, round(w / colw) - 1)))] if grid else rng.uniform(m, W - m - w)
            d.rectangle([x, y, x + w, y + h], fill=synth.colour(rng, 1)); y += h + 30
        else:
            tw = f.getbbox(a)[2]
            x = starts[int(rng.integers(0, 3))] if grid else rng.uniform(m, max(m + 1, W - m - tw))
            d.text((x, y), a, font=f, fill=(20, 20, 20)); y += int(f.size * 1.6)
        if y > H - 120: break
    return im


ENG = None


def one(args):
    global ENG
    seed, grid = args
    if ENG is None:
        from rapidocr_onnxruntime import RapidOCR
        ENG = RapidOCR()
    import text_run, gridillu
    im = poster(seed, grid)
    _, boxes = text_run.measure(ENG, im)
    g, _ = gridillu.grid_measures(im, [b["p"] for b in boxes])
    return dict(seed=seed, grid=grid, nbox=len(boxes), **g)


if __name__ == "__main__":
    rows = Pool(2).map(one, [(90000 + i, gr) for i in range(100) for gr in (1, 0)], chunksize=5)
    json.dump(rows, open("grid_synth_rows.json", "w"))
    poster(90000, 1).resize((250, 354)).save("samples/grid_1.png"); poster(90000, 0).resize((250, 354)).save("samples/grid_0.png")
    out = {"ocr_found": float(np.mean([r["nbox"] > 0 for r in rows]))}
    for m in ["G_align", "G_period"]:
        r = [x for x in rows if x[m] is not None]
        out[m] = dict(n=len(r), auc=round(float(roc_auc_score([x["grid"] for x in r], [x[m] for x in r])), 3))
    print(out); json.dump(out, open("grid_synth_results.json", "w"), indent=1)
