"""Synthetic placement test (formulas doc §29)."""
import json, os, sys, math
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import synth, relation, materials

W, H = 800, 1132
WORDS = ("MODERN ART MUSEUM CONCERT THEATER SPRING FESTIVAL DESIGN EXHIBITION PRINT POSTER CITY HALL OPENING NIGHT "
         "MUSIC WINTER SUMMER GALLERY LECTURE SERIES FILM WEEK MAY JUNE OCTOBER NOVEMBER FRIDAY SATURDAY").split()


def text_block(rng):
    n = int(rng.integers(3, 7)); size = int(rng.integers(28, 49))
    lines = [" ".join(rng.choice(WORDS, int(rng.integers(1, 3)))) for _ in range(n)]
    return lines, size


def draw_picture(im, rng, box, kind, sat):
    x, y, w, h = box
    if kind == "photo":
        im.paste(synth.photo_patch(rng, w, h, sat), (x, y))
    else:
        d = ImageDraw.Draw(im)
        for _ in range(int(rng.integers(4, 8))):
            p = (synth.STRAIGHT + synth.CURVED)[rng.integers(9)]
            s = rng.uniform(0.25, 0.5) * min(w, h)
            cx, cy = rng.uniform(x + s / 2, x + w - s / 2), rng.uniform(y + s / 2, y + h - s / 2)
            synth.draw_shape(d, p, cx, cy, s, rng, synth.colour(rng, sat), (243, 242, 238))


def poster(seed, place):
    rng = np.random.default_rng(seed)
    kind = "photo" if rng.random() < 0.5 else "flat"; sat = int(rng.random() < 0.5)
    frac = rng.uniform(0.30, 0.45)
    lines, size = text_block(rng)
    col = synth.colour(rng, sat) if sat else (20, 20, 20)
    pr = np.random.default_rng(seed + 1)  # picture content identical across placements
    im = Image.new("RGB", (W, H), (243, 242, 238))
    f = ImageFont.truetype(synth.FONT, size)
    while max(f.getbbox(l)[2] for l in lines) > 0.44 * W and size > 14:  # same text size in every placement
        size -= 2; f = ImageFont.truetype(synth.FONT, size)
    meta_size = size
    tw = max(f.getbbox(l)[2] for l in lines); th = int(len(lines) * size * 1.25)
    pw = int(W * 0.48); ph = int(min(H * 0.9, frac * W * H / pw))
    if place == "over":
        pw2, ph2 = int(W * 0.8), int(frac * W * H / (W * 0.8))
        pb = (int((W - pw2) / 2), int((H - ph2) / 2), pw2, ph2)
        tx, ty = int((W - tw) / 2), int((H - th) / 2)
        if kind == "photo": col = (255, 255, 255) if not sat else col
    elif place == "column":
        pb = (40, int((H - ph) / 2), pw, ph)
        tx, ty = W // 2 + 30, int((H - th) / 2)
    else:  # edge
        ph2 = int(frac * W * H / (W * 0.8)); pb = (int(W * 0.1), 60, int(W * 0.8), min(ph2, int(H * 0.8)))
        tx, ty = 40, H - th - 30
    big = Image.new("RGB", (W, H), (243, 242, 238))  # picture rendered once per seed, cropped into the layout box
    draw_picture(big, pr, (0, 0, W, H), kind, sat)
    x, y, w, h = pb
    im.paste(big.crop(((W - w) // 2, (H - h) // 2, (W - w) // 2 + w, (H - h) // 2 + h)), (x, y))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        d.text((tx, ty + i * int(size * 1.25)), l, font=f, fill=col)
    return im, dict(kind=kind, sat=sat, size=meta_size, frac=frac)


ENG = None


def one(args):
    global ENG
    seed, place = args
    if ENG is None:
        from rapidocr_onnxruntime import RapidOCR
        ENG = RapidOCR()
    import text_run
    im, meta = poster(seed, place)
    if seed < 70003:
        im.resize((200, 283)).save(f"samples/rel_{place}_{seed}.png")
    v = relation.measure(ENG, im, text_run.measure)
    v.update(materials.measure(im))
    return dict(seed=seed, place=place, **meta, **v)


if __name__ == "__main__":
    os.makedirs("samples", exist_ok=True)
    jobs = [(70000 + i, p) for i in range(100) for p in ("over", "column", "edge")]
    with Pool(2) as p:
        rows = p.map(one, jobs, chunksize=6)
    json.dump(rows, open("relation_rows.json", "w"))
    print(len(rows))
