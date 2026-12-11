"""Typeface measures inside OCR text boxes (gyeol doc §7)."""
import json, math
import numpy as np, cv2
from PIL import Image
from skimage.color import rgb2lab
from skimage.morphology import skeletonize
from scipy import ndimage as ndi
from groups_run import load


def box_mask(L, p):
    x0, y0 = int(max(0, min(q[0] for q in p))), int(max(0, min(q[1] for q in p)))
    x1, y1 = int(min(L.shape[1], max(q[0] for q in p))), int(min(L.shape[0], max(q[1] for q in p)))
    if x1 - x0 < 8 or y1 - y0 < 8:
        return None
    sub = L[y0:y1, x0:x1]
    g = np.clip(sub * 2.55, 0, 255).astype(np.uint8)
    _, th = cv2.threshold(g, 0, 1, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    border = np.concatenate([th[0], th[-1], th[:, 0], th[:, -1]])
    ink = th == 0 if border.mean() > 0.5 else th == 1
    return ink


def measure_box(m):
    H, W = m.shape
    if m.sum() < 20:
        return None
    dt = ndi.distance_transform_edt(m)
    sk = skeletonize(m)
    sw = dt[sk]
    if len(sw) < 5:
        return None
    v = dict(Y_contrast=float(sw.std() / sw.mean()), Y_weight=float(min(1, 2 * sw.mean() / H)))
    cols = [np.where(m[:, x])[0] for x in range(W)]
    xs = [x for x, c in enumerate(cols) if len(c)]
    bot = np.array([cols[x].max() for x in xs], float)
    if len(xs) >= 5:
        a, b = np.polyfit(xs, bot, 1)
        res = bot - (a * np.array(xs) + b)
        r1 = res.std() / H
    else:
        r1 = 0.0
    n, lb, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    hs = st[1:, cv2.CC_STAT_HEIGHT]; ws = st[1:, cv2.CC_STAT_WIDTH]
    big = hs >= 0.3 * H
    r2 = float(hs[big].std() / hs[big].mean()) if big.sum() >= 2 else 0.0
    v["Y_irreg"] = float((r1 + r2) / 2)
    v["Y_cond"] = float(np.median(ws[big] / hs[big])) if big.any() else None
    gy = np.abs(np.diff(m.astype(np.int8), axis=0)); gx = np.abs(np.diff(m.astype(np.int8), axis=1))
    band = np.zeros(H - 1, bool); t = max(1, int(0.18 * H)); band[:t] = True; band[-t:] = True
    hz = gy[band].sum() / max(1, gy.sum()); vt = gx.sum() / max(1, gx.sum() + gy.sum())
    v["Y_terminal"] = float(hz / max(1e-6, vt))
    return v


def measure(key, boxes):
    im = load(key).convert("RGB"); s = 1400 / max(im.size)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    L = rgb2lab(np.asarray(im, float) / 255)[..., 0]
    acc, wsum = {}, 0.0
    for b in boxes:
        m = box_mask(L, b["p"])
        if m is None:
            continue
        v = measure_box(m)
        if v is None:
            continue
        w = m.size; wsum += w
        for k, x in v.items():
            if x is None:
                continue
            acc.setdefault(k, [0.0, 0.0]); acc[k][0] += w * x; acc[k][1] += w
    return {k: (acc[k][0] / acc[k][1] if k in acc else None) for k in ["Y_contrast", "Y_weight", "Y_irreg", "Y_terminal", "Y_cond"]}


if __name__ == "__main__":
    BX = json.load(open("text_boxes.json"))
    keys = json.load(open("groups_results.json"))["keys"]
    from multiprocessing import Pool
    with Pool(2) as p:
        R = dict(zip(keys, p.starmap(measure, [(k, BX[k]) for k in keys])))
    json.dump(R, open("typeface.json", "w"), indent=0)
    print(sum(R[k]["Y_contrast"] is not None for k in keys), "of", len(keys), "posters with measurable text")
