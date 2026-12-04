"""Lettering and image-type measures (formulas doc §26). Developed on the exploration set only.

Text-like components come from MSER on L* at 800px long side, filtered by shape and stroke-width
consistency, then chained into lines of >= 3 neighbours with similar height.
"""
import math
import numpy as np
import cv2
from scipy import ndimage as ndi
from PIL import Image
from skimage.color import rgb2lab

N_T = 1400


def _lab(img, n):
    img = img.convert("RGB")
    s = n / max(img.size)
    img = img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)
    rgb = np.asarray(img, np.float64) / 255
    return rgb, rgb2lab(rgb)


def text_components(L):
    H, W = L.shape
    g = np.clip(L * 2.55, 0, 255).astype(np.uint8)
    mser = cv2.MSER_create(delta=5, min_area=int(0.00002 * H * W) + 12, max_area=int(0.06 * H * W), max_variation=0.3)
    out = []
    for inv in (False, True):
        regs, boxes = mser.detectRegions(255 - g if inv else g)
        for pts, (x, y, w, h) in zip(regs, boxes):
            if h < 7 or w < 2 or h > 0.45 * H or w > 0.45 * W:
                continue
            asp = w / h
            if not (0.08 <= asp <= 3.0):
                continue
            m = np.zeros((h + 2, w + 2), np.uint8)
            m[pts[:, 1] - y + 1, pts[:, 0] - x + 1] = 1
            fill = len(pts) / (w * h)
            if not (0.12 <= fill <= 0.95):
                continue
            dt = ndi.distance_transform_edt(m)
            sk = dt[(dt >= np.roll(dt, 1, 0)) & (dt >= np.roll(dt, -1, 0)) & (dt >= np.roll(dt, 1, 1)) & (dt >= np.roll(dt, -1, 1)) & (m > 0)]
            if len(sk) < 3:
                continue
            swv = sk.std() / sk.mean()
            if swv > 0.8:
                continue
            out.append(dict(x=x, y=y, w=w, h=h, cx=x + w / 2, cy=y + h / 2, sw=float(sk.mean()), swv=float(swv), area=len(pts)))
    # de-duplicate nested regions (keep the larger of boxes overlapping > 70%)
    out.sort(key=lambda c: -c["w"] * c["h"])
    keep = []
    for c in out:
        if any(_iou(c, k) > 0.7 for k in keep):
            continue
        keep.append(c)
    return keep


def _iou(a, b):
    x0, y0 = max(a["x"], b["x"]), max(a["y"], b["y"])
    x1, y1 = min(a["x"] + a["w"], b["x"] + b["w"]), min(a["y"] + a["h"], b["y"] + b["h"])
    i = max(0, x1 - x0) * max(0, y1 - y0)
    return i / min(a["w"] * a["h"], b["w"] * b["h"])


def text_lines(cs):
    """Chain components into lines: neighbour within 1.5 h horizontally (or vertically for vertical text), height ratio < 1.5."""
    n = len(cs)
    parent = list(range(n))
    def f(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i in range(n):
        a = cs[i]
        for j in range(i + 1, n):
            b = cs[j]
            hr = max(a["h"], b["h"]) / min(a["h"], b["h"])
            if hr > 1.5:
                continue
            hm = (a["h"] + b["h"]) / 2
            if math.hypot(a["cx"] - b["cx"], a["cy"] - b["cy"]) < 1.3 * hm + 0.5 * max(a["w"], b["w"], a["h"], b["h"]) - 0.5 * hm:
                parent[f(i)] = f(j)
    groups = {}
    for i in range(n):
        groups.setdefault(f(i), []).append(cs[i])
    lines = []
    for g in groups.values():
        if len(g) < 3:
            continue
        pts = np.array([[c["cx"], c["cy"]] for c in g])
        pc = pts - pts.mean(0)
        u, s, vt = np.linalg.svd(pc, full_matrices=False)
        ang = math.degrees(math.atan2(vt[0][1], vt[0][0])) % 180
        resid = s[1] / math.sqrt(len(g)) if len(s) > 1 else 0
        hm = np.mean([c["h"] for c in g])
        xs = [c["x"] for c in g] + [c["x"] + c["w"] for c in g]
        ys = [c["y"] for c in g] + [c["y"] + c["h"] for c in g]
        lines.append(dict(comps=g, angle=ang, straight=resid / hm, h=hm, box=(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))))
    return lines


def spectral_slope(L):
    """Slope of the radially averaged log amplitude spectrum (Redies 2007; Graham & Field 2007)."""
    H, W = L.shape
    n = min(H, W)
    sq = L[(H - n) // 2:(H - n) // 2 + n, (W - n) // 2:(W - n) // 2 + n]
    sq = (sq - sq.mean()) * np.outer(np.hanning(n), np.hanning(n))
    A = np.abs(np.fft.fftshift(np.fft.fft2(sq)))
    yy, xx = np.indices(A.shape); r = np.hypot(yy - n / 2, xx - n / 2).astype(int)
    prof = np.bincount(r.ravel(), A.ravel()) / np.maximum(1, np.bincount(r.ravel()))
    f = np.arange(len(prof))
    sel = (f >= 10) & (f <= n // 2 - 10)
    return float(np.polyfit(np.log(f[sel]), np.log(prof[sel] + 1e-9), 1)[0])


def flat_share(rgb):
    q = (rgb * 255).astype(int) >> 4
    k = q[..., 0] * 256 + q[..., 1] * 16 + q[..., 2]
    cnt = np.sort(np.bincount(k.ravel(), minlength=4096))[::-1]
    return float(cnt[:8].sum() / k.size)


def measure(img, ink400=None, return_debug=False):
    rgb, lab = _lab(img, N_T)
    L = lab[..., 0]
    H, W = L.shape
    cs = text_components(L)
    lines = text_lines(cs)
    tcomp = [c for l in lines for c in l["comps"]]
    v = {}
    v["X_t"] = float(sum(c["w"] * c["h"] for c in tcomp) / (H * W))
    v["X_nlines"] = len(lines)
    if lines:
        w = np.array([len(l["comps"]) for l in lines], float)
        axis = np.array([(min(l["angle"], 180 - l["angle"]) < 3) or (abs(l["angle"] - 90) < 3) for l in lines], float)
        v["X_lin"] = float((w * axis * np.array([l["straight"] < 0.15 for l in lines])).sum() / w.sum())
        v["X_sw"] = float(np.median([c["swv"] for c in tcomp]))
        hs = np.array([l["h"] for l in lines])
        v["X_tscale"] = float(hs.max() / np.median(hs)) if len(hs) > 1 else 1.0
    else:
        v["X_lin"] = v["X_sw"] = v["X_tscale"] = None
    v["X_alpha"] = spectral_slope(L)
    v["X_flat"] = flat_share(rgb)
    if return_debug:
        return v, cs, lines, rgb
    return v
