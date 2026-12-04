"""gyeol §17: paired synthetic posters that differ in one handle only."""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skimage.color import lch2lab, lab2rgb
W, H = 1000, 1414
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
WORDS = "spring concert modern design city archive lecture series new music open studio museum night festival print".split()
RAW = "/home/claude/momadata/raw_handles"


def lch(L, C, h):
    return tuple(int(round(255 * x)) for x in np.clip(lab2rgb(lch2lab(np.array([[[L, C, np.deg2rad(h)]]])))[0, 0], 0, 1))


def layout(seed):
    r = np.random.default_rng(seed)
    shapes = []
    for _ in range(int(r.integers(2, 5))):
        kind = r.choice(["rect", "circle"]); x, y = r.uniform(0, W * 0.7), r.uniform(0, H * 0.6)
        s = r.uniform(180, 480); shapes.append(dict(kind=str(kind), box=[x, y, x + s * r.uniform(.6, 1.6), y + s], L=r.uniform(35, 70), C=r.uniform(45, 75), dh=r.uniform(-25, 25)))
    head = " ".join(r.choice(WORDS, int(r.integers(2, 4))))
    info = [" ".join(r.choice(WORDS, int(r.integers(2, 5)))) + f" {int(r.integers(1, 30))}.{int(r.integers(1, 12))}" for _ in range(int(r.integers(3, 6)))]
    return dict(shapes=shapes, head=head, info=info, hs=int(r.integers(70, 110)), bgL=r.uniform(85, 94), hatch=[r.uniform(0, W * .5), r.uniform(H * .1, H * .5)], base_h=r.uniform(0, 360))


def draw(lo, case="upper", hue=None, soft=0.0, hatch=False):
    """hue: None (each shape at base_h + dh), or a target centre hue. soft: 0 hard … 1 soft (lighter, less chroma)."""
    bgL = lo["bgL"] + 6 * soft if soft else lo["bgL"]
    if soft < 0: bgL = 22
    im = Image.new("RGB", (W, H), lch(min(bgL, 98), 4, 80)); d = ImageDraw.Draw(im)
    for s in lo["shapes"]:
        h = (hue if hue is not None else lo["base_h"]) + s["dh"]
        L = s["L"] + (25 * soft if soft > 0 else 0); C = s["C"] * (1 - 0.6 * soft if soft > 0 else 1)
        f = lch(min(L, 95), C, h % 360)
        (d.rectangle if s["kind"] == "rect" else d.ellipse)(s["box"], fill=f)
    if hatch:
        x0, y0 = lo["hatch"]; ink = (30, 30, 30)
        for k in range(0, 520, 7): d.line([(x0 + k, y0), (x0 + k - 260, y0 + 520)], fill=ink, width=2)
    tc = (240, 240, 240) if soft < 0 else (20, 20, 20)
    t = (lambda s: s.upper()) if case == "upper" else (lambda s: s.lower())
    fh = ImageFont.truetype(BOLD, lo["hs"]); fi = ImageFont.truetype(REG, 30)
    y = H - 140 - len(lo["info"]) * 46 - lo["hs"] * 1.3
    d.text((60, y), t(lo["head"]), font=fh, fill=tc); y += lo["hs"] * 1.4
    for line in lo["info"]: d.text((60, y), t(line), font=fi, fill=tc); y += 46
    return im


PAIRS = {  # name: (low-side kwargs, high-side kwargs)
    "S1_lower": (dict(case="upper"), dict(case="lower")),
    "S2_warm": (dict(hue=230), dict(hue=40)),
    "S3_soft": (dict(soft=-1), dict(soft=1)),
    "S4_edges": (dict(hatch=False), dict(hatch=True)),
}

if __name__ == "__main__":
    os.makedirs(RAW, exist_ok=True); sample = {}
    for name, (lo_kw, hi_kw) in PAIRS.items():
        sample[name] = []
        for i in range(40):
            lo = layout(77000 + i)
            for side, kw in (("lo", lo_kw), ("hi", hi_kw)):
                pid = f"{name}_{i:02d}_{side}"; draw(lo, **kw).save(f"{RAW}/{pid}.jpg", quality=92)
                sample[name].append(dict(id=pid, artist="synthetic", img=""))
    json.dump(sample, open("handles_sample.json", "w"), indent=0)
    c = Image.new("RGB", (8 * 130, 2 * 185), "white")
    for j, name in enumerate(PAIRS):
        for k, side in enumerate(("lo", "hi")):
            im = Image.open(f"{RAW}/{name}_00_{side}.jpg"); im.thumbnail((125, 177)); c.paste(im, ((2 * j + k) * 130, 0))
            im = Image.open(f"{RAW}/{name}_01_{side}.jpg"); im.thumbnail((125, 177)); c.paste(im, ((2 * j + k) * 130, 185))
    c.save("samples/handles_pairs.png")
