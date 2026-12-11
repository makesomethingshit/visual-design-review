"""Pixel hypotheses from aesthetic-axis-formulas-2026-12-01.md §0, §1, §7, §9, §13, §14 and the new §21.

Python re-implementation of the browser probe (formula_probe.js) for the hypotheses used here.
Gabor follows §0 (400px, 24 orientations, wavelength 8px); the browser probe ran it at 200px.
"""
import math
import numpy as np
import cv2
from PIL import Image
from skimage.color import rgb2lab
from scipy import ndimage as ndi

N_L, TAU_INK = 400, 10.0


def prep(img: Image.Image):
    img = img.convert("RGB")
    s = N_L / max(img.size)
    img = img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)
    rgb = np.asarray(img, dtype=np.float64) / 255.0
    return rgb, rgb2lab(rgb)


def ground(rgb, lab):
    H, W = rgb.shape[:2]
    m = min(H, W)
    a, b = max(1, round(0.02 * m)), max(2, round(0.04 * m))
    band = np.zeros((H, W), bool)
    band[a:b, a:W - a] = band[H - b:H - a, a:W - a] = True
    band[a:H - a, a:b] = band[a:H - a, W - b:W - a] = True
    q = (rgb[band] * 255).astype(int) >> 4
    keys, cnt = np.unique(q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2], return_counts=True)
    cen = np.stack([(keys >> 8) & 15, (keys >> 4) & 15, keys & 15], 1) * 16 + 8
    order = np.argsort(-cnt)
    group = -np.ones(len(keys), int)
    for g, i in enumerate(order):
        if group[i] >= 0:
            continue
        free = group < 0
        near = free & (np.abs(cen - cen[i]).max(1) <= 48)
        group[near] = g
    sizes = np.bincount(group, weights=cnt)
    best = np.argmax(sizes)
    sel = np.isin(q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2], keys[group == best])
    return lab[band][sel].mean(0)


def base(img):
    rgb, lab = prep(img)
    G = ground(rgb, lab)
    dE = np.linalg.norm(lab - G, axis=2)
    ink = dE > TAU_INK
    return dict(rgb=rgb, lab=lab, G=G, dE=dE, ink=ink)


def gabor(L):
    L = L.astype(np.float32)
    resp = []
    for k in range(24):
        th = k * math.pi / 24
        kr = cv2.getGaborKernel((33, 33), 4.0, th, 8.0, 1.0, 0, ktype=cv2.CV_32F)
        ki = cv2.getGaborKernel((33, 33), 4.0, th, 8.0, 1.0, math.pi / 2, ktype=cv2.CV_32F)
        kr -= kr.mean()
        resp.append(np.hypot(cv2.filter2D(L, -1, kr), cv2.filter2D(L, -1, ki)))
    R = np.stack(resp)
    k = R.argmax(0)
    r = R.max(0)
    flat = r.ravel()
    top = np.argsort(-flat)[:10000]
    h = np.bincount(k.ravel()[top], weights=flat[top], minlength=24)
    return h / h.sum() if h.sum() else h


def C_b(B):
    h = B.setdefault("h", gabor(B["lab"][..., 0]))
    nz = h[h > 0]
    return float(-(nz * np.log2(nz)).sum() / math.log2(24))


def O_a(B):
    h = B.setdefault("h", gabor(B["lab"][..., 0]))
    return float(h[0] + h[12])


def interior(ink):
    return ndi.binary_erosion(ink, np.ones((3, 3)), border_value=0)


def D_a(B):
    return float(B["ink"].mean())


def F_b(B):
    s = B["ink"].sum()
    return float(interior(B["ink"]).sum() / s) if s else 0.0


def F_c(B):
    ink = B["ink"]
    H, W = ink.shape
    s = 100 / max(H, W)
    small = cv2.resize(ink.astype(np.float32), (max(1, round(W * s)), max(1, round(H * s))), interpolation=cv2.INTER_AREA) >= 0.5
    lab, n = ndi.label(small)
    if not n:
        return 0.0
    sz = np.bincount(lab.ravel())[1:]
    return float(sz.max() / sz.sum())


def P_a(B):
    it = interior(B["ink"])
    if not it.sum():
        return 0.0
    L = B["lab"][..., 0]
    m = ndi.uniform_filter(L, 3)
    sd = np.sqrt(np.maximum(ndi.uniform_filter(L * L, 3) - m * m, 0))
    return float(((sd > 0.4) & (sd < 6) & it).sum() / it.sum())


# ---- §21.1 curvature from contour turning ----
K_TURN, SIG, MINPTS = 8, 2.0, 60


def _turning(c, k=K_TURN):
    p = c[:, 0, :].astype(np.float64)
    p = ndi.gaussian_filter1d(p, SIG, axis=0, mode="wrap")
    f = np.roll(p, -k, 0) - p
    b = p - np.roll(p, k, 0)
    d = np.arctan2(f[:, 1], f[:, 0]) - np.arctan2(b[:, 1], b[:, 0])
    return np.degrees((d + np.pi) % (2 * np.pi) - np.pi)


def _curve_points(t, sign_rule, k=K_TURN):
    a = np.abs(t)
    cand = (a >= 5) & (a <= 45)
    n = len(t)
    # corners: local maxima of |t| above 45 and their k-neighbourhood
    corner = np.zeros(n, bool)
    peaks = np.where((a > 45) & (a >= np.roll(a, 1)) & (a >= np.roll(a, -1)))[0]
    for p in peaks:
        corner[(np.arange(p - k, p + k + 1)) % n] = True
    cand &= ~corner
    if sign_rule:
        s = np.sign(t) * cand
        keep = np.zeros(n, bool)
        # runs of the same non-zero sign, length >= k (circular)
        if cand.all() and (np.abs(s.sum()) == n):
            return np.ones(n, bool)
        start = np.argmin(cand) if not cand.all() else 0
        idx = (np.arange(n) + start) % n
        run = []
        for i in idx:
            if run and s[i] != 0 and s[i] == s[run[-1]]:
                run.append(i)
            else:
                if len(run) >= k:
                    keep[run] = True
                run = [i] if s[i] != 0 else []
        if len(run) >= k:
            keep[run] = True
        cand = keep
    return cand


def _contours(B):
    if "cont" not in B:
        cs, _ = cv2.findContours(B["ink"].astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        B["cont"] = [c for c in cs if len(c) >= MINPTS]
    return B["cont"]


def _C(B, sign_rule):
    tot = cur = 0
    for c in _contours(B):
        t = _turning(c)
        tot += len(t)
        cur += _curve_points(t, sign_rule).sum()
    return float(cur / tot) if tot else None


def C_e(B):
    return _C(B, True)


def C_e0(B):
    return _C(B, False)


# ---- §21.2 module: repeated primitives ----
def _components(B, min_area=0.0005):
    ink = B["ink"].astype(np.uint8)
    H, W = ink.shape
    n, lab, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    out = []
    for j in range(1, n):
        A = stats[j, cv2.CC_STAT_AREA]
        if A < min_area * H * W:
            continue
        m = (lab == j).astype(np.uint8)
        cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        outer = max(cs, key=cv2.contourArea)
        P = cv2.arcLength(outer, True)
        hull = cv2.contourArea(cv2.convexHull(outer))
        (cx, cy), (w, h), ang = cv2.minAreaRect(outer)
        holes = sum(1 for i in range(len(cs)) if hier[0][i][3] >= 0 and cv2.contourArea(cs[i]) > 4)
        out.append(dict(A=float(A), c=4 * math.pi * A / P ** 2 if P else 0, s=min(1.0, A / hull) if hull else 1,
                        e=math.log(max(w, h) / max(1.0, min(w, h))), h=holes))
    return out


def _same(a, b):
    return abs(a["c"] - b["c"]) <= 0.08 and abs(a["s"] - b["s"]) <= 0.06 and abs(a["e"] - b["e"]) <= 0.15 and a["h"] == b["h"]


def M_d(B):
    cs = B.setdefault("comps", _components(B))
    if len(cs) < 3:
        return None
    tot = sum(c["A"] for c in cs)
    rep = sum(c["A"] for i, c in enumerate(cs) if any(_same(c, d) for j, d in enumerate(cs) if j != i))
    return rep / tot


def M_e(B):
    cs = B.setdefault("comps", _components(B))
    n = len(cs)
    if n < 3:
        return None
    reps = []
    for c in sorted(cs, key=lambda c: -c["A"]):
        if not any(_same(c, r) for r in reps):
            reps.append(c)
    return 1 - (len(reps) - 1) / (n - 1)


ALL = dict(C_e=C_e, C_e0=C_e0, C_b=C_b, O_a=O_a, P_a=P_a, D_a=D_a, F_b=F_b, F_c=F_c, M_d=M_d, M_e=M_e)


def measure(img, names=None):
    B = base(img)
    return {k: f(B) for k, f in ALL.items() if names is None or k in names}


# ---- §21.5 colour-region versions ----
from sklearn.cluster import KMeans


def regions(B, min_area=0.0005):
    key = ("regions", min_area)
    if key in B:
        return B[key]
    lab = B["lab"]
    H, W = lab.shape[:2]
    X = lab.reshape(-1, 3)
    rng = np.random.default_rng(0)
    sample = X[rng.choice(len(X), min(20000, len(X)), replace=False)]
    km = KMeans(8, n_init=4, random_state=0).fit(sample)
    lbl = km.predict(X).reshape(H, W).astype(np.uint8)
    lbl = ndi.generic_filter(lbl, lambda v: np.bincount(v.astype(int), minlength=8).argmax(), size=3, mode="nearest").astype(np.uint8)
    out = []
    for k in range(8):
        n, cc, stats, _ = cv2.connectedComponentsWithStats((lbl == k).astype(np.uint8), connectivity=8)
        for j in range(1, n):
            if stats[j, cv2.CC_STAT_AREA] < min_area * H * W:
                continue
            m = cc == j
            mean = lab[m].mean(0)
            out.append(dict(mask=m, bg=bool(np.linalg.norm(mean - B["G"]) <= TAU_INK)))
    B[key] = out
    return out


def _region_contour(m):
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    return [c for c in cs if len(c) >= MINPTS]


def C_f(B):
    tot = cur = 0
    for r in regions(B):
        for c in _region_contour(r["mask"]):
            t = _turning(c)
            tot += len(t)
            cur += _curve_points(t, True).sum()
    return float(cur / tot) if tot else None


def _desc(m):
    cs, hier = cv2.findContours(m.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    outer = max(cs, key=cv2.contourArea)
    A = float(m.sum())
    P = cv2.arcLength(outer, True)
    hull = cv2.contourArea(cv2.convexHull(outer))
    (_, _), (w, h), _ = cv2.minAreaRect(outer)
    holes = sum(1 for i in range(len(cs)) if hier[0][i][3] >= 0 and cv2.contourArea(cs[i]) > 4)
    return dict(A=A, c=4 * math.pi * A / P ** 2 if P else 0, s=min(1.0, A / hull) if hull else 1,
                e=math.log(max(w, h) / max(1.0, min(w, h))), h=holes)


def _fig_regions(B):
    if "fig" not in B:
        B["fig"] = [_desc(r["mask"]) for r in regions(B) if not r["bg"]]
    return B["fig"]


def M_f(B):
    cs = _fig_regions(B)
    if len(cs) < 3:
        return None
    tot = sum(c["A"] for c in cs)
    return sum(c["A"] for i, c in enumerate(cs) if any(_same(c, d) for j, d in enumerate(cs) if j != i)) / tot


def M_g(B):
    cs = _fig_regions(B)
    n = len(cs)
    if n < 3:
        return None
    reps = []
    for c in sorted(cs, key=lambda c: -c["A"]):
        if not any(_same(c, r) for r in reps):
            reps.append(c)
    return 1 - (len(reps) - 1) / (n - 1)


ALL.update(C_f=C_f, M_f=M_f, M_g=M_g)


def C_g(B):
    tot = cur = 0
    for r in regions(B):
        for c in _region_contour(r["mask"]):
            k = max(K_TURN, round(0.03 * len(c)))
            t = _turning(c, k)
            tot += len(t)
            cur += _curve_points(t, True, k).sum()
    return float(cur / tot) if tot else None


ALL.update(C_g=C_g)


def _greedy(cs):
    n = len(cs)
    if n < 3:
        return None
    reps = []
    for c in sorted(cs, key=lambda c: -c["A"]):
        if not any(_same(c, r) for r in reps):
            reps.append(c)
    return 1 - (len(reps) - 1) / (n - 1)


def M_h(B):
    return _greedy([_desc(r["mask"]) for r in regions(B, 0.003) if not r["bg"]])


def M_i(B):
    return _greedy(_components(B, 0.003))


ALL.update(M_h=M_h, M_i=M_i)


def M_j(B):
    cs = _components(B, 0.003)
    if len(cs) < 3:
        return None
    def d(a, b):
        if a["h"] != b["h"]:
            return math.inf
        return max(abs(a["c"] - b["c"]) / 0.08, abs(a["s"] - b["s"]) / 0.06, abs(a["e"] - b["e"]) / 0.15)
    tot = sum(c["A"] for c in cs)
    return sum(c["A"] * math.exp(-min(d(c, o) for j, o in enumerate(cs) if j != i)) for i, c in enumerate(cs)) / tot


ALL.update(M_j=M_j)
