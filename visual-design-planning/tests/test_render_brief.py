"""Tests for scripts/render_brief.py (brief review page)."""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "render_brief.py"
sys.path.insert(0, str(ROOT / "scripts"))
SPEC = importlib.util.spec_from_file_location("render_brief", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_check_brief import BUDGET_OPEN, JUDGE_OPEN, brief  # noqa: E402

NOW = ("결과물", "간판까지 범위에 드는지", "사람에게 질문(의뢰인)", "지금")


class RenderBriefTest(unittest.TestCase):
    def page(self, text: str) -> str:
        return MODULE.render(MODULE.parse(text), "brief-v1.md")

    def test_sections_in_order_and_self_contained(self) -> None:
        page = self.page(brief({"판단기준": ("—", "미확인")}, [NOW, JUDGE_OPEN, BUDGET_OPEN]))
        ids = re.findall(r'<(?:header|section)[^>]*\bid="([a-z]+)"', page)
        self.assertEqual(ids, ["cover", "now", "what", "terms", "later", "signoff"])
        self.assertNotIn("<script", page)
        self.assertNotRegex(page, r"(?:src|href)=\"https?:")

    def test_now_items_come_first_in_list_order(self) -> None:
        second = ("대상", "먼저 오게 할 손님", "사람에게 질문(의뢰인)", "지금")
        page = self.page(brief(open_list=[NOW, second, BUDGET_OPEN]))
        now = page.split('id="now"', 1)[1].split("</section>", 1)[0]
        self.assertLess(now.index("간판까지"), now.index("먼저 오게 할 손님"))
        self.assertNotIn("인쇄비", now)
        later = page.split('id="later"', 1)[1].split("</section>", 1)[0]
        self.assertIn("제작 전", later)
        self.assertIn("인쇄비", later)

    def test_terms_rows_are_separate_from_what_rows(self) -> None:
        page = self.page(brief())
        what = page.split('id="what"', 1)[1].split("</section>", 1)[0]
        terms = page.split('id="terms"', 1)[1].split("</section>", 1)[0]
        self.assertIn("판단기준", what)
        self.assertNotIn("진행·승인", what)
        for name in ("제공 자료", "진행·승인", "납품·권리"):
            self.assertIn(name, terms)

    def test_values_are_escaped_and_status_parts_badged(self) -> None:
        page = self.page(brief({"메시지": ("사용자 확정: <b>A</b> / [추론]: 신청 유도", "[추론]")}))
        self.assertIn("&lt;b&gt;A&lt;/b&gt;", page)
        self.assertIn('<span class="badge b-int">[추론]</span>신청 유도', page)

    def test_change_log_is_shown_when_present(self) -> None:
        page = self.page(brief() + "\n## 변경\n\n- 예산: 미확인 → 200만 원(발화 2)\n")
        self.assertIn('id="changes"', page)
        self.assertIn("200만 원(발화 2)", page)

    def test_hidden_sections_are_not_shown(self) -> None:
        page = self.page(brief() + "<!--\n## 변경\n\n- 예산: 이전 초안의 잘못된 500만 원\n-->\n")
        self.assertNotIn("500만 원", page)
        self.assertNotIn('id="changes"', page)
        fenced = self.page(brief() + "\n```\n## 변경\n\n- 예시 변경\n```\n")
        self.assertNotIn("예시 변경", fenced)

    def test_metadata_table_above_the_brief_is_not_rendered_as_the_brief(self) -> None:
        # Codex review: the checker accepts a meta table first; so must the renderer.
        page = self.page("| 항목 | 값 |\n| --- | --- |\n| 의뢰인 | 책방 |\n\n" + brief())
        what = page.split('id="what"', 1)[1].split("</section>", 1)[0]
        self.assertNotIn("브리프에 없음", what)
        self.assertIn("목표 값", what)

    def test_cli_writes_next_to_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp, "brief-v1.md")
            source.write_text(brief(), encoding="utf-8")
            run = lambda *a: subprocess.run([sys.executable, str(SCRIPT), *a], capture_output=True, text=True, encoding="utf-8")
            result = run(str(source))
            self.assertEqual(result.returncode, 0)
            self.assertTrue(Path(tmp, "brief-v1.html").is_file())
            blocked = run(str(Path(tmp, "missing.md")))
            self.assertEqual(blocked.returncode, 2)
            self.assertEqual(json.loads(blocked.stderr)["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
