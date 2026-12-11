"""§16 colour tone description in CIELAB LCh with a PCCS-structured operational tone grid."""
import numpy as np
from PIL import Image
from skimage.color import rgb2lab
TONES = ["W", "ltGy", "mGy", "dkGy", "Bk", "p", "ltg", "g", "dkg", "lt", "sf", "d", "dk", "b", "v", "s", "dp"]


def classify(L, C):
    t = np.empty(L.shape, dtype=object)
    a = C < 8; lo = (C >= 8) & (C < 20); mi = (C >= 20) & (C < 40); hi = C >= 40
    t[a & (L >= 90)] = "W"; t[a & (L >= 70) & (L < 90)] = "ltGy"; t[a & (L >= 40) & (L < 70)] = "mGy"; t[a & (L >= 20) & (L < 40)] = "dkGy"; t[a & (L < 20)] = "Bk"
    t[lo & (L >= 80)] = "p"; t[lo & (L >= 60) & (L < 80)] = "ltg"; t[lo & (L >= 40) & (L < 60)] = "g"; t[lo & (L < 40)] = "dkg"
    t[mi & (L >= 70)] = "lt"; t[mi & (L >= 55) & (L < 70)] = "sf"; t[mi & (L >= 40) & (L < 55)] = "d"; t[mi & (L < 40)] = "dk"
    t[hi & (L >= 70)] = "b"; t[hi & (L >= 40) & (L < 70) & (C >= 55)] = "v"; t[hi & (L >= 40) & (L < 70) & (C < 55)] = "s"; t[hi & (L < 40)] = "dp"
    return t


def describe(im):
    im = im.convert("RGB"); s = 400 / max(im.size)
    r = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    lab = rgb2lab(np.asarray(r, float) / 255).reshape(-1, 3); L, a, b = lab.T; C = np.hypot(a, b); h = np.arctan2(b, a)
    t = classify(L, C); out = {f"tone_{k}": float((t == k).mean()) for k in TONES}
    out.update(L_mean=float(L.mean()), L_contrast=float(np.percentile(L, 95) - np.percentile(L, 5)),
               L_high=float((L >= 70).mean()), L_low=float((L < 40).mean()),
               C_mean=float(C.mean()), C_p90=float(np.percentile(C, 90)), achromatic=float((C < 8).mean()))
    ch = C >= 8
    if ch.sum() > 50:
        w = C[ch]; z = (w * np.exp(1j * h[ch])).sum() / w.sum(); out["hue_dispersion"] = float(1 - abs(z))
        hd = (np.degrees(h[ch]) % 360); bins = np.bincount((hd // 30).astype(int), minlength=12) / len(L)
        out["hue_count"] = int((bins >= 0.02).sum()); out["hue_main"] = float(np.degrees(np.angle(z)) % 360)
        o = np.argsort(-bins); c1, c2 = o[0] * 30 + 15, o[1] * 30 + 15
        dh = abs(c1 - c2) % 360; out["dh_12"] = float(min(dh, 360 - dh)) if bins[o[1]] >= 0.02 else 0.0
        m1 = ch.copy(); m1[ch] = (hd // 30).astype(int) == o[0]; m2 = ch.copy(); m2[ch] = (hd // 30).astype(int) == o[1]
        out["dL_12"] = float(abs(L[m1].mean() - L[m2].mean())) if m2.sum() > 20 else 0.0
    else:
        out.update(hue_dispersion=0.0, hue_count=0, hue_main=float("nan"), dh_12=0.0, dL_12=0.0)
    return out
