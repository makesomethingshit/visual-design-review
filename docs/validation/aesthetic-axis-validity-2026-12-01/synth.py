"""Synthetic posters for axis validity: one design variable changed at a time.

Each base poster is drawn from a seed (title, body blocks, shapes, a textured
image block on a column grid). An intervention changes one variable over five
levels; every level is rendered with Pillow and measured with measure_render.
A valid axis moves with its own variable and stays put under the others."""
import json, math, random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "visual-design-drafting/scripts"))
import measure_render as mr

FONTS = Path("/usr/share/fonts/truetype/dejavu")
SANS = {"light": FONTS / "DejaVuSans-ExtraLight.ttf", "book": FONTS / "DejaVuSans.ttf", "bold": FONTS / "DejaVuSans-Bold.ttf"}
SERIF = FONTS / "DejaVuSerif.ttf"
W, H = 500, 700
WORDS = "form grid space light type sound city print press motion signal field frame order index season concert museum archive".split()
PALETTES = [((20, 20, 20), (215, 40, 30)), ((20, 20, 20), (30, 80, 200)), ((30, 30, 30), (240, 180, 20)), ((10, 60, 60), (230, 90, 40))]


def base(seed):
    rnd = random.Random(seed)
    ink, accent = rnd.choice(PALETTES)
    cols = [40, 40 + (W - 80) / 3, 40 + 2 * (W - 80) / 3]
    els = []
    y = 50
    title = " ".join(rnd.sample(WORDS, rnd.choice([1, 2])))
    els.append({"kind": "text", "role": "title", "x": cols[0], "y": y, "size": 54, "text": title, "fill": ink})
    y += 110
    for k in range(rnd.randint(2, 3)):
        w = rnd.choice([1, 2]) * (W - 80) / 3 - 12
        h = rnd.randint(70, 150)
        c = rnd.choice(cols[: 3 - (1 if w > 200 else 0)])
        kind = rnd.choice(["shape", "shape", "image"])
        els.append({"kind": kind, "role": f"{kind}-{k}", "x": c, "y": y, "w": w, "h": h, "radius": 0, "fill": accent if kind == "shape" else None})
        y += h + 24
    for k in range(rnd.randint(3, 4)):
        c = rnd.choice(cols)
        lines = [" ".join(rnd.sample(WORDS, 2)) for _ in range(rnd.randint(1, 3))]
        els.append({"kind": "text", "role": f"body-{k}", "x": c, "y": y, "size": 13, "text": "\n".join(lines), "fill": ink})
        y += 22 * len(lines) + 16
        if y > H - 90:
            break
    return {"seed": seed, "els": els, "font": "book", "family": "sans", "ground": (255, 255, 255)}


def font_path(p):
    return SERIF if p["family"] == "serif" else SANS[p["font"]]


def render(p, png):
    img = Image.new("RGB", (W, H), p["ground"])
    d = ImageDraw.Draw(img)
    rnd = random.Random(p["seed"] * 7 + 1)
    out = []
    for i, e in enumerate(p["els"]):
        if e["kind"] == "text":
            f = ImageFont.truetype(str(font_path(p)), max(4, round(e["size"])))
            box = d.multiline_textbbox((e["x"], e["y"]), e["text"], font=f, spacing=round(e["size"] * 0.4))
            d.multiline_text((e["x"], e["y"]), e["text"], font=f, fill=e["fill"], spacing=round(e["size"] * 0.4))
            out.append({"id": f"e{i}", "kind": "text", "role": e["role"], "x": box[0], "y": box[1],
                        "w": max(1, box[2] - box[0]), "h": max(1, box[3] - box[1]), "font_size": e["size"],
                        "font_file": str(font_path(p)), "chars": len(e["text"].replace("\n", "").replace(" ", ""))})
        else:
            x0, y0, x1, y1 = e["x"], e["y"], e["x"] + e["w"], e["y"] + e["h"]
            r = e.get("radius", 0)
            if e["kind"] == "shape":
                d.rounded_rectangle([x0, y0, x1 - 1, y1 - 1], radius=r, fill=e["fill"])
            else:
                patch = Image.new("RGB", (max(1, round(e["w"])), max(1, round(e["h"]))))
                patch.putdata([(v, v, min(255, v + 20)) for v in (rnd.randrange(70, 190) for _ in range(patch.width * patch.height))])
                mask = Image.new("L", patch.size, 0)
                ImageDraw.Draw(mask).rounded_rectangle([0, 0, patch.width - 1, patch.height - 1], radius=r, fill=255)
                img.paste(patch, (round(x0), round(y0)), mask)
            out.append({"id": f"e{i}", "kind": e["kind"], "role": e["role"], "x": x0, "y": y0, "w": e["w"], "h": e["h"], "radius": r})
    img.save(png)
    return {"canvas": {"width": W, "height": H, "unit": "px", "paper": "#ffffff"}, "elements": out}


def bounds(p):
    xs, ys = [], []
    for e in p["els"]:
        w = e.get("w") or (len(max(e["text"].split("\n"), key=len)) * e["size"] * 0.6)
        h = e.get("h") or (e["size"] * 1.4 * (e["text"].count("\n") + 1))
        xs += [e["x"], e["x"] + w]; ys += [e["y"], e["y"] + h]
    return min(xs), min(ys), max(xs), max(ys)


def scale_about(p, k, cx, cy):
    for e in p["els"]:
        e["x"] = cx + (e["x"] - cx) * k; e["y"] = cy + (e["y"] - cy) * k
        if "w" in e: e["w"] *= k; e["h"] *= k
        if "size" in e: e["size"] *= k


# interventions: name -> (target coordinate, expected sign, function(p, t) with t = 0..4)
def iv_margin(p, t):
    x0, y0, x1, y1 = bounds(p); scale_about(p, 1 - 0.12 * t, (x0 + x1) / 2, (y0 + y1) / 2)

def iv_symmetry(p, t):
    a = t / 4
    for e in p["els"]:
        x0, _, x1, _ = bounds({"els": [e]}); w = x1 - x0
        e["x"] = (1 - a) * e["x"] + a * (W - w) / 2

def iv_offset(p, t):
    x0, y0, x1, y1 = bounds(p); scale_about(p, 0.6, (x0 + x1) / 2, (y0 + y1) / 2)
    x0, y0, x1, y1 = bounds(p)
    dx = (W / 2 - (x0 + x1) / 2) + t * 0.25 * (W - 20 - x1 + (W / 2 - (x0 + x1) / 2)) / 1.0
    dx = (W / 2 - (x0 + x1) / 2) + (t / 4) * ((W - 20 - x1) - (W / 2 - (x0 + x1) / 2))
    dy = (H / 2 - (y0 + y1) / 2) + (t / 4) * ((H - 20 - y1) - (H / 2 - (y0 + y1) / 2))
    for e in p["els"]: e["x"] += dx; e["y"] += dy

def iv_hierarchy(p, t):
    x0, y0, x1, y1 = bounds(p); scale_about(p, 0.8, (x0 + x1) / 2, (y0 + y1) / 2)
    for e in p["els"]:
        if e["role"] == "title": e["size"] = 13 * 0.8 * (1 + 0.9 * t)

def iv_alignment(p, t):
    rnd = random.Random(p["seed"] * 31)
    for e in p["els"]: e["x"] += rnd.uniform(-1, 1) * t * 0.03 * W

def iv_module(p, t):
    rnd = random.Random(p["seed"] * 17)
    for k, e in enumerate(p["els"]):
        if e["role"].startswith("body"): e["size"] *= 1 + 0.12 * t * (k % 3 - 1)
        if e["kind"] != "text": e["w"] *= 1 + 0.15 * t * rnd.uniform(-1, 1)

def iv_curvature(p, t):
    for e in p["els"]:
        if e["kind"] != "text": e["radius"] = (t / 4) * min(e["w"], e["h"]) / 2

def iv_weight(p, t):
    p["font"] = ["light", "light", "book", "bold", "bold"][t]

def iv_contrast(p, t):
    p["family"] = "serif" if t >= 2 else "sans"

def iv_fill(p, t):
    x0, y0, x1, y1 = bounds(p)
    for k in range(t):
        p["els"].insert(0, {"kind": "shape", "role": f"field-{k}", "x": 0, "y": H - (k + 1) * H * 0.12, "w": W, "h": H * 0.12, "radius": 0, "fill": (235, 225, 90) if k % 2 == 0 else (120, 190, 230)})

IV = {"margin": ("u1_density", -1, iv_margin), "symmetry": ("u2_asymmetry", -1, iv_symmetry),
      "offset": ("u2b_offset", 1, iv_offset), "hierarchy": ("u3_hierarchy", 1, iv_hierarchy),
      "alignment": ("u4_alignment", -1, iv_alignment), "module": ("u5_module", -1, iv_module),
      "curvature": ("u6_curvature", 1, iv_curvature), "weight": ("u7a_weight", 1, iv_weight),
      "contrast": ("u7b_contrast", 1, iv_contrast), "fill": ("u8_fill", 1, iv_fill)}
