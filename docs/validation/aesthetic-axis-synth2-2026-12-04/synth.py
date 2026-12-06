"""Synthetic posters with a known target and switchable confounds (formulas doc §21.4)."""
import math, colorsys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 800, 1132
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
LETTERS = "ABCDEFGHJKLMNPRSTUVWXYZ0123456789"


def colour(rng, sat):
    if sat:
        r, g, b = colorsys.hsv_to_rgb(rng.random(), 0.8, 0.85)
    else:
        v = rng.uniform(0.1, 0.4)
        r = g = b = v
    return tuple(int(255 * x) for x in (r, g, b))


def rot(pts, ang, c):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(c[0] + (x - c[0]) * ca - (y - c[1]) * sa, c[1] + (x - c[0]) * sa + (y - c[1]) * ca) for x, y in pts]


def poly_circle(cx, cy, rx, ry, n=180, f=None):
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        r = 1 + (f(t) if f else 0)
        out.append((cx + rx * r * math.cos(t), cy + ry * r * math.sin(t)))
    return out


# --- primitives: return (polygon list, hole polygon or None) centred at (cx, cy) with size s ---
def p_rect(cx, cy, s, rng, asp=None):
    a = asp or rng.uniform(0.5, 2)
    w, h = s * math.sqrt(a), s / math.sqrt(a)
    return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)], None

def p_square(cx, cy, s, rng): return p_rect(cx, cy, s, rng, 1.0)
def p_tri(cx, cy, s, rng): return [(cx, cy - s / 2), (cx + s / 2, cy + s / 2), (cx - s / 2, cy + s / 2)], None
def p_bar(cx, cy, s, rng): return p_rect(cx, cy, s * 0.8, rng, 6.0)
def p_L(cx, cy, s, rng):
    t = s * 0.3; x0, y0 = cx - s / 2, cy - s / 2
    return [(x0, y0), (x0 + t, y0), (x0 + t, y0 + s - t), (x0 + s, y0 + s - t), (x0 + s, y0 + s), (x0, y0 + s)], None
def p_diamond(cx, cy, s, rng): return [(cx, cy - s / 2), (cx + s / 2, cy), (cx, cy + s / 2), (cx - s / 2, cy)], None
def p_cross(cx, cy, s, rng):
    t = s * 0.15
    return [(cx - t, cy - s / 2), (cx + t, cy - s / 2), (cx + t, cy - t), (cx + s / 2, cy - t), (cx + s / 2, cy + t), (cx + t, cy + t),
            (cx + t, cy + s / 2), (cx - t, cy + s / 2), (cx - t, cy + t), (cx - s / 2, cy + t), (cx - s / 2, cy - t), (cx - t, cy - t)], None
def p_circle(cx, cy, s, rng): return poly_circle(cx, cy, s / 2, s / 2), None
def p_ellipse(cx, cy, s, rng):
    a = rng.uniform(1.4, 2.2)
    return poly_circle(cx, cy, s / 2 * math.sqrt(a), s / 2 / math.sqrt(a)), None
def p_stadium(cx, cy, s, rng):
    w, h = s * 1.6, s * 0.45; r = h / 2; pts = []
    for i in range(60): t = -math.pi / 2 + math.pi * i / 59; pts.append((cx + w / 2 - r + r * math.cos(t), cy + r * math.sin(t)))
    for i in range(60): t = math.pi / 2 + math.pi * i / 59; pts.append((cx - w / 2 + r + r * math.cos(t), cy + r * math.sin(t)))
    return pts, None
def p_arc(cx, cy, s, rng):
    R, r = s / 2, s / 2 * 0.6; a0 = rng.uniform(0, 2 * math.pi); span = rng.uniform(math.pi * 0.8, math.pi * 1.5)
    out = [(cx + R * math.cos(a0 + span * i / 89), cy + R * math.sin(a0 + span * i / 89)) for i in range(90)]
    out += [(cx + r * math.cos(a0 + span * (89 - i) / 89), cy + r * math.sin(a0 + span * (89 - i) / 89)) for i in range(90)]
    return out, None
def p_blob(cx, cy, s, rng):
    ph = rng.uniform(0, 2 * math.pi, 3); am = rng.uniform(0.08, 0.18, 3)
    return poly_circle(cx, cy, s / 2, s / 2, 180, lambda t: sum(am[j] * math.sin((j + 2) * t + ph[j]) for j in range(3))), None
def p_ring(cx, cy, s, rng): return poly_circle(cx, cy, s / 2, s / 2), poly_circle(cx, cy, s / 4, s / 4)
def p_semi(cx, cy, s, rng):
    return [(cx + s / 2 * math.cos(math.pi + math.pi * i / 89), cy + s / 4 + s / 2 * math.sin(math.pi + math.pi * i / 89)) for i in range(90)], None

STRAIGHT = [p_rect, p_tri, p_bar, p_L]
CURVED = [p_circle, p_ellipse, p_stadium, p_arc, p_blob]
MODULE_POOL = [p_circle, p_square, p_tri, p_bar, p_ring, p_L, p_semi, p_cross, p_stadium, p_diamond]


def photo_patch(rng, w, h, sat):
    acc = np.zeros((h, w))
    for sc in (4, 8, 16, 32, 64):
        g = rng.random((max(2, h // sc), max(2, w // sc)))
        acc += np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255 / sc ** 0.3
    acc = (acc - acc.min()) / (acc.max() - acc.min() + 1e-9)
    acc = 0.15 + 0.7 * acc + 0.15 * np.linspace(0, 1, h)[:, None]
    acc = np.clip(acc, 0, 1)
    if sat:
        tint = np.array(colorsys.hsv_to_rgb(rng.random(), 0.5, 1.0))
        rgb = acc[..., None] * tint
    else:
        rgb = np.repeat(acc[..., None], 3, 2)
    return Image.fromarray((rgb * 255).astype(np.uint8))


STRICT = False  # §23: no touching shapes, text only in free space


def place(rng, n, smin, smax, boxes_out):
    pos = []
    for _ in range(n):
        for _try in range(400 if STRICT else 60):
            s = rng.uniform(smin, smax)
            cx, cy = rng.uniform(s, W - s), rng.uniform(s, H - s)
            if STRICT:
                r = s * 1.0 + 8  # bar is 1.96 s long at most -> half 0.98 s
                if all(abs(cx - x) > r + t * 1.0 or abs(cy - y) > r + t * 1.0 for x, y, t in filter(None, pos)):
                    break
            elif all(math.hypot(cx - x, cy - y) > (s + t) * 0.75 for x, y, t in pos):
                break
        else:
            if STRICT:
                pos.append(None)  # could not place without touching: drop this shape
                continue
        pos.append((cx, cy, s))
    return pos


def draw_shape(d, prim, cx, cy, s, rng, fill, bg, outline_w=0, angle=0.0, tone=None):
    pts, hole = prim(cx, cy, s, rng)
    if angle:
        pts = rot(pts, angle, (cx, cy))
        hole = rot(hole, angle, (cx, cy)) if hole else None
    if outline_w:
        d.polygon(pts, outline=fill, width=outline_w)
        if hole: d.polygon(hole, outline=fill, width=outline_w)
    elif tone is not None:
        im, sat = tone
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, y0 = int(min(xs)), int(min(ys)); w, h = int(max(xs)) - x0 + 2, int(max(ys)) - y0 + 2
        mask = Image.new("L", im.size, 0); md = ImageDraw.Draw(mask); md.polygon(pts, fill=255)
        if hole: md.polygon(hole, fill=0)
        tex = Image.new("RGB", im.size); tex.paste(photo_patch(rng, w, h, sat), (x0, y0))
        im.paste(tex, (0, 0), mask)
    else:
        d.polygon(pts, fill=fill)
        if hole: d.polygon(hole, fill=bg)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))


def add_text(d, rng, sat, n, boxes):
    f = ImageFont.truetype(FONT, 20)
    col = colour(rng, sat)
    shapes = [b["box"] for b in boxes if b["kind"] == "shape"]
    for _ in range(n):
        for _try in range(200):
            x, y = rng.uniform(10, W - 30), rng.uniform(10, H - 30)
            if not STRICT or all(x + 14 + 12 < bx or x - 12 > bx + bw or y + 20 + 12 < by or y - 12 > by + bh for bx, by, bw, bh in shapes):
                break
        d.text((x, y), LETTERS[rng.integers(len(LETTERS))], font=f, fill=col)
        boxes.append(dict(kind="text", size=20, box=(x, y, 14, 20)))


def poster(kind, rng, target, conf):
    bg = (243, 242, 238)
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    boxes = []
    if conf.get("photo"):
        pw, ph = int(W * rng.uniform(0.5, 0.7)), int(H * rng.uniform(0.45, 0.6))
        px, py = int(rng.uniform(0, W - pw)), int(rng.uniform(0, H - ph))
        im.paste(photo_patch(rng, pw, ph, conf.get("sat")), (px, py))
        boxes.append(dict(kind="image", box=(px, py, pw, ph)))
    if kind == "curve":
        n = int(rng.integers(6, 11)); nc = round(target * n)
        prims = [CURVED[rng.integers(5)] for _ in range(nc)] + [STRAIGHT[rng.integers(4)] for _ in range(n - nc)]
        for (cx, cy, s), p in zip(place(rng, n, 80, 220, boxes), prims):
            ang = rng.uniform(math.radians(15), math.radians(75)) if (conf.get("rot") and p in STRAIGHT) else 0
            b = draw_shape(d, p, cx, cy, s, rng, colour(rng, conf.get("sat")), bg, angle=ang,
                           tone=(im, conf.get("sat")) if conf.get("tone") else None)
            boxes.append(dict(kind="shape", box=b))
    elif kind == "module":
        n = int(rng.integers(8, 13)); k = int(target)
        types = list(rng.permutation(len(MODULE_POOL))[:k])
        prims = [MODULE_POOL[types[i % k]] for i in range(n)]
        base_s = rng.uniform(90, 140)
        lo, hi = (base_s * 0.5, base_s * 2) if conf.get("sizevar") else (base_s, base_s * 1.0001)
        for ps, p in zip(place(rng, n, lo, hi, boxes), prims):
            if ps is None:
                continue
            cx, cy, s = ps
            b = draw_shape(d, p, cx, cy, s, rng, colour(rng, conf.get("sat")), bg)
            boxes.append(dict(kind="shape", box=b, type=p.__name__))
    elif kind == "fill":
        n = 12 if conf.get("many") else 4; no = round(target * n)
        for i, (cx, cy, s) in enumerate(place(rng, n, 90, 220, boxes)):
            p = (STRAIGHT + CURVED)[rng.integers(9)]
            b = draw_shape(d, p, cx, cy, s, rng, colour(rng, conf.get("sat")), bg, outline_w=int(rng.integers(4, 9)) if i < no else 0)
            boxes.append(dict(kind="shape", box=b))
    if conf.get("text"):
        add_text(d, rng, conf.get("sat"), int(rng.integers(20, 61)), boxes)
    return im, boxes


def u5_boxes(boxes):
    """Box-based module coordinate (u5 / M_a): widths of non-text items, text sizes, vertical gaps; 5% / 1% clusters."""
    def uni(vals, tol, rel=True):
        if len(vals) < 3: return None
        vals = sorted(vals); k = 1; ref = vals[0]
        for v in vals[1:]:
            if (v - ref) > (tol * ref if rel else tol): k += 1; ref = v
        return 1 - (k - 1) / (len(vals) - 1)
    parts = [uni([b["size"] for b in boxes if b["kind"] == "text"], 0.05),
             uni([b["box"][2] for b in boxes if b["kind"] != "text"], 0.05)]
    ys = sorted(boxes, key=lambda b: b["box"][1])
    gaps = [ys[i + 1]["box"][1] - (ys[i]["box"][1] + ys[i]["box"][3]) for i in range(len(ys) - 1)]
    parts.append(uni([g for g in gaps if g > 0], 0.01 * H, rel=False))
    parts = [p for p in parts if p is not None]
    return sum(parts) / len(parts) if parts else None
