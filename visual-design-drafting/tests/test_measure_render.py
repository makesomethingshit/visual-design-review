"""Unit tests for measure_render.py and preflight_draft.py."""
from __future__ import annotations

import copy
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import measure_render  # noqa: E402
import preflight_draft  # noqa: E402

# A 420x594 artboard printed at 420 mm wide (1 unit = 1 mm).
LAYOUT = {
    "canvas": {"width": 420, "height": 594, "unit": "px", "physical_width_mm": 420},
    "elements": [
        {"id": "title", "kind": "text", "role": "title", "x": 40, "y": 40, "w": 240, "h": 50, "font_size": 48},
        {"id": "photo", "kind": "image", "role": "photo", "x": 40, "y": 120, "w": 340, "h": 240},
        {"id": "date", "kind": "text", "role": "date", "x": 40, "y": 390, "w": 120, "h": 20, "font_size": 16},
        {"id": "body", "kind": "text", "role": "body", "x": 40, "y": 440, "w": 120, "h": 20, "font_size": 8},
    ],
}

TARGET = {
    "version": 1,
    "hard": {
        "safe_margin_mm": {"value": 10, "source": "C-02"},
        "min_text_pt": {"body": {"value": 9, "source": "C-03"}},
        "required_roles": {"value": ["title", "date"], "source": "DEL-01"},
        "allowed_overlaps": {"value": [["text", "image"]], "source": "DIR-01"},
    },
    "tracks": {
        "draft-a": {"axes": {"u1_density": {"relative": "lt", "than": "draft-b",
                                         "status": "CANDIDATE", "source": "NEW: U-02"}},
                    "rated": [{"axis": "인상", "position": "조용함", "decided_by": None}]},
        "draft-b": {"axes": {"u1_density": {"relative": "gt", "than": "draft-a",
                                         "status": "CANDIDATE", "source": "NEW: U-02"}}},
    },
}


def measured(layout=LAYOUT):
    return measure_render.measure(measure_render.load_layout(copy.deepcopy(layout)))


class MeasureTests(unittest.TestCase):
    def test_axes_match_hand_computation(self):
        m = measured()
        axes = m["raw"]
        area = 240 * 50 + 340 * 240 + 120 * 20 + 120 * 20
        self.assertAlmostEqual(axes["density"], round(area / (420 * 594), 4))
        # content bbox: x 40..380, y 40..460 -> margins 40, 40, 40, 134
        self.assertEqual(m["detail"]["margin_sides"], {"left": 40, "top": 40, "right": 40, "bottom": 134})
        self.assertAlmostEqual(axes["margin"], round(40 / 420, 4))
        self.assertEqual(axes["alignment"], 1.0)
        self.assertEqual(axes["scale_contrast"], 6.0)
        self.assertEqual(m["detail"]["size_steps"], 3)
        # gaps 30, 30, 30 -> perfectly regular
        self.assertEqual(axes["spacing"], 0.0)
        self.assertEqual(m["facts"]["overlaps"], [])
        self.assertEqual(m["facts"]["outside"], [])

    def test_overlapping_boxes_are_counted_once_in_density(self):
        layout = {"canvas": {"width": 100, "height": 100, "unit": "px"},
                  "elements": [{"id": "a", "kind": "shape", "role": "a", "x": 0, "y": 0, "w": 60, "h": 60},
                               {"id": "b", "kind": "shape", "role": "b", "x": 30, "y": 30, "w": 60, "h": 60}]}
        m = measured(layout)
        self.assertAlmostEqual(m["raw"]["density"], (3600 + 3600 - 900) / 10000)
        self.assertEqual(len(m["facts"]["overlaps"]), 1)

    def test_balance_offset_has_direction(self):
        layout = {"canvas": {"width": 100, "height": 100, "unit": "px"},
                  "elements": [{"id": "a", "kind": "shape", "role": "a", "x": 0, "y": 0, "w": 20, "h": 100}]}
        m = measured(layout)
        self.assertEqual(m["detail"]["balance_offset"], {"x": -0.8, "y": 0.0})
        self.assertLess(m["raw"]["balance"], 0.5)

    def test_symmetry_is_mirror_overlap(self):
        def layout(*boxes):
            return {"canvas": {"width": 100, "height": 100, "unit": "px"},
                    "elements": [{"id": str(i), "kind": "shape", "role": "r", "x": x, "y": y, "w": w, "h": h}
                                 for i, (x, y, w, h) in enumerate(boxes)]}
        centred = measured(layout((30, 10, 40, 20)))
        self.assertEqual(centred["raw"]["symmetry"], 1.0)
        # left half only: no overlap with its mirror
        self.assertEqual(measured(layout((0, 0, 50, 100)))["raw"]["symmetry"], 0.0)
        # balanced but not symmetric: a big box on the left, a long thin one on the right
        lopsided = measured(layout((10, 40, 20, 20), (60, 45, 40, 10)))
        self.assertLess(lopsided["raw"]["symmetry"], 0.5)
        self.assertGreater(lopsided["raw"]["balance"], 0.9)

    def test_values_without_enough_input_are_null_not_zero(self):
        layout = {"canvas": {"width": 100, "height": 100, "unit": "px"},
                  "elements": [{"id": "t", "kind": "text", "role": "t", "x": 10, "y": 10, "w": 50, "h": 10, "font_size": 12}]}
        m = measured(layout)
        for axis in ("alignment", "scale_contrast", "spacing"):
            self.assertIsNone(m["raw"][axis], axis)
        for axis in ("u4_alignment", "u6_curvature", "u7a_weight", "u8_fill"):
            self.assertIsNone(m["u"][axis], axis)
            self.assertIn(axis, m["missing"])

    def test_pt_needs_physical_width(self):
        layout = copy.deepcopy(LAYOUT)
        self.assertAlmostEqual(measured(layout)["facts"]["text"][0]["pt"], round(48 * 72 / 25.4, 4))
        del layout["canvas"]["physical_width_mm"]
        self.assertIsNone(measured(layout)["facts"]["text"][0]["pt"])

    def test_invalid_alignment_tolerances_are_blocked(self):
        layout = measure_render.load_layout(copy.deepcopy(LAYOUT))
        for value in (-0.005, math.nan):
            with self.assertRaises(measure_render.LayoutError):
                measure_render.measure(layout, align_tol=value)

    def test_bad_layouts_are_rejected(self):
        bad = [
            {},
            {"canvas": {"width": 0, "height": 1, "unit": "px"}, "elements": [{}]},
            {"canvas": {"width": 1, "height": 1, "unit": "px"}, "elements": []},
            {"canvas": {"width": 1, "height": 1, "unit": "px"},
             "elements": [{"id": "t", "kind": "text", "role": "t", "x": 0, "y": 0, "w": 1, "h": 1}]},
            {"canvas": {"width": 1, "height": 1, "unit": "px"},
             "elements": [{"id": "a", "kind": "blob", "role": "a", "x": 0, "y": 0, "w": 1, "h": 1}]},
        ]
        for layout in bad:
            with self.assertRaises(measure_render.LayoutError):
                measure_render.load_layout(layout)


DEJAVU = Path("/usr/share/fonts/truetype/dejavu")
try:
    import PIL  # noqa: F401
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False


def boxes(*items, width=100, height=100, **canvas):
    out = []
    for i, item in enumerate(items):
        x, y, w, h, kind = item[:5]
        e = {"id": f"e{i}", "kind": kind, "role": f"r{i}", "x": x, "y": y, "w": w, "h": h}
        e.update(item[5] if len(item) > 5 else {})
        if kind == "text":
            e.setdefault("font_size", 10)
        out.append(e)
    return {"canvas": {"width": width, "height": height, "unit": "px", **canvas}, "elements": out}


class CoordinateTests(unittest.TestCase):
    def test_poles(self):
        u = measured()["u"]
        self.assertEqual(u["u1_density"], measured()["raw"]["density"])
        # one left edge for every element: the strict pole
        self.assertEqual(u["u4_alignment"], 1.0)

    def test_asymmetry_runs_from_minus_one(self):
        centred = measured(boxes((30, 10, 40, 20, "shape")))["u"]
        self.assertEqual(centred["u2_asymmetry"], -1.0)
        self.assertEqual(centred["u2b_offset"], round(1 - measured(boxes((30, 10, 40, 20, "shape")))["raw"]["balance"], 4))
        half = measured(boxes((0, 0, 50, 100, "shape")))["u"]
        self.assertEqual(half["u2_asymmetry"], 1.0)

    def test_hierarchy_uses_the_size_that_sets_most_text(self):
        # big title box, but the small text carries more characters
        layout = boxes((10, 10, 80, 30, "text", {"font_size": 40, "chars": 4}),
                       (10, 60, 80, 20, "text", {"font_size": 10, "chars": 120}))
        u = measured(layout)
        self.assertEqual(u["u"]["u3_hierarchy"], 0.75)
        self.assertEqual(u["coordinate_detail"]["hierarchy"]["ratio"], 4.0)
        same = boxes((10, 10, 80, 10, "text"), (10, 30, 80, 10, "text"))
        self.assertEqual(measured(same)["u"]["u3_hierarchy"], 0.0)

    def test_alignment_counts_the_lines_needed(self):
        stacked = boxes(*[(10, 10 + 20 * i, 30, 10, "shape") for i in range(4)])
        self.assertEqual(measured(stacked)["u"]["u4_alignment"], 1.0)
        scattered = boxes((0, 0, 10, 10, "shape"), (30, 20, 5, 10, "shape"),
                          (60, 40, 7, 10, "shape"), (85, 60, 3, 10, "shape"))
        self.assertEqual(measured(scattered)["u"]["u4_alignment"], 0.0)
        # centred column: centres align though edges do not
        centred = boxes((40, 0, 20, 10, "shape"), (30, 20, 40, 10, "shape"), (45, 40, 10, 10, "shape"))
        self.assertEqual(measured(centred)["u"]["u4_alignment"], 1.0)

    def test_alignment_is_graded(self):
        def jittered(dx):
            return boxes((10, 10, 30, 10, "shape"), (10 + dx, 30, 30, 10, "shape"), (10, 50, 30, 10, "shape"))
        vals = [measured(jittered(dx))["u"]["u4_alignment"] for dx in (0, 1, 2, 3, 6)]
        self.assertEqual(vals[0], 1.0)
        self.assertTrue(all(a > b for a, b in zip(vals, vals[1:-1])), vals)   # falls step by step
        self.assertAlmostEqual(vals[-1], round(2 / 3, 4))                     # beyond 5% one element is unaligned
        self.assertEqual(measured(jittered(6))["coordinate_detail"]["alignment_line_score"], 0.5)

    def test_module_counts_distinct_values(self):
        regular = boxes(*[(10, 10 + 20 * i, 30, 10, "shape") for i in range(4)])
        m = measured(regular)
        self.assertEqual(m["coordinate_detail"]["module_parts"], {"size": None, "width": 1.0, "gap": 1.0})
        self.assertEqual(m["u"]["u5_module"], 1.0)

    def test_curvature_needs_radius_on_every_shape(self):
        square = boxes((10, 10, 40, 40, "image", {"radius": 0}))
        round_ = boxes((10, 10, 40, 40, "image", {"radius": 20}))
        self.assertEqual(measured(square)["u"]["u6_curvature"], -1.0)
        self.assertEqual(measured(round_)["u"]["u6_curvature"], 1.0)
        unknown = boxes((10, 10, 40, 40, "image"))
        self.assertIsNone(measured(unknown)["u"]["u6_curvature"])

    @unittest.skipUnless(HAVE_PIL and (DEJAVU / "DejaVuSans.ttf").is_file(), "Pillow and DejaVu fonts")
    def test_typeface_weight_and_contrast(self):
        light = measure_render.glyph_metrics(str(DEJAVU / "DejaVuSans-ExtraLight.ttf"))
        book = measure_render.glyph_metrics(str(DEJAVU / "DejaVuSans.ttf"))
        bold = measure_render.glyph_metrics(str(DEJAVU / "DejaVuSans-Bold.ttf"))
        serif = measure_render.glyph_metrics(str(DEJAVU / "DejaVuSerif.ttf"))
        self.assertLess(light[0], book[0])
        self.assertLess(book[0], bold[0])
        self.assertGreater(serif[1], book[1] + 0.2)
        layout = boxes((10, 10, 80, 20, "text", {"font_file": str(DEJAVU / "DejaVuSans-Bold.ttf")}))
        u = measured(layout)["u"]
        self.assertAlmostEqual(u["u7a_weight"], round(bold[0], 4))

    @unittest.skipUnless(HAVE_PIL, "Pillow")
    def test_fill_and_colours_from_pixels(self):
        from PIL import Image, ImageDraw
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.png"
            img = Image.new("RGB", (100, 100), "white")
            draw = ImageDraw.Draw(img)
            draw.rectangle([0, 0, 49, 99], fill=(200, 30, 30))      # left half red
            draw.rectangle([60, 60, 89, 69], fill=(0, 0, 0))        # text ink, inside the text box
            img.save(path)
            layout = boxes((60, 60, 30, 10, "text"), (0, 0, 50, 100, "shape", {"radius": 0}))
            m = measure_render.measure(measure_render.load_layout(layout), image=path)
            # red half over the 9700 non-text pixels
            self.assertAlmostEqual(m["u"]["u8_fill"], round(5000 / 9700, 4))
            self.assertEqual(m["coordinate_detail"]["color_count"], 3)
            cream = dict(layout, canvas=dict(layout["canvas"], paper="#c81e1e"))
            m2 = measure_render.measure(measure_render.load_layout(cream), image=path)
            self.assertAlmostEqual(m2["u"]["u8_fill"], round(4700 / 9700, 4))

    @unittest.skipUnless(HAVE_PIL, "Pillow")
    def test_transparent_png_is_composited_onto_paper(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "transparent.png"
            Image.new("RGBA", (20, 20), (0, 0, 0, 0)).save(path)
            layout = boxes((0, 0, 20, 20, "shape", {"radius": 0}), paper="#ffffff")
            result = measure_render.pixel_measures(path, measure_render.load_layout(layout))
            self.assertEqual(result["ground"], "#ffffff")
            self.assertEqual(result["fill"], 0.0)
            self.assertEqual(result["density"], 0.0)

    @unittest.skipUnless(HAVE_PIL, "Pillow")
    def test_quantised_colour_centres_use_sixteen_level_bins(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "colours.png"
            image = Image.new("RGB", (100, 100))
            for y in range(100):
                for x in range(100):
                    image.putpixel((x, y), (0, 0, 0) if x < 50 else (48, 0, 0))
            image.save(path)
            layout = boxes((0, 0, 100, 100, "shape", {"radius": 0}))
            result = measure_render.pixel_measures(path, measure_render.load_layout(layout))
            self.assertEqual(result["colours"], 1)

    @unittest.skipUnless(HAVE_PIL, "Pillow")
    def test_form_measures_come_from_pixels_when_an_image_is_given(self):
        from PIL import Image, ImageDraw
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.png"
            img = Image.new("RGB", (100, 100), "white")
            ImageDraw.Draw(img).rectangle([10, 10, 49, 89], fill=(0, 0, 0))   # black block, left
            img.save(path)
            # one big box over the whole canvas: the box form says dense and symmetric
            layout = boxes((0, 0, 100, 100, "image"), (10, 10, 20, 10, "text"))
            m = measure_render.measure(measure_render.load_layout(layout), image=path)
            self.assertEqual(m["coordinate_detail"]["form_source"], "pixels")
            self.assertEqual(m["coordinate_detail"]["box_form"]["u2_asymmetry"], -1.0)
            self.assertAlmostEqual(m["u"]["u1_density"], 0.32)
            self.assertEqual(m["u"]["u2_asymmetry"], 1.0)               # no overlap with its mirror
            self.assertAlmostEqual(m["u"]["u2b_offset"], round(math.sqrt(0.16 / 2), 4))

    @unittest.skipUnless(HAVE_PIL, "Pillow")
    def test_full_bleed_field_is_ground_not_ink(self):
        from PIL import Image, ImageDraw
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.png"
            img = Image.new("RGB", (100, 100), (200, 30, 30))            # red to the edges
            ImageDraw.Draw(img).rectangle([30, 30, 69, 69], fill=(255, 255, 255))
            img.save(path)
            layout = boxes((30, 30, 40, 40, "shape", {"radius": 0}))
            m = measure_render.measure(measure_render.load_layout(layout), image=path)
            self.assertEqual(m["coordinate_detail"]["ground"], "#c81e1e")
            self.assertAlmostEqual(m["u"]["u1_density"], 0.16)          # the white square, not the red
            self.assertEqual(m["u"]["u2_asymmetry"], -1.0)              # kappa 1: a mirror image
            self.assertAlmostEqual(m["u"]["u8_fill"], 0.84)             # u8 still counts the red against white paper

    @unittest.skipUnless(HAVE_PIL, "Pillow")
    def test_material_measures(self):
        import random
        from PIL import Image, ImageDraw
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.png"
            img = Image.new("RGB", (200, 200), "white")
            draw = ImageDraw.Draw(img)
            draw.rectangle([20, 20, 79, 79], fill=(220, 20, 20))           # flat red square
            rnd = random.Random(1)
            for y in range(100, 190):                                       # grey noise patch, larger than the square
                for x in range(20, 80):
                    v = rnd.randrange(60, 200)
                    img.putpixel((x, y), (v, v, v))
            for x in range(110, 190, 16):                                   # "text": 6px stems, 40px tall
                draw.rectangle([x, 120, x + 5, 159], fill=(0, 0, 0))
            img.save(path)
            layout = boxes((110, 120, 80, 40, "text", {"font_size": 40}),
                           (20, 20, 60, 60, "shape", {"radius": 0}), (20, 100, 60, 90, "image", {"radius": 0}), width=200, height=200)
            mat = measure_render.measure(measure_render.load_layout(layout), image=path)["coordinate_detail"]["material"]
            self.assertEqual(mat["hues"], 1)                                # only the red is saturated
            self.assertGreater(mat["colorfulness"], 0.1)
            self.assertGreater(mat["texture"], 0.05)                        # the noise patch
            self.assertAlmostEqual(mat["stroke_weight"], 6 / 40, places=3)
            self.assertEqual(mat["stroke_boxes"], 1)
            flat = Image.new("RGB", (200, 200), "white")
            ImageDraw.Draw(flat).rectangle([20, 20, 179, 179], fill=(0, 0, 0))
            flat.save(path)
            mat = measure_render.measure(measure_render.load_layout(boxes((20, 20, 160, 160, "shape", {"radius": 0}), width=200, height=200)),
                                         image=path)["coordinate_detail"]["material"]
            self.assertEqual(mat["texture"], 0.0)
            self.assertEqual(mat["colorfulness"], 0.0)
            self.assertEqual(mat["hues"], 0)

    def test_mirror_symmetry_is_corrected_for_chance(self):
        self.assertAlmostEqual(measure_render.mirror_kappa(0.5, 1.0), 1.0)
        # a random half-covered mask meets its mirror with IoU 1/3: that is chance, not symmetry
        self.assertAlmostEqual(measure_render.mirror_kappa(0.5, 1 / 3), 0.0)
        self.assertLess(measure_render.mirror_kappa(0.5, 0.1), 0)
        self.assertIsNone(measure_render.mirror_kappa(1.0, 1.0))

    def test_module_parts_need_three_items(self):
        two = boxes((10, 10, 30, 10, "shape"), (10, 40, 50, 10, "shape"))
        self.assertIsNone(measured(two)["coordinate_detail"]["module_parts"]["width"])

    def test_missing_image_is_reported(self):
        m = measured()
        self.assertIsNone(m["u"]["u8_fill"])
        self.assertIn("--image", m["missing"]["u8_fill"])


class TargetTests(unittest.TestCase):
    def test_example_target_is_usable(self):
        errors, warnings = preflight_draft.check_target(copy.deepcopy(TARGET))
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_contract_example_is_usable(self):
        doc = (SCRIPTS.parent / "references/contracts/aesthetic-target.md").read_text(encoding="utf-8")
        block = doc.split("```json", 1)[1].split("```", 1)[0]
        self.assertEqual(preflight_draft.check_target(json.loads(block))[0], [])

    def test_hard_values_need_a_source(self):
        target = copy.deepcopy(TARGET)
        del target["hard"]["min_text_pt"]["body"]["source"]
        self.assertTrue(any("source" in e for e in preflight_draft.check_target(target)[0]))

    def test_null_hard_values_are_rejected(self):
        for key in ("safe_margin_mm", "required_roles", "allowed_overlaps"):
            target = copy.deepcopy(TARGET)
            target["hard"][key]["value"] = None
            errors, _ = preflight_draft.check_target(target)
            self.assertTrue(any(f"hard.{key}.value must not be null" in e for e in errors), errors)

    def test_determined_needs_a_person(self):
        target = copy.deepcopy(TARGET)
        target["tracks"]["draft-a"]["axes"]["u1_density"]["status"] = "DETERMINED"
        self.assertTrue(any("decided_by" in e for e in preflight_draft.check_target(target)[0]))

    def test_tracks_may_differ_on_two_axes_at_most(self):
        target = copy.deepcopy(TARGET)
        for axis in ("u2_asymmetry", "u4_alignment"):
            target["tracks"]["draft-a"]["axes"][axis] = {"min": 0.1, "status": "CANDIDATE", "source": "NEW: x"}
        errors = preflight_draft.check_target(target)[0]
        self.assertTrue(any("differ on 3" in e for e in errors), errors)

    def test_rated_axes_take_words_not_numbers(self):
        target = copy.deepcopy(TARGET)
        target["tracks"]["draft-a"]["rated"] = [{"axis": "인상", "position": "조용함", "score": 7}]
        self.assertTrue(preflight_draft.check_target(target)[0])

    def test_relative_target_must_name_another_track(self):
        target = copy.deepcopy(TARGET)
        target["tracks"]["draft-a"]["axes"]["u1_density"]["than"] = "draft-a"
        self.assertTrue(preflight_draft.check_target(target)[0])

    def test_unknown_axis_is_rejected(self):
        target = copy.deepcopy(TARGET)
        target["tracks"]["draft-a"]["axes"]["beauty"] = {"min": 1, "status": "CANDIDATE", "source": "NEW: x"}
        self.assertTrue(any("unknown axis" in e for e in preflight_draft.check_target(target)[0]))


class PreflightTests(unittest.TestCase):
    def rows(self, layout=LAYOUT, peers=None):
        rows = preflight_draft.preflight(TARGET, "draft-a", measured(layout), peers or {})
        return {r["check"]: r for r in rows}

    def test_hard_predicates(self):
        rows = self.rows()
        self.assertEqual(rows["H-INSIDE"]["result"], "PASS")
        self.assertEqual(rows["H-OVERLAP"]["result"], "PASS")
        self.assertEqual(rows["H-MARGIN"]["result"], "PASS")
        self.assertEqual(rows["H-ROLES"]["result"], "PASS")
        # body is 8 mm tall type = 22.7 pt, above 9 pt
        self.assertEqual(rows["H-MINSIZE body"]["result"], "PASS")

    def test_small_text_and_text_overlap_fail(self):
        layout = copy.deepcopy(LAYOUT)
        layout["elements"][3]["font_size"] = 3          # 3 mm = 8.5 pt
        layout["elements"][2]["y"] = 445                 # date over body text
        rows = self.rows(layout)
        self.assertEqual(rows["H-MINSIZE body"]["result"], "FAIL")
        self.assertEqual(rows["H-OVERLAP"]["result"], "FAIL")

    def test_layout_predicates_from_the_architecture(self):
        target = copy.deepcopy(TARGET)
        target["hard"].update({"min_margin_ratio": {"value": 0.05, "source": "C-04"},
                               "max_alignment_lines": {"value": 1, "source": "DIR-01"},
                               "max_colors": {"value": 3, "source": "C-05"}})
        self.assertEqual(preflight_draft.check_target(target)[0], [])
        rows = {r["check"]: r for r in preflight_draft.preflight(target, "draft-a", measured(), {})}
        self.assertEqual(rows["H-MARGIN-RATIO"]["result"], "PASS")
        self.assertEqual(rows["H-ALIGN-LINES"]["result"], "PASS")
        self.assertEqual(rows["H-COLORS"]["result"], "UNVERIFIED")
        moved = copy.deepcopy(LAYOUT)
        moved["elements"][2]["x"] = 200
        rows = {r["check"]: r for r in preflight_draft.preflight(target, "draft-a", measured(moved), {})}
        self.assertEqual(rows["H-ALIGN-LINES"]["result"], "FAIL")

    def test_allowed_overlap_passes(self):
        layout = copy.deepcopy(LAYOUT)
        layout["elements"][0]["y"] = 100                 # title over photo
        self.assertEqual(self.rows(layout)["H-OVERLAP"]["result"], "PASS")

    def test_mm_checks_are_unverified_without_physical_size(self):
        layout = copy.deepcopy(LAYOUT)
        del layout["canvas"]["physical_width_mm"]
        rows = self.rows(layout)
        self.assertEqual(rows["H-MARGIN"]["result"], "UNVERIFIED")
        self.assertEqual(rows["H-MINSIZE body"]["result"], "UNVERIFIED")

    def test_relative_axis_target(self):
        dense = copy.deepcopy(LAYOUT)
        dense["elements"][1]["h"] = 260
        self.assertEqual(self.rows(peers={"draft-b": measured(dense)})["U u1_density"]["result"], "BLOCKED")
        self.assertEqual(self.rows(dense, peers={"draft-b": measured()})["U u1_density"]["result"], "BLOCKED")
        self.assertEqual(self.rows()["U u1_density"]["result"], "NO_PEER")

    def test_relative_pixel_form_targets_require_two_pixel_measures(self):
        current = measured()
        peer = measured()
        current["coordinate_detail"]["form_source"] = "pixels"
        peer["coordinate_detail"]["form_source"] = "pixels"
        rows = {r["check"]: r for r in preflight_draft.preflight(
            TARGET, "draft-a", current, {"draft-b": peer})}
        self.assertEqual(rows["U u1_density"]["result"], "OUT")

        current["coordinate_detail"]["form_source"] = "boxes"
        rows = {r["check"]: r for r in preflight_draft.preflight(
            TARGET, "draft-a", current, {"draft-b": peer})}
        self.assertEqual(rows["U u1_density"]["result"], "BLOCKED")

    def test_text_minimum_uses_the_smallest_descendant_run(self):
        layout = copy.deepcopy(LAYOUT)
        layout["elements"][3]["min_font_size"] = 3
        rows = self.rows(layout)
        self.assertEqual(rows["H-MINSIZE body"]["result"], "FAIL")

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "t.json").write_text(json.dumps(TARGET), encoding="utf-8")
            (tmp / "a.json").write_text(json.dumps(LAYOUT), encoding="utf-8")
            bad = copy.deepcopy(LAYOUT)
            bad["elements"][0]["x"] = 400
            (tmp / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
            run = lambda *a: subprocess.run([sys.executable, str(SCRIPTS / "preflight_draft.py"), *a],
                                            capture_output=True, text=True)
            self.assertEqual(run(str(tmp / "t.json"), "--check-target").returncode, 0)
            null_target = copy.deepcopy(TARGET)
            null_target["hard"]["safe_margin_mm"]["value"] = None
            (tmp / "null.json").write_text(json.dumps(null_target), encoding="utf-8")
            blocked = run(str(tmp / "null.json"), "--check-target")
            self.assertEqual(blocked.returncode, 2)
            self.assertIn("BLOCKED", blocked.stderr)
            out = tmp / "a.md"
            ok = run(str(tmp / "t.json"), "--track", "draft-a", "--measures", str(tmp / "a.json"), "-o", str(out))
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn("| H-INSIDE | PASS |", out.read_text(encoding="utf-8"))
            self.assertEqual(run(str(tmp / "t.json"), "--track", "draft-a",
                                 "--measures", str(tmp / "bad.json")).returncode, 1)
            self.assertEqual(run(str(tmp / "t.json"), "--track", "draft-z",
                                 "--measures", str(tmp / "a.json")).returncode, 2)
            measure = subprocess.run([sys.executable, str(SCRIPTS / "measure_render.py"), str(tmp / "t.json")],
                                     capture_output=True, text=True)
            self.assertEqual(measure.returncode, 2)
            invalid_tolerance = subprocess.run(
                [sys.executable, str(SCRIPTS / "measure_render.py"), str(tmp / "a.json"),
                 "--align-tol", "nan"], capture_output=True, text=True, timeout=2)
            self.assertEqual(invalid_tolerance.returncode, 2)
            self.assertIn("BLOCKED", invalid_tolerance.stderr)


if __name__ == "__main__":
    unittest.main()
