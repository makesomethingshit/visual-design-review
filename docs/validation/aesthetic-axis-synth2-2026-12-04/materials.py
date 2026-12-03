"""All material measures in Python, following formulas doc §0–§14 (and the browser probe for components / F_c)."""
import math, numpy as np, cv2
from scipy import ndimage as ndi
import hyp


def sobel_edges(L):
    gx = ndi.sobel(L, 1) / 8.0
    gy = ndi.sobel(L, 0) / 8.0
    return np.hypot(gx, gy) > 8


def measure(img):
    B = hyp.base(img)
    lab, ink, G, rgb = B["lab"], B["ink"], B["G"], B["rgb"]
    H, W = ink.shape
    L = lab[..., 0]
    v = {}
    v["D_a"] = float(ink.mean())
    v["D_b"] = float(sobel_edges(L).mean())
    Da = v["D_a"]
    mir = ink[:, ::-1]
    inter, uni = (ink & mir).sum(), (ink | mir).sum()
    iou = inter / uni if uni else 1.0
    E = Da / (2 - Da) if Da < 1 else 1.0
    v["S_a"] = float((iou - E) / (1 - E)) if E < 1 else 0.0
    dE = B["dE"]
    m = np.minimum(1, dE / 50) * (1 + 0.5 * (1 - L / 100))
    ys, xs = np.mgrid[0:H, 0:W]
    tot = m.sum()
    cx, cy = (m * xs).sum() / tot, (m * ys).sum() / tot
    c0 = np.array([W / 2, H / 2])
    v["B_a"] = float(np.hypot(cx - c0[0], cy - c0[1]) / np.hypot(*c0))
    h = B.setdefault("h", hyp.gabor(L))
    v["O_a"] = float(h[0] + h[12])
    C = np.hypot(lab[..., 1], lab[..., 2])
    Pc = C > 15
    if Pc.sum() < 0.02 * H * W:
        v["U_a"] = 0.0
    else:
        hue = np.arctan2(lab[..., 2], lab[..., 1])[Pc]
        q = np.bincount(((hue + np.pi) / (2 * np.pi) * 36).astype(int) % 36, minlength=36) / Pc.sum()
        nz = q[q > 0]
        v["U_a"] = float(-(nz * np.log(nz)).sum() / math.log(36))
    mx, mn = rgb.max(2), rgb.min(2)
    v["K_a"] = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0).mean())
    v["L_a"] = float(L.std() / 50)
    v["G_a"] = float(G[0] / 100)
    # components / F_c as in the browser probe: 4x4 blocks with >= 8 ink pixels, 4-connected
    hc, wc = H // 4, W // 4
    blk = ink[:hc * 4, :wc * 4].reshape(hc, 4, wc, 4).sum((1, 3)) >= 8
    lb, n = ndi.label(blk)
    sz = np.bincount(lb.ravel())[1:] if n else np.array([0])
    v["components"] = int(n)
    v["F_c"] = float(sz.max() / sz.sum()) if n else 0.0
    v["F_b"] = hyp.F_b(B)
    v["P_a"] = hyp.P_a(B)
    v["C_e"] = hyp.C_e(B)
    b = max(1, round(0.01 * min(H, W)))
    ring = np.ones_like(ink, bool); ring[b:H - b, b:W - b] = False
    v["bleed"] = float(ink[ring].mean())
    return v
