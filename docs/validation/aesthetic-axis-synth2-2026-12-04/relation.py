"""Text-picture placement measures (formulas doc §29)."""
import numpy as np, cv2
from PIL import Image
from skimage.color import rgb2lab
import hyp

N_T = 1400


def picture_mask(img, boxes):
    rgb = np.asarray(img, float) / 255
    lab = rgb2lab(rgb)
    G = hyp.ground(rgb, lab)
    ink = np.linalg.norm(lab - G, axis=2) > hyp.TAU_INK
    H, W = ink.shape
    m = ink.copy()
    for b in boxes:
        e = 0.3 * b["h"]
        m[int(max(0, b["y0"] - e)):int(min(H, b["y1"] + e)), int(max(0, b["x0"] - e)):int(min(W, b["x1"] + e))] = False
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    keep = np.zeros(n, bool); keep[1:] = st[1:, cv2.CC_STAT_AREA] >= 0.002 * H * W
    return keep[lb]


def measure(eng, img, text_measure):
    img = img.convert("RGB"); s = N_T / max(img.size)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    W, H = img.size
    _, boxes = text_measure(eng, img)
    v = dict(R_nbox=len(boxes))
    if not boxes:
        return dict(v, R_over=None, R_split=None, R_edge=None)
    P = picture_mask(img, boxes)
    a = np.array([max(1.0, b["a"]) for b in boxes])
    if P.sum() == 0:
        v.update(R_over=None, R_split=None)
    else:
        over = []
        for b in boxes:
            e = 0.3 * b["h"]
            X0, Y0, X1, Y1 = int(max(0, b["x0"] - e)), int(max(0, b["y0"] - e)), int(min(W, b["x1"] + e)), int(min(H, b["y1"] + e))
            ring = np.ones((Y1 - Y0, X1 - X0), bool)
            ring[int(b["y0"]) - Y0:int(b["y1"]) - Y0, int(b["x0"]) - X0:int(b["x1"]) - X0] = False
            over.append(P[Y0:Y1, X0:X1][ring].mean() if ring.any() else 0)
        v["R_over"] = float((a * np.array(over)).sum() / a.sum())
        cx = np.array([(b["x0"] + b["x1"]) / 2 for b in boxes]) / W
        cy = np.array([(b["y0"] + b["y1"]) / 2 for b in boxes]) / H
        px = P.sum(0) / P.sum(); py = P.sum(1) / P.sum()
        cpx = np.cumsum(px); cpy = np.cumsum(py)
        best = 0.0
        for t in np.arange(0.05, 0.951, 0.01):
            for c, cp, N in ((cx, cpx, W), (cy, cpy, H)):
                tl = a[c < t].sum() / a.sum(); pl = cp[min(N - 1, int(t * N))]
                best = max(best, tl * (1 - pl), (1 - tl) * pl)
        v["R_split"] = float(best)
    d = np.array([min((b["x0"] + b["x1"]) / 2, W - (b["x0"] + b["x1"]) / 2, (b["y0"] + b["y1"]) / 2, H - (b["y0"] + b["y1"]) / 2) for b in boxes]) / (0.5 * min(W, H))
    v["R_edge"] = float((a * d).sum() / a.sum())
    return v
