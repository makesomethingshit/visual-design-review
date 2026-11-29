"""Mechanical checks for a level 1 review report (review-vN.html).

Checks section order, the cover classes that level 2 reads (`.problem`,
`.summary`, `.meta`), leftover template comments and placeholders, claim-tag
names and variant spellings, footnote links with evidence IDs and grades,
evidence IDs against evidence-index.md, and the adoption section's basis line
and five fields. Markup inside HTML comments is ignored, except that leftover
template guidance comments are reported. It does not judge the quality of the analysis.

Prints a JSON result. Exit 0 for PASS, 1 for FAIL, 2 when the input cannot be
read (BLOCKED).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

SECTIONS = ("cover", "situation", "methods", "insights", "reframe",
            "directions", "next", "adoption", "appendix")
OPTIONAL = {"adoption"}
TAGS = ("[측정/기록]", "[추론]", "[추측]", "사용자 확정")
VARIANTS = ("(측정/기록)", "(추론)", "(추측)", "[기록]", "[측정]", "[해석]",
            "[가설]", "(기록)", "(해석)", "(가설)")
HANDOFF_FIELDS = ("채택 방향", "필요 결과물", "근거 ID", "제작 제약", "남은 쟁점")
# The level 2 intake reads the cover's problem, summary (first 1~2 sentences of
# the agreed answer) and meta (reference brief, run path) while loading the handoff.
COVER_CLASSES = ("problem", "summary", "meta")
SUMMARY_MIN = 20
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
             "meta", "source", "track", "wbr"}
TEMPLATE_COMMENT = re.compile(
    r"<!--\s*(?:제목|근거가 지지하는|첫 1~2문장|값|무엇을 몇|방법 카드 이름|이 분석이|"
    r"고른 이유|인라인 SVG|결론|주장|근거와 각주|단, |재정의가|어떻게 하면|원칙이 어디서|"
    r"방향 이름|개념 한 문장|출처, 날짜|방법 → 이유|수치가 말하는|의뢰 대상이)")
# Matched against decoded text, so the template's &lt;run-id&gt; appears as <run-id>.
PLACEHOLDER = re.compile(r"\{[A-Za-z가-힣_]{1,20}\}|<run-id>|brief-vN\.md|DIR-xx|EV-xx")
EV = re.compile(r"\bEV-\d{2,}\b")
# Anything the page would fetch over the network: src, stylesheet or other <link>
# hrefs, CSS url() and @import.
EXTERNAL = re.compile(r"""\bsrc\s*=\s*["']?(?:https?:)?//|<link\b[^>]*\bhref\s*=\s*["']?(?:https?:)?//"""
                      r"""|url\(\s*["']?(?:https?:)?//|@import\s+(?:url\()?\s*["']?(?:https?:)?//""", re.I)
FN_REF = re.compile(r"""\bhref\s*=\s*["']?#(fn\d+)\b""")
WINDOW = 240
BLOCK = re.compile(r"<(p|li|tr|figcaption|dd|blockquote|h[1-6])\b")


def claim_blocks(body: str, start: int, end: int) -> list[str]:
    """Every paragraph, list item or table row that encloses a claim tag,
    innermost first, so a source in another cell of the same row counts.

    Falls back to a fixed window only when the tag sits in no such block.
    """
    blocks = []
    for match in reversed(list(BLOCK.finditer(body, 0, start))):
        tag = match.group(1)
        close = body.find(f"</{tag}>", end)
        if close != -1 and body.find(f"</{tag}>", match.end(), start) == -1:
            blocks.append(body[match.start():close])
    return blocks or [body[max(0, start - WINDOW):end + WINDOW]]


def visible_text(fragment: str) -> str:
    fragment = re.sub(r"<!--.*?-->", " ", fragment, flags=re.S)
    fragment = re.sub(r"<(script|style)\b.*?</\1>", " ", fragment, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", fragment))


def elements_with_class(fragment: str, name: str) -> list[str]:
    """Inner markup of every element whose class list contains `name`."""
    found = []
    for match in re.finditer(r"<([a-zA-Z][a-zA-Z0-9]*)\b([^>]*)>", fragment):
        classes = re.search(r"""\bclass\s*=\s*["']([^"']*)["']""", match.group(2))
        if not classes or name not in classes.group(1).split():
            continue
        tag = match.group(1).lower()
        if tag in VOID_TAGS:
            found.append("")
            continue
        # Follow nesting so a child with the same tag does not end the element.
        depth, close = 1, -1
        for inner in re.finditer(rf"<(/?){tag}\b[^>]*>", fragment[match.end():], flags=re.I):
            depth += -1 if inner.group(1) else 1
            if depth == 0:
                close = match.end() + inner.start()
                break
        found.append(fragment[match.end():close] if close != -1 else fragment[match.end():])
    return found


def check(page: str, evidence: str | None = None) -> dict:
    problems: list[str] = []
    raw = page.split("<body", 1)[-1]
    for match in TEMPLATE_COMMENT.finditer(raw):
        problems.append(f"템플릿 주석이 남아 있음: {match.group(0)[:30]}")
    # Commented-out markup (such as the template's disabled adoption section)
    # is not part of the report, so every structural check below ignores it.
    body = re.sub(r"<!--.*?-->", " ", raw, flags=re.S)

    found = [s for s in re.findall(r"""<(?:section|header)\b[^>]*\bid\s*=\s*["']?([a-z]+)\b""", body)
             if s in SECTIONS]
    expected = [s for s in SECTIONS if s in found or s not in OPTIONAL]
    if found != expected:
        problems.append(f"절 순서·누락: 기대 {expected}, 실제 {found}")

    cover_match = re.search(r"<header\b[^>]*\bid\s*=\s*[\"']?cover\b.*?</header>", body, flags=re.S)
    cover = cover_match.group(0) if cover_match else ""
    for name in COVER_CLASSES:
        texts = [visible_text(item).strip() for item in elements_with_class(cover, name)]
        texts = [text for text in texts if text]
        if not texts:
            problems.append(f"표지에 채워진 .{name}이(가) 없음: 레벨 2가 인계 때 표지의 이 요소를 읽는다")
        elif name == "summary" and min(len(text) for text in texts) < SUMMARY_MIN:
            problems.append(f"표지 .summary가 너무 짧음({min(len(text) for text in texts)}자): "
                            "합의한 질문에 대한 답과 판단을 바꿀 한계를 1~2문장으로 쓴다")

    text = visible_text(body)
    for match in sorted(set(PLACEHOLDER.findall(text))):
        problems.append(f"자리표시가 남아 있음: {match}")
    for variant in VARIANTS:
        if variant in text:
            problems.append(f"태그 변형 표기: {variant} (정해진 이름: {', '.join(TAGS)})")
    for badge in re.findall(r"""<span\b[^>]*\bclass\s*=\s*["']?badge\b[^>]*>(.*?)</span>""", body, flags=re.S):
        label = visible_text(badge).strip()
        if label not in TAGS:
            problems.append(f"배지 이름이 태그와 다름: {label}")
    whole = re.sub(r"<!--.*?-->", " ", page, flags=re.S)
    if re.search(r"<script\b", whole, flags=re.I) or EXTERNAL.search(whole):
        problems.append("스크립트나 외부 자원이 있음")

    refs = sorted(set(re.findall(FN_REF, body)), key=lambda x: int(x[2:]))
    notes = {}
    for attrs, note in re.findall(r"<li\b([^>]*)>(.*?)</li>", body, flags=re.S):
        note_id = re.search(r"""\bid\s*=\s*["']?(fn\d+)\b""", attrs)
        if note_id:
            notes[note_id.group(1)] = note
    for ref in refs:
        if ref not in notes:
            problems.append(f"각주 참조에 대응하는 각주가 없음: #{ref}")
    for note_id, note in notes.items():
        note_text = visible_text(note)
        if not EV.search(note_text):
            problems.append(f"각주에 근거 ID가 없음: {note_id}")
        if not re.search(r"등급\s*:?\s*[ABCD](?![A-Za-z])|(?<![A-Za-z])[ABCD]\s*등급", note_text):
            problems.append(f"각주에 근거 등급이 없음: {note_id}")

    for match in re.finditer(re.escape("[측정/기록]"), body):
        # A value computed only from what the user said cites 사용자 확정
        # instead of an evidence entry (report-format.md, computed values).
        if not any(re.search(FN_REF, around) or EV.search(around)
                   or "사용자 확정" in visible_text(around)
                   for around in claim_blocks(body, match.start(), match.end())):
            line = visible_text(body[max(0, match.start() - 80):match.end()]).strip()
            problems.append(f"[측정/기록]과 같은 문단·항목·행에 각주·근거 ID·사용자 확정 출처가 없음: …{line[-60:]}")

    if evidence is not None:
        known = set(EV.findall(evidence))
        for ev in sorted(set(EV.findall(text)) - known):
            problems.append(f"근거 색인에 없는 근거 ID: {ev}")

    adoption = re.search(r"""<section\b[^>]*\bid\s*=\s*["']?adoption\b.*?</section>""", body, flags=re.S)
    if adoption:
        block = adoption.group(0)
        if not re.search(r"기준 브리프:\s*brief-v\d+\.md", visible_text(block)):
            problems.append("채택 절에 기준 브리프 줄이 없음")
        fields = tuple(visible_text(h).strip() for h in re.findall(r"<h3\b[^>]*>(.*?)</h3>", block, flags=re.S))
        if fields != HANDOFF_FIELDS:
            problems.append(f"채택 절 필드가 계약과 다름: {list(fields)}")

    return {"status": "FAIL" if problems else "PASS", "problems": problems,
            "counts": {"sections": len(found), "footnotes": len(notes), "footnote_refs": len(refs),
                       "measured_tags": text.count("[측정/기록]")}}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="review-vN.html")
    parser.add_argument("--evidence", type=Path, help="evidence-index.md of the same run")
    args = parser.parse_args(argv)
    try:
        page = args.report.read_text(encoding="utf-8")
        evidence = args.evidence.read_text(encoding="utf-8") if args.evidence else None
        if "<html" not in page.lower():
            raise ValueError("report is not an HTML document")
        result = check(page, evidence)
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "BLOCKED", "error": str(exc)}, ensure_ascii=False),
              file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
