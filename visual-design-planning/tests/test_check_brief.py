"""Tests for scripts/check_brief.py (mechanical brief checks)."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_brief.py"
SPEC = importlib.util.spec_from_file_location("check_brief", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

ITEMS = MODULE.ITEMS
BUDGET_OPEN = ("예산", "인쇄비가 200만 원에 포함되는지", "사람에게 질문(의뢰인)", "제작 전")
JUDGE_OPEN = ("판단기준", "성공을 무엇으로 판단할지", "사람에게 질문(의뢰인)", "레벨 2 전")
NO_JUDGE = {"판단기준": ("—", "미확인")}


def brief(overrides: dict[str, tuple[str, str]] | None = None,
          open_list: list[tuple[str, ...]] | None = None, open_row: str | None = None) -> str:
    overrides = overrides or {}
    open_list = [BUDGET_OPEN] if open_list is None else open_list
    if open_row is None:
        open_row = f"{len(open_list)}건 — 아래 목록" if open_list else "없음"
    rows = []
    for name in ITEMS[:-1]:
        content, status = overrides.get(name, (f"사용자 확정: {name} 값", "사용자 확정"))
        rows.append(f"| {name} | {content} | {status} | 사용자 발화 1 |")
    rows.append(f"| 미확인 | {open_row} | 미확인 | — |")
    text = "# 브리프 v1\n\n| 항목 | 내용 | 상태 | 근거 |\n| --- | --- | --- | --- |\n" + "\n".join(rows) + "\n"
    if open_list:
        text += "\n## 미확인 목록\n\n| 항목 | 무엇 | 확인 방법 | 언제 필요 |\n| --- | --- | --- | --- |\n"
        text += "".join("| " + " | ".join(entry) + " |\n" for entry in open_list)
    return text


def open_table(*entries: tuple[str, ...]) -> str:
    return ("\n## 미확인 목록\n\n| 항목 | 무엇 | 확인 방법 | 언제 필요 |\n| --- | --- | --- | --- |\n"
            + "".join("| " + " | ".join(e) + " |\n" for e in entries))


class CheckBriefTest(unittest.TestCase):
    def problems(self, text: str) -> list[str]:
        return MODULE.check(text)["problems"]

    def test_clean_brief_passes(self) -> None:
        self.assertEqual(self.problems(brief()), [])
        with_log = brief() + "\n## 변경\n\n| 항목 | 이전 | 이유 |\n| --- | --- | --- |\n| 예산 | 미확인 | 발화 2 |\n"
        self.assertEqual(self.problems(with_log), [])

    def test_rows_and_columns_are_fixed(self) -> None:
        extra = brief().replace("| 미확인 | 1건", "| 비고 | 추가 | [추론] | — |\n| 미확인 | 1건", 1)
        self.assertTrue(any("항목 행" in p for p in self.problems(extra)))
        renamed = brief().replace("| 항목 | 내용 | 상태 | 근거 |", "| 항목 | 내용 | 상태 |")
        self.assertTrue(any("열" in p for p in self.problems(renamed)))
        short = brief().replace("| 목표 | 사용자 확정: 목표 값 | 사용자 확정 | 사용자 발화 1 |", "| 목표 | 값 |")
        self.assertTrue(any("칸 수" in p and "목표" in p for p in self.problems(short)))

    def test_handoff_terms_rows_are_required(self) -> None:
        # 1.6.0: 제공 자료·진행·승인·납품·권리 come before 미확인.
        self.assertEqual(ITEMS[-4:], ("제공 자료", "진행·승인", "납품·권리", "미확인"))
        dropped = brief().replace("| 진행·승인 | 사용자 확정: 진행·승인 값 | 사용자 확정 | 사용자 발화 1 |\n", "")
        self.assertTrue(any("항목 행" in p for p in self.problems(dropped)))
        approver = ("진행·승인", "시안을 보고 최종 결정하는 사람", "사람에게 질문(의뢰인)", "레벨 2 전")
        self.assertEqual(self.problems(brief({"진행·승인": ("—", "미확인")}, [approver, BUDGET_OPEN])), [])

    def test_escaped_pipe_stays_in_cell(self) -> None:
        piped = {"메시지": ("사용자 확정: 행사명은 A \\| B", "사용자 확정")}
        self.assertEqual(self.problems(brief(piped)), [])

    def test_status_rates_the_written_values(self) -> None:
        weaker = {"예산": ("사용자 확정: 200만 원 / [추론]: 디자인비만으로 보인다", "사용자 확정")}
        self.assertTrue(any("가장 약한" in p for p in self.problems(brief(weaker))))
        equal = {"제약": ("사용자 확정: A2 / [측정/기록] 594×420mm EV-01", "사용자 확정")}
        self.assertEqual(self.problems(brief(equal)), [])
        too_weak = {"제약": ("사용자 확정: A2", "[추론]")}
        self.assertTrue(any("다름" in p for p in self.problems(brief(too_weak))))
        # A row with a value is not marked 미확인 (r6: every row became 미확인).
        valued_open = {"예산": ("사용자 확정: 200만 원", "미확인")}
        self.assertTrue(any("상태 칸이 미확인" in p for p in self.problems(brief(valued_open))))
        # A row with no value is 미확인, never raised to 사용자 확정.
        raised = {"판단기준": ("—", "사용자 확정")}
        self.assertTrue(any("적힌 값이 없는데" in p for p in self.problems(brief(raised, [JUDGE_OPEN, BUDGET_OPEN]))))
        self.assertTrue(any("상태 값" in p for p in self.problems(brief({"대상": ("x", "확정")}))))

    def test_unknowns_are_written_once(self) -> None:
        # 1.7.0: the content cell holds known values only.
        in_cell = {"예산": ("사용자 확정: 200만 원 / 미확인: 인쇄비 포함 여부", "사용자 확정")}
        self.assertTrue(any("내용 칸에 미확인" in p for p in self.problems(brief(in_cell))))

    def test_every_empty_row_is_listed(self) -> None:
        self.assertTrue(any(p.startswith("판단기준:") for p in self.problems(brief(NO_JUDGE))))
        self.assertEqual(self.problems(brief(NO_JUDGE, [JUDGE_OPEN, BUDGET_OPEN])), [])
        missing_list = brief(NO_JUDGE, open_list=[], open_row="1건")
        self.assertTrue(any("없거나 비어" in p for p in self.problems(missing_list)))

    def test_open_list_format(self) -> None:
        bad_item = brief(open_list=[("단장", "범위", "사람에게 질문", "지금"), BUDGET_OPEN])
        self.assertTrue(any("1~14행 이름" in p for p in self.problems(bad_item)))
        # A check keyword inside the question does not count as a way to check it.
        bad_way = brief(open_list=[("예산", "인쇄비 포함 여부(질문 필요)", "확인 예정", "지금")])
        self.assertTrue(any("확인 방법" in p for p in self.problems(bad_way)))
        bad_when = brief(open_list=[("예산", "인쇄비 포함 여부", "사람에게 질문", "필요")])
        self.assertTrue(any("언제 필요" in p for p in self.problems(bad_when)))
        short_row = brief(open_list=[("예산", "인쇄비 포함 여부", "사람에게 질문")])
        self.assertTrue(any("미확인 목록 행의 칸 수" in p for p in self.problems(short_row)))
        renamed = brief().replace("| 항목 | 무엇 | 확인 방법 | 언제 필요 |", "| 항목 | 내용 | 방법 | 필요 |")
        self.assertTrue(any("미확인 목록의 열" in p for p in self.problems(renamed)))

    def test_open_list_is_ordered_by_when_needed(self) -> None:
        now = ("결과물", "간판까지 범위에 드는지", "사람에게 질문(의뢰인)", "지금")
        self.assertEqual(self.problems(brief(open_list=[now, JUDGE_OPEN, BUDGET_OPEN])), [])
        self.assertTrue(any("순서" in p for p in self.problems(brief(open_list=[BUDGET_OPEN, now, JUDGE_OPEN]))))

    def test_commented_out_tables_are_ignored(self) -> None:
        hidden = brief(NO_JUDGE, open_list=[], open_row="없음") + "<!--" + open_table(JUDGE_OPEN) + "-->\n"
        self.assertTrue(any("없거나 비어" in p for p in self.problems(hidden)))
        with_old = brief() + "<!--" + open_table(BUDGET_OPEN) + "-->\n"
        self.assertEqual(self.problems(with_old), [])

    def test_fenced_examples_are_ignored(self) -> None:
        for fence in ("```", "~~~~"):
            example = brief() + f"\n{fence}markdown" + open_table(BUDGET_OPEN) + f"{fence}\n"
            self.assertEqual(self.problems(example), [], fence)
        hidden = brief(NO_JUDGE, open_list=[], open_row="없음") + "\n```" + open_table(JUDGE_OPEN) + "```\n"
        self.assertTrue(any("없거나 비어" in p for p in self.problems(hidden)))

    def test_last_row_count_matches_the_list(self) -> None:
        self.assertTrue(any("맞지 않음" in p for p in self.problems(brief(open_row="2건"))))
        self.assertTrue(any("맞지 않음" in p for p in self.problems(brief(open_row="아래 참고"))))
        self.assertEqual(self.problems(brief(open_row="1건")), [])

    def test_none_left_is_explicit(self) -> None:
        self.assertEqual(self.problems(brief(open_list=[])), [])
        self.assertEqual(self.problems(brief(open_list=[], open_row="해당 없음")), [])
        self.assertTrue(any("`없음`" in p for p in self.problems(brief(open_list=[], open_row=""))))

    def test_cli_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            good, bad = Path(tmp, "good.md"), Path(tmp, "bad.md")
            good.write_text(brief(), encoding="utf-8")
            bad.write_text(brief(NO_JUDGE, open_list=[], open_row="없음"), encoding="utf-8")
            run = lambda *a: subprocess.run([sys.executable, str(SCRIPT), *a], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(run(str(good)).returncode, 0)
            result = run(str(bad))
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["status"], "FAIL")
            blocked = run(str(Path(tmp, "missing.md")))
            self.assertEqual(blocked.returncode, 2)
            self.assertEqual(json.loads(blocked.stderr)["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
