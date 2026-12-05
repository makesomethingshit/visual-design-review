"""trend-clusters §8: trim uniform margins; write trimmed copies for images that lose >2% area."""
import json, os, sys
import numpy as np
from PIL import Image
from skimage.color import rgb2lab
SRC = "/home/claude/momadata/raw_posters2026"; DST = "/home/claude/momadata/raw_posters2026t"


def band(L, axis_len_fn):
    pass


def trim(im):
    s = 600 / max(im.size); sm = im.convert("RGB").resize((max(1, round(im.width * s)), max(1, round(im.height * s))))
    lab = rgb2lab(np.asarray(sm, float) / 255); H, W, _ = lab.shape
    def uniform(line, ref): return (np.sqrt(((line - ref) ** 2).sum(-1)) < 6).mean() >= 0.98
    ref = lab[0, 0]; t = 0
    while t < H // 3 and uniform(lab[t], lab[0, W // 2]): t += 1
    b = H - 1
    while b > H * 2 // 3 and uniform(lab[b], lab[H - 1, W // 2]): b -= 1
    l = 0
    while l < W // 3 and uniform(lab[:, l], lab[H // 2, 0]): l += 1
    r = W - 1
    while r > W * 2 // 3 and uniform(lab[:, r], lab[H // 2, W - 1]): r -= 1
    def edge(line, ref): return (np.sqrt(((line - ref) ** 2).sum(-1)) >= 6).mean() >= 0.6
    # keep a cut only where the band ends at a sharp boundary across most of the line (poster edge, not design whitespace)
    if t and not edge(lab[t], lab[0, W // 2]): t = 0
    if b < H - 1 and not edge(lab[b], lab[H - 1, W // 2]): b = H - 1
    if l and not edge(lab[:, l], lab[H // 2, 0]): l = 0
    if r < W - 1 and not edge(lab[:, r], lab[H // 2, W - 1]): r = W - 1
    frac = 1 - ((b - t + 1) * (r - l + 1)) / (H * W)
    box = (int(l / s), int(t / s), int((r + 1) / s), int((b + 1) / s))
    return frac, box


if __name__ == "__main__":
    os.makedirs(DST, exist_ok=True); out = {}
    for f in sorted(os.listdir(SRC)):
        im = Image.open(f"{SRC}/{f}"); frac, box = trim(im)
        out[f[:-4]] = round(frac, 3)
        if frac > 0.02: im.convert("RGB").crop(box).save(f"{DST}/{f}", quality=92)
    json.dump(out, open("posters2026_trim.json", "w"), indent=0)
    big = {k: v for k, v in out.items() if v > 0.02}
    print("trimmed", len(big), "median frac", np.median(list(big.values())) if big else 0)
    json.dump({"all": [dict(id=k, artist="x", img="") for k in big]}, open("posters2026t_sample.json", "w"))
