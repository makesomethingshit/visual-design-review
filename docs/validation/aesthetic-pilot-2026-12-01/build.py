"""Turn poster annotation specs (screenshot coordinates) into layout.json and measure them."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3] / "visual-design-drafting/scripts"))
import measure_render as mr

ROOT = Path(__file__).parent
ALIGN_TOL = 0.01
def build(spec):
    rx0, ry0, rx1, ry1 = spec["img_rect"]
    W, H = spec["natural"]
    sx, sy = W / (rx1 - rx0), H / (ry1 - ry0)
    els = []
    for i, e in enumerate(spec["elements"]):
        kind, role, x0, y0, x1, y1 = e[:6]
        extra = e[6] if len(e) > 6 else {}
        item = {"id": f"{role}-{i}", "kind": kind, "role": role,
                "x": round((x0 - rx0) * sx, 1), "y": round((y0 - ry0) * sy, 1),
                "w": round((x1 - x0) * sx, 1), "h": round((y1 - y0) * sy, 1)}
        if kind == "text":
            item["font_size"] = round(extra.get("size", 10) * sy, 1)
            if "chars" in extra: item["chars"] = extra["chars"]
        else:
            r = extra.get("radius", 0)
            item["radius"] = round(min(item["w"], item["h"]) / 2, 1) if r == "full" else round(r * sx, 1)
        els.append(item)
    layout = {"canvas": {"width": W, "height": H, "unit": "px",
                         "physical_width_mm": spec.get("physical_width_mm")}, "elements": els}
    if layout["canvas"]["physical_width_mm"] is None: del layout["canvas"]["physical_width_mm"]
    return layout

rows = []
for p in sorted((ROOT / "specs").glob("*.json")):
    spec = json.loads(p.read_text())
    layout = build(spec)
    (ROOT / "layouts").mkdir(exist_ok=True)
    (ROOT / "layouts" / p.name).write_text(json.dumps(layout, indent=1))
    # hand annotation is off by about 1% of the width, so align at 0.01 instead of 0.005
    m = mr.measure(mr.load_layout(layout), align_tol=ALIGN_TOL)
    u, detail, px = dict(m["u"]), dict(m["coordinate_detail"]), spec["pixels"]
    # pixel measures were taken in the browser with measure_render's definitions
    mr.apply_pixel_form(u, detail, {"fill": px["u8_fill"], "colours": px["colours"],
                                    "density": px["density"], "symmetry": px["symmetry"],
                                    "offset": px["offset"], "ground": px["ground"]})
    missing = {k: v for k, v in m["missing"].items() if u.get(k) is None}
    rows.append({"id": spec["id"], "label": spec["label"], "u": {k: mr._r(v) for k, v in u.items()},
                 "box_form": detail["box_form"], "ground": px["ground"], "paper": px["paper"],
                 "colours": px["colours"], "align_lines": m["facts"]["alignment_lines"],
                 "margin_ratio": m["facts"]["margin_ratio"], "hier": detail.get("hierarchy"),
                 "module": detail["module_parts"], "missing": missing})
(ROOT / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
for r in rows:
    print(r["id"], r["label"], {k: v for k, v in r["u"].items() if v is not None}, "colours", r["colours"])
