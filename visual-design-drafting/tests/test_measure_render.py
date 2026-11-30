"""Unit tests for measure_render.py and preflight_draft.py."""
from __future__ import annotations

import copy
import json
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
        "draft-a": {"axes": {"density": {"relative": "lt", "than": "draft-b",
                                         "status": "CANDIDATE", "source": "NEW: U-02"}},
                    "rated": [{"axis": "인상", "position": "조용함", "decided_by": None}]},
        "draft-b": {"axes": {"density": {"relative": "gt", "than": "draft-a",
                                         "status": "CANDIDATE", "source": "NEW: U-02"}}},
    },
}


def measured(layout=LAYOUT):
    return measure_render.measure(measure_render.load_layout(copy.deepcopy(layout)))


class MeasureTests(unittest.TestCase):
    def test_axes_match_hand_computation(self):
        m = measured()
        axes = m["axes"]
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
        self.assertAlmostEqual(m["axes"]["density"], (3600 + 3600 - 900) / 10000)
        self.assertEqual(len(m["facts"]["overlaps"]), 1)

    def test_balance_offset_has_direction(self):
        layout = {"canvas": {"width": 100, "height": 100, "unit": "px"},
                  "elements": [{"id": "a", "kind": "shape", "role": "a", "x": 0, "y": 0, "w": 20, "h": 100}]}
        m = measured(layout)
        self.assertEqual(m["detail"]["balance_offset"], {"x": -0.8, "y": 0.0})
        self.assertLess(m["axes"]["balance"], 0.5)

    def test_symmetry_is_mirror_overlap(self):
        def layout(*boxes):
            return {"canvas": {"width": 100, "height": 100, "unit": "px"},
                    "elements": [{"id": str(i), "kind": "shape", "role": "r", "x": x, "y": y, "w": w, "h": h}
                                 for i, (x, y, w, h) in enumerate(boxes)]}
        centred = measured(layout((30, 10, 40, 20)))
        self.assertEqual(centred["axes"]["symmetry"], 1.0)
        # left half only: no overlap with its mirror
        self.assertEqual(measured(layout((0, 0, 50, 100)))["axes"]["symmetry"], 0.0)
        # balanced but not symmetric: a big box on the left, a long thin one on the right
        lopsided = measured(layout((10, 40, 20, 20), (60, 45, 40, 10)))
        self.assertLess(lopsided["axes"]["symmetry"], 0.5)
        self.assertGreater(lopsided["axes"]["balance"], 0.9)

    def test_values_without_enough_input_are_null_not_zero(self):
        layout = {"canvas": {"width": 100, "height": 100, "unit": "px"},
                  "elements": [{"id": "t", "kind": "text", "role": "t", "x": 10, "y": 10, "w": 50, "h": 10, "font_size": 12}]}
        axes = measured(layout)["axes"]
        for axis in ("alignment", "scale_contrast", "spacing"):
            self.assertIsNone(axes[axis], axis)

    def test_pt_needs_physical_width(self):
        layout = copy.deepcopy(LAYOUT)
        self.assertAlmostEqual(measured(layout)["facts"]["text"][0]["pt"], round(48 * 72 / 25.4, 4))
        del layout["canvas"]["physical_width_mm"]
        self.assertIsNone(measured(layout)["facts"]["text"][0]["pt"])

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

    def test_determined_needs_a_person(self):
        target = copy.deepcopy(TARGET)
        target["tracks"]["draft-a"]["axes"]["density"]["status"] = "DETERMINED"
        self.assertTrue(any("decided_by" in e for e in preflight_draft.check_target(target)[0]))

    def test_tracks_may_differ_on_two_axes_at_most(self):
        target = copy.deepcopy(TARGET)
        for axis in ("margin", "balance"):
            target["tracks"]["draft-a"]["axes"][axis] = {"min": 0.1, "status": "CANDIDATE", "source": "NEW: x"}
        errors = preflight_draft.check_target(target)[0]
        self.assertTrue(any("differ on 3" in e for e in errors), errors)

    def test_rated_axes_take_words_not_numbers(self):
        target = copy.deepcopy(TARGET)
        target["tracks"]["draft-a"]["rated"] = [{"axis": "인상", "position": "조용함", "score": 7}]
        self.assertTrue(preflight_draft.check_target(target)[0])

    def test_relative_target_must_name_another_track(self):
        target = copy.deepcopy(TARGET)
        target["tracks"]["draft-a"]["axes"]["density"]["than"] = "draft-a"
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
        self.assertEqual(self.rows(peers={"draft-b": measured(dense)})["U density"]["result"], "IN")
        self.assertEqual(self.rows(dense, peers={"draft-b": measured()})["U density"]["result"], "OUT")
        self.assertEqual(self.rows()["U density"]["result"], "NO_PEER")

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


if __name__ == "__main__":
    unittest.main()
