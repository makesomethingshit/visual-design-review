"""Measure a rendered draft's layout (layout.json) on the computed axes.

Two layers come out. `raw` holds measures close to the published ones
(density, margin, balance, symmetry, alignment, scale contrast, spacing).
`u` holds this repository's coordinates for the architecture's form axes
(u1..u8, with u2 and u7 split), each oriented so that the low end is the
left pole of the axis. Formulas are in references/aesthetic-coordinates.md.

Input is the box layout of one draft: the canvas and every element that a
person would point at (title, body, image, logo ...), each as an axis-aligned
box in one unit. `extract_layout.js` writes this from an HTML draft; any other
tool may write the same shape (see references/contracts/aesthetic-target.md).

Output is facts, not a grade: seven axis values with their inputs, plus the
facts the hard predicates need (overlaps, boxes outside the canvas, text sizes
in pt when the physical size is known). Nothing here says a value is good.
Formulas and sources are in references/aesthetic-axes.md; keep the two in step.

Exit 0 when measures are written, 2 when the layout cannot be read (BLOCKED).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

RAW = ("density", "margin", "balance", "symmetry", "alignment", "scale_contrast", "spacing")
COORDS = ("u1_density", "u2_asymmetry", "u2b_offset", "u3_hierarchy", "u4_alignment",
          "u5_module", "u6_curvature", "u7a_weight", "u7b_contrast", "u8_fill")
AXES = COORDS  # the names a 15-aesthetic.json target may use
GROUND_BAND = (0.02, 0.04)  # form: ground is sampled this far inset from the edges (share of the short side)
PAPER_TOL = 24        # u8: a pixel is not paper when a channel differs by more than this (0-255)
COLOR_SHARE = 0.005   # colour count: a merged colour counts when it covers at least 0.5%
COLOR_MERGE = 48      # colour count: quantised colours this close (per channel) are one colour
GLYPH_SIZE = 400      # u7: render size of the probe glyph in pixels
KINDS = ("text", "image", "shape")
PT_PER_MM = 72 / 25.4
ROUND = 4


class LayoutError(ValueError):
    pass


def _num(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise LayoutError(f"{label} must be a finite number")
    return float(value)


def load_layout(data: dict) -> dict:
    """Validate and normalise a layout dict. Raises LayoutError."""
    if not isinstance(data, dict):
        raise LayoutError("layout must be a JSON object")
    canvas = data.get("canvas")
    if not isinstance(canvas, dict):
        raise LayoutError("layout.canvas is missing")
    width = _num(canvas.get("width"), "canvas.width")
    height = _num(canvas.get("height"), "canvas.height")
    if width <= 0 or height <= 0:
        raise LayoutError("canvas width and height must be positive")
    unit = canvas.get("unit")
    if not isinstance(unit, str) or not unit:
        raise LayoutError("canvas.unit is missing")
    physical = canvas.get("physical_width_mm")
    if physical is not None:
        physical = _num(physical, "canvas.physical_width_mm")
        if physical <= 0:
            raise LayoutError("canvas.physical_width_mm must be positive")
    elements = data.get("elements")
    if not isinstance(elements, list) or not elements:
        raise LayoutError("layout.elements must be a non-empty list")
    seen = set()
    out = []
    for index, raw in enumerate(elements):
        label = f"elements[{index}]"
        if not isinstance(raw, dict):
            raise LayoutError(f"{label} must be an object")
        ident = raw.get("id")
        if not isinstance(ident, str) or not ident:
            raise LayoutError(f"{label}.id is missing")
        if ident in seen:
            raise LayoutError(f"duplicate element id {ident}")
        seen.add(ident)
        kind = raw.get("kind")
        if kind not in KINDS:
            raise LayoutError(f"{ident}: kind must be one of {', '.join(KINDS)}")
        role = raw.get("role")
        if not isinstance(role, str) or not role:
            raise LayoutError(f"{ident}: role is missing")
        x, y = _num(raw.get("x"), f"{ident}.x"), _num(raw.get("y"), f"{ident}.y")
        w, h = _num(raw.get("w"), f"{ident}.w"), _num(raw.get("h"), f"{ident}.h")
        if w <= 0 or h <= 0:
            raise LayoutError(f"{ident}: w and h must be positive")
        item = {"id": ident, "kind": kind, "role": role, "x": x, "y": y, "w": w, "h": h}
        ink = raw.get("ink", 1.0)
        item["ink"] = _num(ink, f"{ident}.ink")
        if not 0 <= item["ink"] <= 1:
            raise LayoutError(f"{ident}: ink must be between 0 and 1")
        if kind == "text":
            size = _num(raw.get("font_size"), f"{ident}.font_size")
            if size <= 0:
                raise LayoutError(f"{ident}: font_size must be positive")
            item["font_size"] = size
            min_size = _num(raw.get("min_font_size", size), f"{ident}.min_font_size")
            if min_size <= 0:
                raise LayoutError(f"{ident}: min_font_size must be positive")
            item["min_font_size"] = min_size
            font_file = raw.get("font_file")
            if font_file is not None and (not isinstance(font_file, str) or not font_file):
                raise LayoutError(f"{ident}: font_file must be a path")
            item["font_file"] = font_file
            if "chars" in raw:
                chars = raw["chars"]
                if isinstance(chars, bool) or not isinstance(chars, int) or chars < 1:
                    raise LayoutError(f"{ident}: chars must be a positive integer")
                item["chars"] = chars
        if "radius" in raw:
            item["radius"] = _num(raw["radius"], f"{ident}.radius")
            if item["radius"] < 0:
                raise LayoutError(f"{ident}: radius must not be negative")
        out.append(item)
    paper = canvas.get("paper", "#ffffff")
    if not isinstance(paper, str) or len(paper) != 7 or paper[0] != "#":
        raise LayoutError("canvas.paper must be a #rrggbb colour")
    try:
        paper_rgb = tuple(int(paper[i:i + 2], 16) for i in (1, 3, 5))
    except ValueError:
        raise LayoutError("canvas.paper must be a #rrggbb colour") from None
    return {"width": width, "height": height, "unit": unit,
            "physical_width_mm": physical, "paper": paper_rgb, "elements": out}


def _union_area(boxes):
    """Exact area of a union of axis-aligned boxes (coordinate compression)."""
    if not boxes:
        return 0.0
    xs = sorted({v for b in boxes for v in (b[0], b[2])})
    total = 0.0
    for left, right in zip(xs, xs[1:]):
        spans = sorted((b[1], b[3]) for b in boxes if b[0] <= left and b[2] >= right)
        covered, end = 0.0, -math.inf
        for top, bottom in spans:
            if bottom <= end:
                continue
            covered += bottom - max(top, end)
            end = bottom
        total += covered * (right - left)
    return total


def _clip(e, width, height):
    left, top = max(e["x"], 0.0), max(e["y"], 0.0)
    right, bottom = min(e["x"] + e["w"], width), min(e["y"] + e["h"], height)
    if right <= left or bottom <= top:
        return None
    return (left, top, right, bottom)


def _cluster(values, tol):
    """Group sorted values whose neighbours are within tol; return group count."""
    groups = 0
    last = None
    for v in sorted(values):
        if last is None or v - last > tol:
            groups += 1
        last = v
    return groups


def _r(value):
    return None if value is None else round(value, ROUND)


def _groups(values, relative=None, absolute=None):
    """Cluster sorted values; a new group starts when a value is beyond the
    tolerance from the first value of the current group (no chaining)."""
    groups = []
    for v in sorted(values):
        if groups:
            start = groups[-1][0]
            near = (v <= start * (1 + relative)) if relative is not None else (v - start <= absolute)
            if near:
                groups[-1].append(v)
                continue
        groups.append([v])
    return groups


def _validate_tolerance(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) \
            or not math.isfinite(value) or value < 0:
        raise LayoutError(f"{label} must be a finite, non-negative number")
    return float(value)


ALIGN_SCALE = 0.05    # u4: an edge this far (share of width) from its nearest partner counts as unaligned
MATERIAL_SIZE = 400   # material: colour and texture are measured at this long side
HUE_SAT, HUE_VAL, HUE_SHARE = 0.25, 0.2, 0.02  # hue families: S >= .25, V >= .2, a 30-degree bin with >= 2%
EDGE_STEP = 48        # edge density: Sobel magnitude / 4 above this (0-255)
MIN_FIGURE_SHARE = 0.01  # texture: fewer figure-interior pixels than this means flat (0)
MIN_STROKE_PX = 16    # stroke: text boxes set smaller than this (image px) are skipped
MIN_MODULE_ITEMS = 3  # u5: a part with fewer items says nothing about a module


def _unity(count, n):
    """1 when everything shares one value, 0 when every item has its own."""
    return None if n < MIN_MODULE_ITEMS else 1 - (count - 1) / (n - 1)


def _alignment_lines(elements, tol):
    """Fewest vertical lines that touch every element's left, centre or right
    edge within tol. Greedy set cover with a fixed tie-break, so the count is
    deterministic; it can exceed the true minimum on contrived inputs."""
    edges = {e["id"]: (e["x"], e["x"] + e["w"] / 2, e["x"] + e["w"]) for e in elements}
    candidates = sorted({v for vals in edges.values() for v in vals})
    uncovered = set(edges)
    lines = []
    while uncovered:
        best, best_cover = None, set()
        for v in candidates:
            cover = {i for i in uncovered if any(abs(x - v) <= tol for x in edges[i])}
            if len(cover) > len(best_cover):
                best, best_cover = v, cover
        lines.append(best)
        uncovered -= best_cover
    return sorted(lines)


_GLYPH_CACHE: dict = {}


def glyph_metrics(font_file: str, glyph: str = "o"):
    """Stroke weight and contrast of one glyph, from its rendered mask.

    thick = ink run from the left edge along the middle row (the side stroke),
    thin  = ink run from the top edge along the middle column (the top stroke),
    weight = thick / glyph ink height, contrast = 1 - thin / thick.
    Returns (weight, contrast) or raises OSError/ImportError."""
    key = (font_file, glyph)
    if key in _GLYPH_CACHE:
        return _GLYPH_CACHE[key]
    from PIL import ImageFont  # optional dependency
    font = ImageFont.truetype(font_file, GLYPH_SIZE)
    mask = font.getmask(glyph, mode="L")
    w, h = mask.size
    ink = [[mask.getpixel((x, y)) >= 128 for x in range(w)] for y in range(h)]
    rows = [y for y in range(h) if any(ink[y])]
    cols = [x for x in range(w) if any(ink[y][x] for y in range(h))]
    if not rows or not cols:
        raise OSError(f"{font_file}: glyph {glyph!r} has no ink")
    top, bottom, left, right = rows[0], rows[-1], cols[0], cols[-1]

    def first_run(cells):
        i = 0
        while i < len(cells) and not cells[i]:
            i += 1
        j = i
        while j < len(cells) and cells[j]:
            j += 1
        return j - i

    mid_y, mid_x = (top + bottom) // 2, (left + right) // 2
    thick = first_run(ink[mid_y][left:right + 1])
    thin = first_run([ink[y][mid_x] for y in range(top, bottom + 1)])
    if thick == 0:
        raise OSError(f"{font_file}: glyph {glyph!r} has no side stroke at mid height")
    result = (thick / (bottom - top + 1), 1 - thin / thick)
    _GLYPH_CACHE[key] = result
    return result


def pixel_measures(image_path, layout):
    """Pixel measures from the rendered image. Raises on failure.

    Returns a dict: fill (u8), colours, size, and the pixel form measures
    density, symmetry and offset (see pixel_form)."""
    from PIL import Image  # optional dependency
    paper = layout["paper"]
    with Image.open(image_path) as img:
        rgba = img.convert("RGBA")
        background = Image.new("RGBA", rgba.size, (*paper, 255))
        background.alpha_composite(rgba)
        img = background.convert("RGB")
        full = img.copy()
        scale = 600 / max(img.size)
        if scale < 1:
            img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))),
                             Image.NEAREST)
        iw, ih = img.size
        flat = getattr(img, "get_flattened_data", None)
        pixels = list(flat() if flat else img.getdata())
    width, height = layout["width"], layout["height"]
    if abs(iw / ih - width / height) > 0.02 * (width / height):
        raise ValueError(f"image aspect {iw}x{ih} does not match the canvas {width}x{height}")
    sx, sy = iw / width, ih / height
    text = [(e["x"] * sx, e["y"] * sy, (e["x"] + e["w"]) * sx, (e["y"] + e["h"]) * sy)
            for e in layout["elements"] if e["kind"] == "text"]
    ground = ground_colour(pixels, iw, ih)
    outside = filled = 0
    counts: dict = {}
    ink = []  # per pixel: contrast to the ground (0-1) where the pixel is not ground, else 0
    for i, (r, g, b) in enumerate(pixels):
        x, y = i % iw + 0.5, i // iw + 0.5
        key = (r >> 4, g >> 4, b >> 4)
        counts[key] = counts.get(key, 0) + 1
        diff = max(abs(r - paper[0]), abs(g - paper[1]), abs(b - paper[2]))
        gdiff = max(abs(r - ground[0]), abs(g - ground[1]), abs(b - ground[2]))
        ink.append(gdiff / 255 if gdiff > PAPER_TOL else 0.0)
        if any(t[0] <= x < t[2] and t[1] <= y < t[3] for t in text):
            continue
        outside += 1
        if diff > PAPER_TOL:
            filled += 1
    total = iw * ih
    # merge quantised colours that differ by at most COLOR_MERGE per channel
    # (most frequent first), so scan noise and gradients do not split a colour
    colours = sum(1 for _, c, _ in _merge_keys(counts) if c / total >= COLOR_SHARE)
    result = {"fill": (filled / outside if outside else None), "colours": colours, "size": (iw, ih),
              "ground": "#%02x%02x%02x" % tuple(round(v) for v in ground)}
    result.update(pixel_form(ink, iw, ih))
    result["material"] = pixel_material(full, layout, ground)
    return result


def _merge_keys(counts):
    """Greedy merge of 4-bit quantised colours (most frequent first) within
    COLOR_MERGE per channel. Returns [[centre, count, keys], ...] by count."""
    merged = []
    for key, count in sorted(counts.items(), key=lambda kv: -kv[1]):
        centre = tuple(v * 16 + 8 for v in key)
        for group in merged:
            if max(abs(a - b) for a, b in zip(group[0], centre)) <= COLOR_MERGE:
                group[1] += count
                group[2].add(key)
                break
        else:
            merged.append([centre, count, {key}])
    return sorted(merged, key=lambda g: -g[1])


def ground_colour(pixels, iw, ih):
    """The colour form is measured against: the mean colour of the largest
    merged colour cluster in the band GROUND_BAND inset from the edges.

    Paper (u8) is the printing stock; the ground is whatever covers the
    edges, so a full-bleed field is ground, not ink."""
    m = min(iw, ih)
    i0, i1 = round(GROUND_BAND[0] * m), max(round(GROUND_BAND[1] * m), round(GROUND_BAND[0] * m) + 1)
    band = []
    for i, px in enumerate(pixels):
        x, y = i % iw, i // iw
        if i0 <= min(x, y, iw - 1 - x, ih - 1 - y) < i1:
            band.append(px)
    if not band:
        band = pixels
    counts: dict = {}
    for r, g, b in band:
        key = (r >> 4, g >> 4, b >> 4)
        counts[key] = counts.get(key, 0) + 1
    keys = _merge_keys(counts)[0][2]
    chosen = [px for px in band if (px[0] >> 4, px[1] >> 4, px[2] >> 4) in keys]
    return tuple(sum(c[j] for c in chosen) / len(chosen) for j in range(3))


def pixel_form(ink, iw, ih):
    """Density, left-right symmetry and weight offset of the non-ground pixels.

    ink is a row-major list of per-pixel contrast to the ground (0 = ground).
    density  = share of non-paper pixels,
    symmetry = IoU of the non-paper mask and its left-right mirror,
    offset   = sqrt((ox^2 + oy^2) / 2) of the contrast-weighted centroid,
               ox, oy relative to the half width and half height."""
    total = iw * ih
    on = sum(1 for v in ink if v > 0)
    inter = union = 0
    for y in range(ih):
        row = y * iw
        for x in range(iw):
            a, b = ink[row + x] > 0, ink[row + iw - 1 - x] > 0
            inter += a and b
            union += a or b
    weight = sum(ink)
    if weight > 0:
        cx = sum(ink[i] * (i % iw + 0.5) for i in range(total)) / weight
        cy = sum(ink[i] * (i // iw + 0.5) for i in range(total)) / weight
        ox, oy = (cx - iw / 2) / (iw / 2), (cy - ih / 2) / (ih / 2)
        offset = math.sqrt((ox * ox + oy * oy) / 2)
    else:
        ox = oy = offset = None
    return {"density": on / total, "symmetry": (inter / union if union else None),
            "offset": offset, "offset_xy": (ox, oy)}


def mirror_kappa(density, iou):
    """Mirror IoU corrected for chance. A mask covering share p of the canvas,
    scattered at random, meets its own mirror with IoU p / (2 - p); without
    this correction denser posters read as more symmetric (pilot: r = 0.82).
    kappa = (IoU - E) / (1 - E): 1 = mirror image, 0 = chance, < 0 = avoids its mirror."""
    if iou is None or density is None or density >= 1:
        return None
    expected = density / (2 - density)
    return (iou - expected) / (1 - expected)


def _median(values):
    if not values:
        return None
    v = sorted(values)
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def _runs(mask, w, h, horizontal):
    out = []
    outer, inner = (h, w) if horizontal else (w, h)
    for o in range(outer):
        n = 0
        for i in range(inner):
            if mask[o * w + i if horizontal else i * w + o]:
                n += 1
            elif n:
                out.append(n)
                n = 0
        if n:
            out.append(n)
    return out


def pixel_material(img, layout, ground):
    """Material measures: colour, texture and stroke. img is the full-size RGB
    PIL image, ground the form ground colour (r, g, b).

    Not coordinates yet: they are recorded in coordinate_detail.material so the
    pilot can test whether they separate styles (aesthetic-coordinates.md)."""
    from PIL import Image
    W, H = img.size
    sx, sy = W / layout["width"], H / layout["height"]
    scale = MATERIAL_SIZE / max(W, H)
    small = img.resize((max(1, round(W * scale)), max(1, round(H * scale))), Image.LANCZOS) if scale < 1 else img
    w, h = small.size
    flat = getattr(small, "get_flattened_data", None)
    d = list(flat() if flat else small.getdata())
    n = w * h
    texts = [(e["x"] * sx, e["y"] * sy, e["w"] * sx, e["h"] * sy, e["font_size"] * sy)
             for e in layout["elements"] if e["kind"] == "text"]
    k = w / W
    text = bytearray(n)
    for tx, ty, tw, th, _ in texts:
        for y in range(max(0, math.floor(ty * k)), min(h, math.ceil((ty + th) * k))):
            for x in range(max(0, math.floor(tx * k)), min(w, math.ceil((tx + tw) * k))):
                text[y * w + x] = 1
    # colour over all pixels (Hasler & Suesstrunk colourfulness, HSV saturation, hue families)
    lum = [0.299 * r + 0.587 * g + 0.114 * b for r, g, b in d]
    rg = [r - g for r, g, _ in d]
    yb = [0.5 * (r + g) - b for r, g, b in d]
    mrg, myb = sum(rg) / n, sum(yb) / n
    vrg = sum(v * v for v in rg) / n - mrg * mrg
    vyb = sum(v * v for v in yb) / n - myb * myb
    colourfulness = (math.sqrt(max(0.0, vrg + vyb)) + 0.3 * math.sqrt(mrg * mrg + myb * myb)) / 255
    sat_sum, bins = 0.0, [0] * 12
    for r, g, b in d:
        mx, mn = max(r, g, b), min(r, g, b)
        sv = (mx - mn) / mx if mx else 0.0
        sat_sum += sv
        if sv >= HUE_SAT and mx / 255 >= HUE_VAL:
            if mx == r:
                hue = ((g - b) / (mx - mn) + 6) % 6
            elif mx == g:
                hue = (b - r) / (mx - mn) + 2
            else:
                hue = (r - g) / (mx - mn) + 4
            bins[int(hue * 2) % 12] += 1
    mean_l = sum(lum) / n
    lum_contrast = math.sqrt(max(0.0, sum(v * v for v in lum) / n - mean_l * mean_l)) / 255
    # edges outside text boxes; texture inside figures (pixel and 8 neighbours off the ground)
    off = [max(abs(r - ground[0]), abs(g - ground[1]), abs(b - ground[2])) > PAPER_TOL for r, g, b in d]
    local, edges, counted = [], 0, 0
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            p = y * w + x
            if text[p]:
                continue
            counted += 1
            gx = lum[p - w + 1] + 2 * lum[p + 1] + lum[p + w + 1] - lum[p - w - 1] - 2 * lum[p - 1] - lum[p + w - 1]
            gy = lum[p + w - 1] + 2 * lum[p + w] + lum[p + w + 1] - lum[p - w - 1] - 2 * lum[p - w] - lum[p - w + 1]
            if math.hypot(gx, gy) / 4 > EDGE_STEP:
                edges += 1
            near = [p + dy * w + dx for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
            if not all(off[q] for q in near):
                continue
            vals = [lum[q] for q in near]
            m = sum(vals) / 9
            local.append(math.sqrt(max(0.0, sum(v * v for v in vals) / 9 - m * m)) / 255)
    interior = len(local) / n
    texture = _median(local) if interior >= MIN_FIGURE_SHARE else 0.0
    # stroke: horizontal ink runs ~ stem width, vertical runs ~ bar thickness, per text box at full size
    fd = list(getattr(img, "get_flattened_data", img.getdata)())
    sw = sc = sa = 0.0
    boxes = 0
    for tx, ty, tw, th, fpx in texts:
        if fpx < MIN_STROKE_PX:
            continue
        x0, y0 = max(0, round(tx)), max(0, round(ty))
        x1, y1 = min(W, round(tx + tw)), min(H, round(ty + th))
        bw, bh = x1 - x0, y1 - y0
        if bw < 4 or bh < 4:
            continue
        counts: dict = {}
        for y in range(y0, y1):
            for x in range(x0, x1):
                r, g, b = fd[y * W + x]
                key = (r >> 4, g >> 4, b >> 4)
                counts[key] = counts.get(key, 0) + 1
        bg = tuple(v * 16 + 8 for v in max(counts, key=counts.get))
        mask = bytearray(bw * bh)
        for y in range(y0, y1):
            for x in range(x0, x1):
                r, g, b = fd[y * W + x]
                mask[(y - y0) * bw + x - x0] = max(abs(r - bg[0]), abs(g - bg[1]), abs(b - bg[2])) > COLOR_MERGE
        stem, bar = _median(_runs(mask, bw, bh, True)), _median(_runs(mask, bw, bh, False))
        if not stem or not bar:
            continue
        area = bw * bh
        sw += area * stem / fpx
        sc += area * min(1.0, max(0.0, 1 - bar / stem))
        sa += area
        boxes += 1
    return {"colorfulness": _r(colourfulness), "saturation": _r(sat_sum / n),
            "hues": sum(1 for v in bins if v / n >= HUE_SHARE), "lum_contrast": _r(lum_contrast),
            "edge_density": _r(edges / counted if counted else 0.0), "texture": _r(texture),
            "figure_interior": _r(interior),
            "stroke_weight": _r(sw / sa) if sa else None, "stroke_contrast": _r(sc / sa) if sa else None,
            "stroke_boxes": boxes}


def apply_pixel_form(u, detail, px):
    """Replace the box form measures (u1, u2, u2b) with the pixel ones and set
    u8 and the colour count. px is a pixel_measures() result, or the same keys
    measured elsewhere (e.g. in a browser) with the same definitions."""
    u["u8_fill"] = px["fill"]
    detail["color_count"] = px["colours"]
    if px.get("size"):
        detail["image_measured_at"] = list(px["size"])
    detail["box_form"] = {"u1_density": _r(u["u1_density"]), "u2_asymmetry": _r(u["u2_asymmetry"]),
                          "u2b_offset": _r(u["u2b_offset"])}
    u["u1_density"] = px["density"]
    kappa = mirror_kappa(px["density"], px["symmetry"])
    u["u2_asymmetry"] = None if kappa is None else max(-1.0, min(1.0, 1 - 2 * kappa))
    detail["mirror_iou"] = _r(px["symmetry"])
    detail["mirror_kappa"] = _r(kappa)
    u["u2b_offset"] = px["offset"]
    detail["form_source"] = "pixels"
    if px.get("ground"):
        detail["ground"] = px["ground"]
    if px.get("material"):
        detail["material"] = px["material"]


def coordinates(layout, raw, image=None, align_tol=0.005, size_tol=0.05, gap_tol=0.01):
    """The u coordinates. Returns (u, missing, detail)."""
    width, height = layout["width"], layout["height"]
    elements = layout["elements"]
    texts = [e for e in elements if e["kind"] == "text"]
    u, missing, detail = {}, {}, {}

    u["u1_density"] = raw["density"]

    if raw["symmetry"] is None:
        u["u2_asymmetry"], missing["u2_asymmetry"] = None, "no element inside the canvas"
    else:
        u["u2_asymmetry"] = 1 - 2 * raw["symmetry"]
    u["u2b_offset"] = None if raw["balance"] is None else 1 - raw["balance"]

    if not texts:
        u["u3_hierarchy"], missing["u3_hierarchy"] = None, "no text element"
    else:
        # body = the size group that sets the most characters; without a
        # character count, w*h/size^2 estimates the number of character cells
        groups = _groups([e["font_size"] for e in texts], relative=size_tol)
        amount = {}
        for e in texts:
            g = next(i for i, grp in enumerate(groups) if e["font_size"] in grp)
            cells = e.get("chars") or e["w"] * e["h"] / e["font_size"] ** 2
            amount[g] = amount.get(g, 0) + cells
        body_group = max(amount, key=lambda g: (amount[g], -g))
        body = groups[body_group][0]
        head = max(e["font_size"] for e in texts)
        u["u3_hierarchy"] = 1 - body / head
        detail["hierarchy"] = {"head": head, "body": body, "ratio": _r(head / body)}

    if len(elements) < 2:
        u["u4_alignment"], missing["u4_alignment"] = None, "fewer than two elements"
    else:
        # graded: how far each element's left, centre or right edge is from the
        # nearest same-kind edge of another element, against ALIGN_SCALE of the width.
        # The line count K stays for H-ALIGN-LINES; as a coordinate it saturates
        # at the first misalignment (axis validity test, 2026-12-01).
        anchors = [(e["x"], e["x"] + e["w"] / 2, e["x"] + e["w"]) for e in elements]
        gaps = []
        for i, a in enumerate(anchors):
            d = min(abs(a[k] - b[k]) for j, b in enumerate(anchors) if j != i for k in range(3))
            gaps.append(min(1.0, max(0.0, d - align_tol * width) / (ALIGN_SCALE * width)))
        u["u4_alignment"] = 1 - sum(gaps) / len(gaps)
        lines = _alignment_lines(elements, align_tol * width)
        detail["alignment_lines"] = [_r(v) for v in lines]
        detail["alignment_line_score"] = _r(1 - (len(lines) - 1) / (len(elements) - 1))

    parts = {}
    sizes = [e["font_size"] for e in texts]
    parts["size"] = _unity(len(_groups(sizes, relative=size_tol)), len(sizes)) if sizes else None
    # text ink widths follow the copy, so only images and shapes count as modules
    widths = [e["w"] for e in elements if e["kind"] != "text"]
    parts["width"] = _unity(len(_groups(widths, relative=size_tol)), len(widths))
    gaps = raw["_gaps"]
    parts["gap"] = _unity(len(_groups(gaps, absolute=gap_tol * height)), len(gaps)) if gaps else None
    known = [v for v in parts.values() if v is not None]
    u["u5_module"] = sum(known) / len(known) if known else None
    if not known:
        missing["u5_module"] = "not enough repeated sizes, widths or gaps"
    detail["module_parts"] = {k: _r(v) for k, v in parts.items()}

    shapes = [e for e in elements if e["kind"] != "text"]
    if not shapes:
        u["u6_curvature"], missing["u6_curvature"] = None, "no image or shape element"
    elif any("radius" not in e for e in shapes):
        u["u6_curvature"], missing["u6_curvature"] = None, "radius not recorded for every image/shape"
    else:
        weights = [e["w"] * e["h"] for e in shapes]
        rounds = [min(1.0, e["radius"] / (min(e["w"], e["h"]) / 2)) for e in shapes]
        u["u6_curvature"] = 2 * sum(w * c for w, c in zip(weights, rounds)) / sum(weights) - 1

    u["u7a_weight"] = u["u7b_contrast"] = None
    if not texts:
        missing["u7a_weight"] = missing["u7b_contrast"] = "no text element"
    elif any(not e.get("font_file") for e in texts):
        missing["u7a_weight"] = missing["u7b_contrast"] = "font_file not recorded for every text element"
    else:
        try:
            metrics = {e["id"]: glyph_metrics(e["font_file"]) for e in texts}
        except ImportError:
            missing["u7a_weight"] = missing["u7b_contrast"] = "Pillow is not installed"
        except OSError as exc:
            missing["u7a_weight"] = missing["u7b_contrast"] = f"font could not be measured: {exc}"
        else:
            area = {e["id"]: e["w"] * e["h"] for e in texts}
            total = sum(area.values())
            u["u7a_weight"] = sum(area[i] * m[0] for i, m in metrics.items()) / total
            u["u7b_contrast"] = sum(area[i] * m[1] for i, m in metrics.items()) / total
            detail["glyph_metrics"] = {i: {"weight": _r(m[0]), "contrast": _r(m[1])}
                                       for i, m in metrics.items()}

    u["u8_fill"] = None
    detail["color_count"] = None
    detail["form_source"] = "boxes"
    if image is None:
        missing["u8_fill"] = "no rendered image given (--image)"
    else:
        try:
            px = pixel_measures(image, layout)
        except ImportError:
            missing["u8_fill"] = "Pillow is not installed"
        except (OSError, ValueError) as exc:
            missing["u8_fill"] = f"image could not be measured: {exc}"
        else:
            apply_pixel_form(u, detail, px)
            if px["fill"] is None:
                missing["u8_fill"] = "text covers the whole canvas"
    for key in COORDS:
        if u.get(key) is None and key not in missing:
            missing[key] = "not enough input"
        elif u.get(key) is not None:
            missing.pop(key, None)
    return {k: _r(u.get(k)) for k in COORDS}, missing, detail


def measure(layout: dict, align_tol: float = 0.005, size_tol: float = 0.05,
            image=None, gap_tol: float = 0.01) -> dict:
    align_tol = _validate_tolerance(align_tol, "align_tol")
    size_tol = _validate_tolerance(size_tol, "size_tol")
    gap_tol = _validate_tolerance(gap_tol, "gap_tol")
    width, height = layout["width"], layout["height"]
    elements = layout["elements"]
    short = min(width, height)
    clipped = [(e, _clip(e, width, height)) for e in elements]
    inside = [(e, b) for e, b in clipped if b is not None]
    boxes = [b for _, b in inside]

    # density: union of element boxes over the canvas
    density = _union_area(boxes) / (width * height)

    # margin: distance from the union bbox to each canvas edge
    if boxes:
        left = min(b[0] for b in boxes)
        top = min(b[1] for b in boxes)
        right = width - max(b[2] for b in boxes)
        bottom = height - max(b[3] for b in boxes)
        sides = {"left": left, "top": top, "right": right, "bottom": bottom}
        margin = min(sides.values()) / short
        margin_spread = (max(sides.values()) - min(sides.values())) / short
    else:
        sides, margin, margin_spread = {}, None, None

    # balance: weighted centroid offset from the canvas centre
    weights = [((b[2] - b[0]) * (b[3] - b[1]) * e["ink"], b) for e, b in inside]
    total = sum(w for w, _ in weights)
    if total > 0:
        cx = sum(w * (b[0] + b[2]) / 2 for w, b in weights) / total
        cy = sum(w * (b[1] + b[3]) / 2 for w, b in weights) / total
        off_x = (cx - width / 2) / (width / 2)
        off_y = (cy - height / 2) / (height / 2)
        balance = 1 - math.hypot(off_x, off_y) / math.sqrt(2)
    else:
        off_x = off_y = balance = None

    # symmetry: overlap of the element union with its left-right mirror (IoU)
    def mirror_iou(flip):
        mirrored = [flip(b) for b in boxes]
        both = _union_area(boxes + mirrored)
        own = _union_area(boxes)
        return (2 * own - both) / both if both > 0 else None
    symmetry = mirror_iou(lambda b: (width - b[2], b[1], width - b[0], b[3]))
    symmetry_y = mirror_iou(lambda b: (b[0], height - b[3], b[2], height - b[1]))

    # alignment: share of elements whose left/centre/right x meets another's
    tol = align_tol * width
    edges = {e["id"]: (e["x"], e["x"] + e["w"] / 2, e["x"] + e["w"]) for e in elements}
    aligned = 0
    for e in elements:
        mine = edges[e["id"]]
        if any(abs(mine[k] - edges[o["id"]][k]) <= tol
               for o in elements if o is not e for k in range(3)):
            aligned += 1
    alignment = aligned / len(elements) if len(elements) > 1 else None
    left_lines = _cluster([e["x"] for e in elements], tol)

    # scale_contrast: largest over smallest text size, and distinct size steps
    sizes = [e["font_size"] for e in elements if e["kind"] == "text"]
    if len(sizes) >= 2:
        scale_contrast = max(sizes) / min(sizes)
        steps, last = 0, None
        for s in sorted(sizes):
            if last is None or s > last * (1 + size_tol):
                steps += 1
                last = s
    else:
        scale_contrast, steps = None, len(sizes)

    # spacing: coefficient of variation of vertical gaps in top-to-bottom order
    ordered = sorted(elements, key=lambda e: (e["y"], e["x"]))
    gaps = []
    for prev, nxt in zip(ordered, ordered[1:]):
        gap = nxt["y"] - (prev["y"] + prev["h"])
        if gap > 0:
            gaps.append(gap)
    if len(gaps) >= 2:
        mean = sum(gaps) / len(gaps)
        spacing = math.sqrt(sum((g - mean) ** 2 for g in gaps) / len(gaps)) / mean
    else:
        spacing = None

    # facts for the hard predicates
    overlaps = []
    for i, a in enumerate(elements):
        for b in elements[i + 1:]:
            ow = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            oh = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
            if ow > 0 and oh > 0:
                overlaps.append({"a": a["id"], "b": b["id"],
                                 "kinds": [a["kind"], b["kind"]],
                                 "roles": [a["role"], b["role"]],
                                 "area": _r(ow * oh)})
    outside = [e["id"] for e in elements
               if e["x"] < 0 or e["y"] < 0
               or e["x"] + e["w"] > width or e["y"] + e["h"] > height]
    text = []
    scale_mm = (layout["physical_width_mm"] / width) if layout["physical_width_mm"] else None
    for e in elements:
        if e["kind"] == "text":
            min_font_size = e.get("min_font_size", e["font_size"])
            pt = min_font_size * scale_mm * PT_PER_MM if scale_mm else None
            text.append({"id": e["id"], "role": e["role"],
                         "font_size": e["font_size"], "min_font_size": min_font_size,
                         "pt": _r(pt)})
    edge_mm = {k: _r(v * scale_mm) for k, v in sides.items()} if scale_mm else None

    raw = {"density": density, "margin": margin, "balance": balance, "symmetry": symmetry,
           "alignment": alignment, "scale_contrast": scale_contrast, "spacing": spacing,
           "_gaps": gaps}
    u, missing, coord_detail = coordinates(layout, raw, image=image,
                                           align_tol=align_tol, size_tol=size_tol,
                                           gap_tol=gap_tol)

    return {
        "canvas": {"width": width, "height": height, "unit": layout["unit"],
                   "physical_width_mm": layout["physical_width_mm"]},
        "element_count": len(elements),
        "roles": sorted({e["role"] for e in elements}),
        "u": u,
        "missing": missing,
        "coordinate_detail": coord_detail,
        "raw": {
            "density": _r(density),
            "margin": _r(margin),
            "balance": _r(balance),
            "symmetry": _r(symmetry),
            "alignment": _r(alignment),
            "scale_contrast": _r(scale_contrast),
            "spacing": _r(spacing),
        },
        "detail": {
            "margin_sides": {k: _r(v) for k, v in sides.items()},
            "margin_sides_mm": edge_mm,
            "margin_spread": _r(margin_spread),
            "balance_offset": {"x": _r(off_x), "y": _r(off_y)},
            "symmetry_y": _r(symmetry_y),
            "left_lines": left_lines,
            "size_steps": steps,
            "vertical_gaps": [_r(g) for g in gaps],
            "align_tolerance": _r(tol),
        },
        "facts": {"overlaps": overlaps, "outside": outside, "text": text,
                  "margin_ratio": _r(margin),
                  "alignment_lines": len(coord_detail.get("alignment_lines", [])) or None,
                  "color_count": coord_detail.get("color_count")},
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("layout", type=Path, help="layout.json of one draft")
    parser.add_argument("-o", "--output", type=Path, help="write measures JSON here")
    parser.add_argument("--image", type=Path, help="rendered draft (preview.png) for u8 and colour count")
    parser.add_argument("--align-tol", type=float, default=0.005,
                        help="alignment tolerance as a share of canvas width (default 0.005)")
    args = parser.parse_args(argv)
    try:
        layout = load_layout(json.loads(args.layout.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, LayoutError) as exc:
        print(f"BLOCKED: {args.layout}: {exc}", file=sys.stderr)
        return 2
    try:
        result = json.dumps(measure(layout, align_tol=args.align_tol, image=args.image),
                            ensure_ascii=False, indent=2)
    except (LayoutError, OSError, ValueError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2
    if args.output:
        args.output.write_text(result + "\n", encoding="utf-8")
    else:
        print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
