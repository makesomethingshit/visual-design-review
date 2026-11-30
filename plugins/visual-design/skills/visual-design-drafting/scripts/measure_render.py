"""Measure a rendered draft's layout (layout.json) on the computed axes.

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

AXES = ("density", "margin", "balance", "symmetry", "alignment", "scale_contrast", "spacing")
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
        out.append(item)
    return {"width": width, "height": height, "unit": unit,
            "physical_width_mm": physical, "elements": out}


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


def measure(layout: dict, align_tol: float = 0.005, size_tol: float = 0.05) -> dict:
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
            pt = e["font_size"] * scale_mm * PT_PER_MM if scale_mm else None
            text.append({"id": e["id"], "role": e["role"],
                         "font_size": e["font_size"], "pt": _r(pt)})
    edge_mm = {k: _r(v * scale_mm) for k, v in sides.items()} if scale_mm else None

    return {
        "canvas": {"width": width, "height": height, "unit": layout["unit"],
                   "physical_width_mm": layout["physical_width_mm"]},
        "element_count": len(elements),
        "roles": sorted({e["role"] for e in elements}),
        "axes": {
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
        "facts": {"overlaps": overlaps, "outside": outside, "text": text},
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("layout", type=Path, help="layout.json of one draft")
    parser.add_argument("-o", "--output", type=Path, help="write measures JSON here")
    parser.add_argument("--align-tol", type=float, default=0.005,
                        help="alignment tolerance as a share of canvas width (default 0.005)")
    args = parser.parse_args(argv)
    try:
        layout = load_layout(json.loads(args.layout.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, LayoutError) as exc:
        print(f"BLOCKED: {args.layout}: {exc}", file=sys.stderr)
        return 2
    result = json.dumps(measure(layout, align_tol=args.align_tol),
                        ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(result + "\n", encoding="utf-8")
    else:
        print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
