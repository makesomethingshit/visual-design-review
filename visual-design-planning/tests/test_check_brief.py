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


def brief(overrides: dict[str, tuple[str, str]] | None = None,
          open_list: list[tuple[str, ...]] | None = None, open_row: str | None = None) -> str:
    overrides = overrides or {}
    open_list = [BUDGET_OPEN] if open_list is None else open_list
    if open_row is None:
        open_row = f"{len(open_list)}건 — 아래 미확인 목록" if open_list else "없음"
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


MIXED = {"예산": ("사용자 확정: 200만 원 / 미확인: 인쇄비 포함 여부", "사용자 확정")}


class CheckBriefTest(unittest.TestCase):
    def problems(self, text: str) -> list[str]:
        return MODULE.check(text)["problems"]

    def test_clean_brief_passes(self) -> None:
        self.assertEqual(self.problems(brief(MIXED)), [])
        with_log = brief(MIXED) + "\n## 변경\n\n| 항목 | 이전 | 이유 |\n| --- | --- | --- |\n| 예산 | 미확인 | 발화 2 |\n"
        self.assertEqual(self.problems(with_log), [])

    def test_rows_and_columns_are_fixed(self) -> None:
        extra = brief(MIXED).replace("| 미확인 | 1건", "| 비고 | 추가 | [추론] | — |\n| 미확인 | 1건", 1)
        self.assertTrue(any("항목 행" in p for p in self.problems(extra)))
        renamed = brief(MIXED).replace("| 항목 | 내용 | 상태 | 근거 |", "| 항목 | 내용 | 상태 |")
        self.assertTrue(any("열" in p for p in self.problems(renamed)))
        short = brief(MIXED).replace("| 목표 | 사용자 확정: 목표 값 | 사용자 확정 | 사용자 발화 1 |", "| 목표 | 미확인 |")
        self.assertTrue(any("칸 수" in p and "목표" in p for p in self.problems(short)))

    def test_handoff_terms_rows_are_required(self) -> None:
        # 1.6.0: 제공 자료·진행·승인·납품·권리 come before 미확인.
        self.assertEqual(ITEMS[-4:], ("제공 자료", "진행·승인", "납품·권리", "미확인"))
        dropped = brief(MIXED).replace("| 진행·승인 | 사용자 확정: 진행·승인 값 | 사용자 확정 | 사용자 발화 1 |\n", "")
        self.assertTrue(any("항목 행" in p for p in self.problems(dropped)))
        approval_open = {**MIXED, "진행·승인": ("미확인: 승인자와 수정 횟수", "미확인")}
        listed = brief(approval_open, [BUDGET_OPEN, ("진행·승인", "승인자와 수정 횟수", "사람에게 질문(의뢰인)", "레벨 2 전")])
        self.assertEqual(self.problems(listed), [])

    def test_escaped_pipe_stays_in_cell(self) -> None:
        piped = {**MIXED, "메시지": ("사용자 확정: 행사명은 A \\| B", "사용자 확정")}
        self.assertEqual(self.problems(brief(piped)), [])

    def test_status_rates_the_written_values(self) -> None:
        weaker = {"예산": ("사용자 확정: 200만 원 / [추론] 인쇄비 별도 / 미확인: 포장재", "사용자 확정")}
        self.assertTrue(any("가장 약한" in p for p in self.problems(brief(weaker))))
        # r6: every row became 미확인 because each had one open part.
        all_open = {"예산": ("사용자 확정: 200만 원 / 미확인: 인쇄비 포함 여부", "미확인")}
        self.assertTrue(any("상태 칸이 미확인" in p for p in self.problems(brief(all_open))))
        empty = {"판단기준": ("미확인: 성공을 무엇으로 볼지", "미확인")}
        self.assertEqual(self.problems(brief({**MIXED, **empty}, [BUDGET_OPEN, ("판단기준", "성공 기준", "사람에게 질문(의뢰인)", "레벨 2 전")])), [])
        equal = {"제약": ("사용자 확정: A2 / [측정/기록] 594×420mm EV-01", "사용자 확정")}
        self.assertEqual(self.problems(brief({**MIXED, **equal})), [])
        only_open = {"예산": ("미확인: 인쇄비 포함 여부", "사용자 확정")}
        self.assertTrue(any("미확인뿐" in p for p in self.problems(brief(only_open))))
        too_weak = {"제약": ("사용자 확정: A2", "[추론]")}
        self.assertTrue(any("다름" in p for p in self.problems(brief({**MIXED, **too_weak}))))
        self.assertTrue(any("상태 값" in p for p in self.problems(brief({"대상": ("x", "확정")}))))

    def test_every_open_part_is_listed(self) -> None:
        # r4/r5 E1-2: the scope was unconfirmed only inside another row.
        scope = {**MIXED, "배경": ("사용자 확정: 단장 예정 / 미확인: 단장 범위(간판·메뉴 포함 여부)", "사용자 확정")}
        self.assertTrue(any(p.startswith("배경:") for p in self.problems(brief(scope))))
        listed = brief(scope, [("배경", "단장 범위(간판·메뉴 포함 여부)", "사람에게 질문(의뢰인)", "지금"), BUDGET_OPEN])
        self.assertEqual(self.problems(listed), [])
        missing_list = brief(MIXED, open_list=[], open_row="1건")
        self.assertTrue(any("없거나 비어" in p for p in self.problems(missing_list)))

    def test_open_list_format(self) -> None:
        bad_item = brief(MIXED, [("단장", "범위", "사람에게 질문", "지금"), BUDGET_OPEN], "2건")
        self.assertTrue(any("1~14행 이름" in p for p in self.problems(bad_item)))
        # A check keyword inside the question does not count as a way to check it.
        bad_way = brief(MIXED, [("예산", "인쇄비 포함 여부(질문 필요)", "확인 예정", "지금")])
        self.assertTrue(any("확인 방법" in p for p in self.problems(bad_way)))
        bad_when = brief(MIXED, [("예산", "인쇄비 포함 여부", "사람에게 질문", "필요")])
        self.assertTrue(any("언제 필요" in p for p in self.problems(bad_when)))
        short_row = brief(MIXED, [("예산", "인쇄비 포함 여부", "사람에게 질문")])
        self.assertTrue(any("미확인 목록 행의 칸 수" in p for p in self.problems(short_row)))
        renamed = brief(MIXED).replace("| 항목 | 무엇 | 확인 방법 | 언제 필요 |", "| 항목 | 내용 | 방법 | 필요 |")
        self.assertTrue(any("미확인 목록의 열" in p for p in self.problems(renamed)))

    def test_commented_out_tables_are_ignored(self) -> None:
        live = brief(MIXED)
        head, _, open_part = live.partition("\n## 미확인 목록")
        hidden = head + "\n<!--\n## 미확인 목록" + open_part + "-->\n"
        self.assertTrue(any("미확인 목록`이 없거나" in p for p in self.problems(hidden)))
        with_old = live + "\n<!--\n## 미확인 목록" + open_part + "-->\n"
        self.assertEqual(self.problems(with_old), [])

    def test_row_12_count_matches_the_list(self) -> None:
        self.assertTrue(any("건수" in p or "맞지 않음" in p for p in self.problems(brief(MIXED, open_row="2건"))))
        self.assertTrue(any("맞지 않음" in p for p in self.problems(brief(MIXED, open_row="아래 참고"))))
        self.assertEqual(self.problems(brief(MIXED, open_row="1건")), [])

    def test_none_left_is_explicit(self) -> None:
        self.assertEqual(self.problems(brief(open_list=[])), [])
        self.assertEqual(self.problems(brief(open_list=[], open_row="해당 없음")), [])
        self.assertTrue(any("`없음`" in p for p in self.problems(brief(open_list=[], open_row=""))))

    def test_cli_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            good, bad = Path(tmp, "good.md"), Path(tmp, "bad.md")
            good.write_text(brief(MIXED), encoding="utf-8")
            bad.write_text(brief(MIXED, open_list=[], open_row="없음"), encoding="utf-8")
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
