"""Treatment detectors (trend-clusters §15). Each takes a PIL RGB image; TR-stretch also needs OCR boxes."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.color import rgb2lab
from skimage.feature import canny

WORK = 800


def prep(im):
    im = im.convert("RGB"); s = WORK / max(im.size)
    r = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    rgb = np.asarray(r, float) / 255
    return rgb, rgb2lab(rgb)


def blocks(a, b=32):
    H, W = a.shape[:2]
    for y in range(0, H - b + 1, b):
        for x in range(0, W - b + 1, b):
            yield a[y:y + b, x:x + b]


def grain(lab):
    L = lab[..., 0]; sm = ndi.gaussian_filter(L, 2.0); res = L - sm
    g = np.hypot(ndi.sobel(ndi.gaussian_filter(L, 3), 0), ndi.sobel(ndi.gaussian_filter(L, 3), 1))
    flat = g < np.percentile(g, 50)
    vals = [r[f].std() for r, f in zip(blocks(res, 16), blocks(flat, 16)) if f.mean() > 0.8]
    return float(np.median(vals)) if vals else 0.0


def grad(lab):
    """Share of 32px blocks whose colour varies (range > 8, chroma range > 6) yet is near-planar (linear fit R2 > 0.9)."""
    sm = ndi.gaussian_filter(lab, (1.5, 1.5, 0)); n = hit = 0
    yy, xx = np.mgrid[0:32, 0:32]; A = np.column_stack([yy.ravel(), xx.ravel(), np.ones(32 * 32)])
    for blk in blocks(sm, 32):
        n += 1; b2 = blk.reshape(-1, 3)
        rng = np.sqrt(((b2.max(0) - b2.min(0)) ** 2).sum()); crng = np.sqrt(((b2[:, 1:].max(0) - b2[:, 1:].min(0)) ** 2).sum())
        if rng <= 8 or crng <= 6: continue
        coef, res, *_ = np.linalg.lstsq(A, b2, rcond=None)
        r2 = 1 - ((b2 - A @ coef) ** 2).sum() / (((b2 - b2.mean(0)) ** 2).sum() + 1e-9)
        if r2 > 0.9: hit += 1
    return hit / n if n else 0.0


def dot(lab):
    L = lab[..., 0]; vals = []
    H, W = L.shape; yy, xx = np.mgrid[-32:32, -32:32]; rad = np.hypot(yy, xx); ang = np.degrees(np.arctan2(yy, xx)) % 180
    band = (rad >= 5) & (rad <= 30)
    for y in range(0, H - 64 + 1, 48):
        for x in range(0, W - 64 + 1, 48):
            p = L[y:y + 64, x:x + 64]
            if p.std() < 5: continue
            F = np.abs(np.fft.fftshift(np.fft.fft2((p - p.mean()) * np.hanning(64)[:, None] * np.hanning(64)[None])))
            mu = F[band].mean() + 1e-6; Fb = np.where(band, F, 0)
            j = np.argmax(Fb); a1 = ang.flat[j]; r1 = rad.flat[j]
            d = np.abs(((ang - a1) + 90) % 180 - 90)
            m2 = np.where(band & (d >= 75) & (np.abs(rad - r1) <= 2), F, 0).max()  # square-lattice partner: same radius, ~90 deg
            m3 = np.where((rad >= 5) & (rad <= 31) & (d >= 35) & (d <= 55) & (np.abs(rad - np.sqrt(2) * r1) <= 2.5), F, 0).max()  # diagonal harmonic of a dot lattice
            vals.append(min(m2, m3) / mu)
    return float(np.percentile(vals, 90)) if vals else 0.0


def chrome(lab):
    L = lab[..., 0]; C = np.hypot(lab[..., 1], lab[..., 2]); hp = np.abs(L - ndi.gaussian_filter(L, 2))
    n = hit = 0
    for lb, cb, hb in zip(blocks(L, 32), blocks(C, 32), blocks(hp, 32)):
        n += 1
        hist = np.bincount(np.clip((lb // 4).astype(int), 0, 25).ravel(), minlength=26); top2 = np.sort(hist)[-2:].sum() / hist.sum()
        if cb.mean() < 18 and (lb.max() - lb.min()) > 55 and np.median(hb) < 1.5 and top2 < 0.5: hit += 1
    return hit / n if n else 0.0


def pixel(lab):
    """Edges snapped to a regular grid: phase concentration of axis-edge positions for the best cell size, per 128px tile."""
    L = lab[..., 0]; E = canny(L / 100, sigma=1)
    gy, gx = ndi.sobel(L, 0), ndi.sobel(L, 1)
    vert = E & (np.abs(gx) > 3 * np.abs(gy)); hori = E & (np.abs(gy) > 3 * np.abs(gx))
    H, W = L.shape; us = np.arange(6, 40, 0.25); scores = []
    for y in range(0, H - 128 + 1, 96):
        for x in range(0, W - 128 + 1, 96):
            vx = np.where(vert[y:y + 128, x:x + 128])[1]; hy = np.where(hori[y:y + 128, x:x + 128])[0]
            if len(vx) < 60 or len(hy) < 60: continue
            if len(np.unique(vx)) < 8 or len(np.unique(hy)) < 8: continue
            if (len(vx) + len(hy)) / max(1, E[y:y + 128, x:x + 128].sum()) < 0.7: continue
            best = 0
            for u in us:
                ux, uy = np.unique(vx), np.unique(hy)  # distinct grid lines, not edge mass
                cx = np.bincount(((ux / u) % 1 * 8).astype(int), minlength=8).max() / len(ux) * 8
                cy = np.bincount(((uy / u) % 1 * 8).astype(int), minlength=8).max() / len(uy) * 8
                best = max(best, min(cx, cy))
            scores.append(best)
    return float(np.max(scores)) if scores else 0.0


def duo(lab, mask=None):
    """Textured continuous-tone blocks (detail, tonal range, few hard edges), then 1-D colour-line fit in Lab."""
    L = lab[..., 0]; hp = L - ndi.gaussian_filter(L, 1.5); Ls = ndi.gaussian_filter(L, 3); pix = []; gl = grain(lab)
    H, W = L.shape
    for y in range(0, H - 16 + 1, 16):
        for x in range(0, W - 16 + 1, 16):
            lb = L[y:y + 16, x:x + 16]
            hb = np.bincount(np.clip((lb // 2).astype(int), 0, 50).ravel(), minlength=51); top2 = np.sort(hb)[-2:].sum() / hb.sum()
            sb = Ls[y:y + 16, x:x + 16]
            if sb.max() - sb.min() > 15 and top2 < 0.4 and (hb > 0).sum() > 12 and 3 * gl + 0.3 < hp[y:y + 16, x:x + 16].std() < 8:
                pix.append(lab[y:y + 16, x:x + 16].reshape(-1, 3))
    if len(pix) < 8: return 0.0
    P0 = np.vstack(pix); P = P0 - P0.mean(0)
    ev = np.linalg.svd(P[::5], full_matrices=False)[1] ** 2
    lin = ev[0] / ev.sum(); cmax = np.percentile(np.hypot(P0[:, 1], P0[:, 2]), 95)
    if cmax < 15: return 0.0
    return float(lin * min(1.0, cmax / 25) * min(1.0, len(pix) / 40))


def ink(rgb, lab):
    from sklearn.cluster import KMeans
    X = lab[::4, ::4].reshape(-1, 3)
    km = KMeans(10, n_init=2, random_state=0).fit(X)
    share = np.bincount(km.labels_, minlength=10) / len(X); o = np.argsort(-share); top4 = share[o[:4]].sum()
    from skimage.color import lab2rgb
    cen = km.cluster_centers_; crgb = lab2rgb(cen[None])[0]
    over = 0
    for i in o[:8]:
        for j in o[:8]:
            if i >= j: continue
            prod = crgb[i] * crgb[j]; pl = rgb2lab(prod[None, None])[0, 0]
            d = np.sqrt(((cen[o[:10]] - pl) ** 2).sum(1))
            if (d < 12).any() and min(np.sqrt(((cen[i] - pl) ** 2).sum()), np.sqrt(((cen[j] - pl) ** 2).sum())) > 15 and min(np.hypot(*cen[i][1:]), np.hypot(*cen[j][1:])) > 15: over += 1
    return float(over + top4)


def stretch(boxes):
    """boxes: text_run boxes with 'txt', 'h' (short side) and 'a' (area); width = a / h."""
    vals = []
    for b in boxes:
        t = (b.get("txt") or "").replace(" ", "")
        if len(t) < 3 or not b.get("h"): continue
        w_ = b["a"] / b["h"]
        vals.append((np.log((w_ / len(t)) / b["h"]), b["a"]))
    if not vals: return None
    v, w = np.array(vals).T
    return float((np.abs(v - np.log(0.62)) * w).sum() / w.sum())


def all_but_stretch(im):
    rgb, lab = prep(im)
    return dict(TR_grain=grain(lab), TR_grad=grad(lab), TR_dot=dot(lab), TR_chrome=chrome(lab), TR_pixel=pixel(lab), TR_duo=duo(lab), TR_ink=ink(rgb, lab))
