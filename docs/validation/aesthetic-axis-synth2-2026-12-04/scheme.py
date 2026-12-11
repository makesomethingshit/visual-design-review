"""§18 rule-based colour-scheme type (PCCS-style) from the main colours of an image."""
import numpy as np
from PIL import Image
from skimage.color import rgb2lab
from sklearn.cluster import KMeans
import tone as TN
POS = {"p": (1, 0), "ltg": (1, 1), "g": (1, 2), "dkg": (1, 3), "lt": (2, 0), "sf": (2, 1), "d": (2, 2), "dk": (2, 3), "b": (3, 0), "v": (3, 1), "s": (3, 1), "dp": (3, 3)}
TYPES = ["무채색", "까마이외", "포 까마이외", "톤 온 톤", "톤 인 톤", "보색·대비", "중차 색상", "단색 강조"]


def main_colours(im, k=8):
    im = im.convert("RGB"); s = 200 / max(im.size)
    r = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    X = rgb2lab(np.asarray(r, float) / 255).reshape(-1, 3)
    km = KMeans(k, n_init=3, random_state=0).fit(X); sh = np.bincount(km.labels_, minlength=k) / len(X)
    out = []
    for j in np.argsort(-sh):
        if sh[j] < 0.05 or len(out) == 5: break
        L, a, b = km.cluster_centers_[j]; C = float(np.hypot(a, b)); h = float(np.degrees(np.arctan2(b, a)) % 360)
        out.append(dict(L=float(L), C=C, h=h, share=float(sh[j]), tone=str(TN.classify(np.array([L]), np.array([C]))[0])))
    return out


def dh(a, b): d = abs(a - b) % 360; return min(d, 360 - d)


def classify(cols):
    chrom = [c for c in cols if c["C"] >= 8]; cshare = sum(c["share"] for c in chrom)
    if not chrom or cshare < 0.05: return "무채색"
    H = [c["h"] for c in chrom]; maxdh = max([dh(a, b) for i, a in enumerate(H) for b in H[i + 1:]] or [0])
    Ls = [c["L"] for c in chrom]; Cs = [c["C"] for c in chrom]; Lall = [c["L"] for c in cols]
    if len(chrom) >= 2:
        if maxdh <= 15 and np.ptp(Ls) <= 15 and np.ptp(Cs) <= 15: return "까마이외"
        if maxdh <= 45 and np.ptp(Ls) <= 15 and np.ptp(Cs) <= 20: return "포 까마이외"
    if maxdh <= 45 and np.ptp(Lall) >= 25 and (len(chrom) >= 2 or len(cols) >= 2):
        if len(chrom) >= 2: return "톤 온 톤"
    if len(chrom) >= 2 and maxdh >= 60:
        P = [POS[c["tone"]] for c in chrom]
        if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) <= 1 for i, p in enumerate(P) for q in P[i + 1:]): return "톤 인 톤"
        return "보색·대비" if maxdh >= 120 else "중차 색상"
    return "단색 강조"


def describe(im):
    cols = main_colours(im); L = [c["L"] for c in cols]; w = np.array([c["share"] for c in cols])
    Lm = float((np.array(L) * w).sum() / w.sum())
    return dict(scheme=classify(cols), colours=cols, key="고명도" if Lm >= 65 else ("저명도" if Lm < 40 else "중명도"), L_range=float(np.ptp(L)))
