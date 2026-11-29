"""Mechanical checks for a level 1 design brief (brief-vN.md).

Checks the fixed 15-row table (item names, order, columns), the status values,
and that each row's status is the weakest status of the values written in it
(`미확인` only when the row has no value).

Content cells hold known values only. Every value starts with its status prefix
(`사용자 확정:`, `[측정/기록]`, `[추론]`, `[추측]`), so a cell cannot pass by
carrying an unlabelled value such as `확인 필요`. Each value is backed by the
`근거` column: a user statement needs the utterance number, a record needs an
`EV-xx` id. Unknowns are written once, in the open list, ordered by when they
are needed. It then checks the open-question list under `## 미확인 목록`: one row
per unconfirmed part, with the item it belongs to, what is unknown, how to check
it and when it is needed. Every row with an unconfirmed part must have a list
row, and the last row gives the count (`N건`) or `없음`. It does not judge the
content itself.

Prints a JSON result. Exit 0 for PASS, 1 for FAIL, 2 when the input cannot be
read (BLOCKED).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ITEMS = ("목표", "배경", "대상", "메시지", "결과물", "환경", "필수조건", "제약",
         "일정", "예산", "판단기준", "제공 자료", "진행·승인", "납품·권리", "미확인")
COLUMNS = ("항목", "내용", "상태", "근거")
STATUSES = ("미확인", "[추측]", "[추론]", "[측정/기록]", "사용자 확정")
# Weakest first; a record and a user statement are equally strong.
RANK = {"미확인": 0, "[추측]": 1, "[추론]": 2, "[측정/기록]": 3, "사용자 확정": 3}
OPEN_HEADING = "## 미확인 목록"
OPEN_COLUMNS = ("항목", "무엇", "확인 방법", "언제 필요")
CHECK_WAYS = ("사람에게 질문", "기존 자료 조사")
WHEN = ("지금", "레벨 2 전", "제작 전", "기록만")
NONE_VALUES = ("없음", "해당 없음")
NO_VALUE = ("", "—", "-")
# Every value carries the status it was written under. Values from different
# sources are joined with `/`, each part starting with its own prefix.
VALUE_PREFIX = re.compile(r"^(?:사용자 확정:|\[측정/기록\]:?|\[추론\]:?|\[추측\]:?)[ \t]*\S")
# Words that mark a value as still unknown; those belong in the open list only.
# Phrases are matched as phrases; single words only as whole words, so a
# confirmed name (김미정) or constraint (추후 수정 없음) is not taken as unknown.
UNCONFIRMED = re.compile(
    r"확인\s*(?:필요|예정|해야)|추후\s*(?:확인|결정|안내|협의)|\bTBD\b|알\s*수\s*없"
    r"|(?<![가-힣])(?:미정|미확정|모름|확인\s*중)(?:이다|입니다|임|이며)?(?![가-힣])",
    re.IGNORECASE)
# Spellings that are not the status names. A value must use the exact names.
VARIANTS = ("[기록]", "[측정]", "[해석]", "[가설]", "[사용자 확정]", "(기록)",
            "(해석)", "(가설)", "(추론)", "(추측)", "(측정/기록)")
UTTERANCE = re.compile(r"(?:발화|턴|질문|답변)\s*\d+|\d+\s*(?:번째\s*)?(?:발화|턴|질문|답변)")
EVIDENCE = re.compile(r"\bEV-\d{2,}\b")


def cells(line: str) -> list[str]:
    """Split a Markdown table row on unescaped pipes; `\\|` stays in the cell."""
    line = line.strip()
    line = line[1:] if line.startswith("|") else line
    line = line[:-1] if line.endswith("|") and not line.endswith("\\|") else line
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]


def visible_markdown(text: str) -> str:
    """The brief as a reader sees it: no HTML comments, no fenced code blocks.

    Examples inside comments or code fences are not part of the brief.
    """
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    kept, fence = [], None
    for line in text.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker and (fence is None or marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence)):
            fence = None if fence else marker.group(1)
            continue
        if fence is None:
            kept.append(line)
    return "\n".join(kept)


def tables(text: str) -> list[tuple[str, list[str], list[list[str]]]]:
    """Every Markdown table with the last `##` heading above it."""
    found, heading, lines = [], "", []

    def flush() -> None:
        if len(lines) >= 2:
            rows = [cells(l) for l in lines[1:] if not re.fullmatch(r"[\s|:-]+", l)]
            found.append((heading, cells(lines[0]), rows))
        lines.clear()

    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            lines.append(line)
            continue
        flush()
        if line.startswith("## "):
            heading = line.strip()
    flush()
    return found


def statuses_in(content: str) -> list[str]:
    return [s for s in STATUSES if s in content]


def check(text: str) -> dict:
    problems: list[str] = []
    found = tables(visible_markdown(text))
    # The brief is the table with the contract's columns, so a meta table above
    # it does not turn every row into an error.
    brief_tables = [t for t in found if tuple(t[1]) == COLUMNS]
    if not brief_tables and found:
        header, rows = found[0][1], found[0][2]
        problems.append(f"표의 열이 계약과 다름: 기대 {list(COLUMNS)}, 실제 {header}")
    else:
        header, rows = (brief_tables[0][1], brief_tables[0][2]) if brief_tables else ([], [])
        if len(brief_tables) > 1:
            problems.append("브리프 표가 둘 이상임: 15행 표는 하나만 둔다")
    for row in rows:
        if len(row) != len(COLUMNS):
            problems.append(f"행의 칸 수가 {len(COLUMNS)}이 아님: {row[0] or '(빈 항목)'} ({len(row)}칸)")
    names = [r[0] for r in rows]
    if tuple(names) != ITEMS:
        problems.append(f"항목 행이 계약과 다름: 기대 {list(ITEMS)}, 실제 {names}")
    by_name = {r[0]: r for r in rows if len(r) == len(COLUMNS)}

    open_items: list[str] = []
    for name in ITEMS[:-1]:
        row = by_name.get(name)
        if not row:
            continue
        content, status, basis = row[1], row[2], row[3]
        if status not in STATUSES:
            problems.append(f"{name}: 상태 값이 정해진 이름이 아님: {status}")
            continue
        # Unknowns live only in the open list; a row without any value is
        # 미확인 and its open question is listed below.
        if content.strip() in NO_VALUE:
            if status != "미확인":
                problems.append(f"{name}: 적힌 값이 없는데 상태 칸이 {status}임")
            open_items.append(name)
            continue
        if status == "미확인":
            problems.append(f"{name}: 적힌 값이 있는데 상태 칸이 미확인임: 미확인 부분은 미확인 목록에만 두고 이 행의 상태는 적힌 값의 가장 약한 상태를 따른다")
        if "미확인" in content:
            problems.append(f"{name}: 내용 칸에 미확인을 적음: 모르는 것은 `{OPEN_HEADING}`에만 적는다")
        for phrase in sorted({m.group(0) for m in UNCONFIRMED.finditer(content)}):
            problems.append(f"{name}: 내용 칸에 미확정 표현 `{phrase}`를 적음: 모르는 것은 `{OPEN_HEADING}`에만 적는다")
        for variant in VARIANTS:
            if variant in content:
                problems.append(f"{name}: 상태 이름의 변형 표기 `{variant}`: 정해진 이름 {list(STATUSES)}만 쓴다")
        # A value that does not say which status it was written under cannot be
        # checked against the status column, the weakness order or the evidence.
        if not VALUE_PREFIX.match(content.strip()):
            problems.append(f"{name}: 내용 칸이 상태 접두어로 시작하지 않음(`사용자 확정:`·`[측정/기록]`·`[추론]`·`[추측]`): {content.strip()[:24]}")
        # The message row records what the client wants to say, never copy.
        # A quoted sentence the client did not give is a copy candidate.
        if name == "메시지":
            for piece in re.split(r"\s+/\s+", content.strip()):
                if re.match(r"\[(?:추론|추측)\]", piece) and re.search(r"[\"'“”‘’「」『』]", piece):
                    problems.append(f"메시지: 해석으로 따옴표 문구를 적음(문구 후보는 만들지 않는다): {piece[:30]}")
        # Values from different sources are joined with a spaced ` / `; every
        # piece names its own status, so an unlabelled guess cannot ride along
        # behind a confirmed value. An unspaced slash (A3/A4, 12/12) is part of
        # a value.
        for segment in re.split(r"\s+/\s+", content.strip())[1:]:
            segment = segment.strip()
            if not VALUE_PREFIX.match(segment):
                problems.append(f"{name}: ` / `로 나눈 값 조각이 상태 접두어로 시작하지 않음: {segment[:24]}")
        present = [st for st in statuses_in(content) if st != "미확인"]
        if status == "미확인":
            pass
        elif present:
            weakest = min(present, key=RANK.get)
            if RANK[status] != RANK[weakest]:
                problems.append(f"{name}: 상태 칸 {status}가 적힌 값의 가장 약한 상태 {weakest}와 다름")
        else:
            problems.append(f"{name}: 적힌 값에 상태 접두어가 없는데 상태 칸이 {status}임")
        # Every value is traceable to what it came from.
        if basis.strip() in NO_VALUE:
            problems.append(f"{name}: 근거 칸이 비었음: `사용자 확정:`이면 몇 번째 발화인지, `[측정/기록]`이면 EV-xx를 적는다")
        else:
            if "사용자 확정" in content and not UTTERANCE.search(basis):
                problems.append(f"{name}: 사용자 확정 값의 근거에 몇 번째 발화인지(예: 발화 2)가 없음: {basis.strip()[:24]}")
            if "[측정/기록]" in content and not EVIDENCE.search(basis):
                problems.append(f"{name}: 측정/기록 값의 근거에 EV-xx가 없음: {basis.strip()[:24]}")

    lists = [t for t in found[1:] if t[0] == OPEN_HEADING]
    entries: list[list[str]] = []
    if len(lists) > 1:
        problems.append(f"`{OPEN_HEADING}` 표가 둘 이상임")
    if lists:
        _, open_header, entries = lists[0]
        if tuple(open_header) != OPEN_COLUMNS:
            problems.append(f"미확인 목록의 열이 계약과 다름: 기대 {list(OPEN_COLUMNS)}, 실제 {open_header}")
    for entry in entries:
        if len(entry) != len(OPEN_COLUMNS):
            problems.append(f"미확인 목록 행의 칸 수가 {len(OPEN_COLUMNS)}이 아님: {' | '.join(entry)[:40]}")
            continue
        item, what, way, when = entry
        if item not in ITEMS[:-1]:
            problems.append(f"미확인 목록의 항목이 브리프 1~{len(ITEMS) - 1}행 이름이 아님: {item}")
        if not what:
            problems.append(f"미확인 목록에 무엇이 비었는지가 없음: {item}")
        if not any(way.startswith(w) for w in CHECK_WAYS):
            problems.append(f"미확인 목록의 확인 방법이 `사람에게 질문`·`기존 자료 조사`로 시작하지 않음: {item} — {way[:30]}")
        if when not in WHEN:
            problems.append(f"미확인 목록의 언제 필요가 {list(WHEN)} 가운데 하나가 아님: {item} — {when}")
    order = [WHEN.index(e[3]) for e in entries if len(e) == len(OPEN_COLUMNS) and e[3] in WHEN]
    if order != sorted(order):
        problems.append(f"미확인 목록이 `언제 필요` 순서({' → '.join(WHEN)})가 아님")
    listed = {e[0] for e in entries if e}
    for name in open_items:
        if name not in listed:
            problems.append(f"{name}: 미확인 부분이 `{OPEN_HEADING}`에 없음")

    open_row = by_name.get("미확인", ["", "", ""])[1]
    if entries:
        count = re.fullmatch(r"(\d+)건(?:\s*[—-].*)?", open_row)
        if not count or int(count.group(1)) != len(entries):
            problems.append(f"{len(ITEMS)}번 미확인 행이 목록 수와 맞지 않음: `{open_row}` (목록 {len(entries)}건)")
    elif open_items:
        problems.append(f"다른 행에 미확인이 있는데 `{OPEN_HEADING}`이 없거나 비어 있음")
    elif open_row not in NONE_VALUES:
        problems.append(f"남은 미확인이 없으면 {len(ITEMS)}번 미확인 행은 `없음`이다")
    return {"status": "FAIL" if problems else "PASS", "problems": problems,
            "counts": {"rows": len(rows), "open_entries": len(entries)}}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path, help="brief-vN.md")
    args = parser.parse_args(argv)
    try:
        result = check(args.brief.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "BLOCKED", "error": str(exc)}, ensure_ascii=False),
              file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
