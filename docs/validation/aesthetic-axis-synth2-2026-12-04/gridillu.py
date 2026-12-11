"""Grid regularity and illustration-manner measures (gyeol doc §9)."""
import json, math, re
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
import hyp, relation


def boxes_from_p(ps):
    out = []
    for p in ps:
        p = np.array(p, float)
        e1, e2 = p[1] - p[0], p[3] - p[0]
        l1, l2 = np.hypot(*e1), np.hypot(*e2)
        long, short = (e1, l2) if l1 >= l2 else (e2, l1)
        ang = math.degrees(math.atan2(long[1], long[0])) % 180
        out.append(dict(p=p.tolist(), h=float(short), a=float(l1 * l2), ang=ang, x0=float(p[:, 0].min()), y0=float(p[:, 1].min()),
                        x1=float(p[:, 0].max()), y1=float(p[:, 1].max())))
    return out


def grid_measures(img, ps):
    img = img.convert("RGB"); s = 1400 / max(img.size)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    W, H = img.size
    tb = boxes_from_p(ps)
    P = relation.picture_mask(img, tb) if tb else relation.picture_mask(img, [])
    n, lb, st, _ = cv2.connectedComponentsWithStats(P.astype(np.uint8), connectivity=8)
    pics = [(st[j, 0], st[j, 1], st[j, 0] + st[j, 2], st[j, 1] + st[j, 3], st[j, 4]) for j in range(1, n) if st[j, 4] >= 0.005 * W * H]
    elems = [(b["x0"], b["x1"]) for b in tb if min(b["ang"], 180 - b["ang"]) < 3] + [(x0, x1) for x0, y0, x1, y1, a in pics]
    v = {}
    if len(elems) >= 3:
        xs = sorted(e[0] for e in elems); k = 1; ref = xs[0]
        for x in xs[1:]:
            if x - ref > 0.01 * W: k += 1; ref = x
        v["G_align"] = 1 - (k - 1) / (len(xs) - 1)
    else:
        v["G_align"] = None
    if len(elems) >= 4:
        sig = np.zeros(W)
        for a, b in elems:
            sig[int(min(W - 1, max(0, a)))] = 1; sig[int(min(W - 1, max(0, b)))] = 1
        sig = ndi.gaussian_filter1d(sig, 0.005 * W)
        sig = sig - sig.mean()
        ac = np.correlate(sig, sig, "full")[W - 1:]
        lo, hi = int(W / 12), int(W / 3)
        v["G_period"] = float(ac[lo:hi].max() / ac[0]) if ac[0] > 0 else None
    else:
        v["G_period"] = None
    if pics:
        tot = sum(p[4] for p in pics)
        v["G_rect"] = float(sum(p[4] for p in pics if p[4] / ((p[2] - p[0]) * (p[3] - p[1])) >= 0.9) / tot)
    else:
        v["G_rect"] = None
    return v, tb


def illu_measures(img, tb1400):
    B = hyp.base(img); ink = B["ink"]; H, W = ink.shape
    per = lambda m: cv2.arcLength(max(cv2.findContours(m.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], key=len, default=np.zeros((1, 1, 2), np.int32)), True) if m.any() else 0
    def total_perim(m):
        cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        return sum(cv2.arcLength(c, True) for c in cs)
    sm = ndi.gaussian_filter(ink.astype(float), 3) > 0.5
    p0, p1 = total_perim(ink), total_perim(sm)
    v = {"I_rough": float(p0 / p1) if p1 > 0 else None}
    m = ink.copy()
    sc = W / (1400 * W / max(W, H)) if False else 400 / 1400
    for b in tb1400:
        m[int(b["y0"] * sc):int(b["y1"] * sc) + 1, int(b["x0"] * sc):int(b["x1"] * sc) + 1] = False
    if m.sum() > 50:
        dt = ndi.distance_transform_edt(m); sk = skeletonize(m); sw = dt[sk]
        v["I_stroke"] = float(sw.std() / sw.mean()) if len(sw) > 10 else None
    else:
        v["I_stroke"] = None
    return v


def text_case(ps_txt):
    up = lo = 0; base = []
    for b in ps_txt:
        t = re.sub(r"[^A-Za-z]", "", b.get("txt", ""))
        up += sum(c.isupper() for c in t); lo += sum(c.islower() for c in t)
    return {"Y_lower": (lo / (up + lo)) if (up + lo) >= 5 else None}


def baseline_wobble(img, ps):
    """Y-base: area-weighted mean of baseline residual / box height (first term of Y_irreg)."""
    import typeface
    from skimage.color import rgb2lab
    img = img.convert("RGB"); s = 1400 / max(img.size)
    r = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    L = rgb2lab(np.asarray(r, float) / 255)[..., 0]
    num = den = 0.0
    for p in ps:
        m = typeface.box_mask(L, p)
        if m is None or m.sum() < 20: continue
        H, W = m.shape
        cols = [np.where(m[:, x])[0] for x in range(W)]
        xs = [x for x, c in enumerate(cols) if len(c)]
        if len(xs) < 5: continue
        bot = np.array([cols[x].max() for x in xs], float)
        a, b = np.polyfit(xs, bot, 1)
        num += m.size * float((bot - (a * np.array(xs) + b)).std() / H); den += m.size
    return {"Y_base": num / den if den else None}
