"""Render a level 1 design brief (brief-vN.md) as a review page (brief-vN.html).

The Markdown brief stays the source that level 2 reads; this page is what a
person reads to check and sign off the brief. It shows, in this order: the
unknowns that block the next decision (`지금`), the 1~11 items (what, why, for
whom), the 12~14 hand-over terms, the remaining unknowns by when they are
needed, the change log, and a sign-off box. Nothing is added that the brief
does not say. The page is self-contained (no scripts, no external resources).

Run check_brief.py first; this script renders whatever it is given and does
not validate it. Exit 0 when the page is written, 2 when the input cannot be
read (BLOCKED).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_brief  # noqa: E402  (same folder; reuse its table parser and names)

WHAT_ITEMS = check_brief.ITEMS[:11]
TERMS_ITEMS = check_brief.ITEMS[11:-1]
STAGES = (("레벨 2 전", "시안 전에 확인"), ("제작 전", "인쇄·발주 전에 확인"), ("기록만", "판단에 쓰지 않고 기록"))
BADGE = {"사용자 확정": "b-user", "[측정/기록]": "b-rec", "[추론]": "b-int", "[추측]": "b-hyp", "미확인": "b-open"}
PART = re.compile(r"^(사용자 확정|\[측정/기록\]|\[추론\]|\[추측\]|미확인)\s*:?\s*(.*)$")

CSS = """:root{color-scheme:light;--ink:#16201c;--sub:#4a5a54;--muted:#7a8984;--line:#dfe6e2;--paper:#fbfbf8;--card:#fff;--accent:#165855;--accent-soft:#e6f0ec;--warn:#b0632b;--warn-soft:#f8ece2}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.65 "Pretendard","Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif;word-break:keep-all;overflow-wrap:anywhere}
main{max-width:980px;margin:auto;padding:0 24px 72px}
h1,h2,h3{letter-spacing:-.025em;line-height:1.25;margin:0}
p{margin:0 0 .8em}
.cover{padding:56px 0 28px;border-bottom:1px solid var(--line)}
.kicker{font-size:.78rem;font-weight:700;letter-spacing:.14em;color:var(--accent)}
.cover h1{font-size:clamp(1.9rem,4.6vw,3rem);margin:.35em 0 .45em;font-weight:800}
.meta{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:.86rem;color:var(--muted)}
.meta b{color:var(--sub);font-weight:600}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-top:22px}
.stat{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.stat .v{font-size:1.7rem;font-weight:800;color:var(--accent);line-height:1.1}
.stat.open .v{color:var(--warn)}
.stat .l{font-size:.85rem;color:var(--sub);margin-top:4px}
section{padding:40px 0 4px}
.head{display:flex;align-items:baseline;gap:12px;margin-bottom:16px}
.num{font-size:2rem;font-weight:800;color:var(--accent);opacity:.25;line-height:1}
.head h2{font-size:1.4rem}
.lead{color:var(--sub);max-width:70ch}
.now{list-style:none;padding:0;margin:0;display:grid;gap:10px;counter-reset:q}
.now li{counter-increment:q;display:grid;grid-template-columns:40px 1fr;gap:2px 12px;background:var(--warn-soft);border:1px solid #efd6c3;border-radius:12px;padding:14px 16px}
.now li:before{content:counter(q);grid-row:span 2;font-size:1.4rem;font-weight:800;color:var(--warn)}
.now .what{font-weight:700}
.now .how{font-size:.88rem;color:var(--sub)}
.none{color:var(--muted)}
.table-wrap{overflow-x:auto}
table{border-collapse:collapse;width:100%;background:var(--card);font-size:.93rem}
th,td{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{font-size:.8rem;color:var(--muted);font-weight:700;background:#f4f6f4}
td.item{font-weight:700;white-space:nowrap;width:7.5em}
td.src{font-size:.82rem;color:var(--muted);width:11em}
tr.empty td{color:var(--muted)}
.part{display:block;margin:0 0 4px}
.badge{display:inline-block;font-size:.68rem;font-weight:700;border-radius:4px;padding:1px 6px;margin-right:6px;vertical-align:.12em;white-space:nowrap}
.b-rec{background:#e3ece8;color:#165855}.b-int{background:#eae6f4;color:#4b3f7a}.b-hyp{background:var(--warn-soft);color:var(--warn)}.b-user{background:#eef0ee;color:var(--sub)}.b-open{background:#fff;color:var(--warn);border:1px solid var(--warn)}
.stage{margin:18px 0 8px;font-size:1rem}
.stage small{font-weight:400;color:var(--muted);margin-left:6px}
.log{padding-left:1.2em;color:var(--sub)}
.signoff{margin-top:44px;border:2px solid var(--ink);border-radius:14px;padding:20px 22px;break-inside:avoid}
.signoff h2{font-size:1.05rem;margin-bottom:10px}
.signoff dl{display:grid;grid-template-columns:7em 1fr;gap:14px 12px;margin:14px 0 0}
.signoff dt{font-weight:700;color:var(--sub)}
.signoff dd{margin:0;border-bottom:1px solid var(--muted);min-height:1.6em}
.foot{margin-top:28px;font-size:.8rem;color:var(--muted)}
@media print{body{background:#fff}section{break-inside:avoid-page}}"""


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def parts(content: str) -> list[tuple[str, str]]:
    """Split a cell like `사용자 확정: 30만 원 / [추론]: …` into (status, text)."""
    out = []
    for chunk in (c.strip() for c in re.split(r"\s+/\s+", content) if c.strip()):
        match = PART.match(chunk)
        out.append((match.group(1), match.group(2)) if match else ("", chunk))
    return out


def cell(content: str) -> str:
    rendered = []
    for status, text in parts(content):
        badge = f'<span class="badge {BADGE[status]}">{esc(status)}</span>' if status else ""
        rendered.append(f'<span class="part">{badge}{esc(text)}</span>')
    return "".join(rendered) or '<span class="none">—</span>'


def parse(text: str) -> dict:
    # Read only what the checker reads: no comments, no fenced examples.
    text = check_brief.visible_markdown(text)
    lines = text.splitlines()
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), "디자인 브리프")
    meta = []
    for line in lines:
        if line.startswith("|") or line.startswith("## "):
            break
        found = re.match(r"^-\s*([^:：]+)[:：]\s*(.+)$", line)
        if found:
            meta.append((found.group(1).strip(), found.group(2).strip()))
    found = check_brief.tables(text)
    # Same choice as the checker: the table with the contract's columns, so a
    # metadata table above the brief is not rendered as the brief.
    brief_tables = [t for t in found if tuple(t[1]) == check_brief.COLUMNS]
    rows = brief_tables[0][2] if brief_tables else (found[0][2] if found else [])
    open_list = next((t[2] for t in found[1:] if t[0] == check_brief.OPEN_HEADING), [])
    log = []
    if "\n## 변경" in text:
        body = text.split("\n## 변경", 1)[1].split("\n## ", 1)[0]
        log = [l.lstrip("-* ").strip() for l in body.splitlines() if l.strip().startswith(("-", "*"))]
    return {"title": title, "meta": meta, "rows": {r[0]: r for r in rows if len(r) == 4},
            "open": [e for e in open_list if len(e) == 4], "log": log}


def item_table(rows: dict, names: tuple[str, ...]) -> str:
    body = []
    for name in names:
        row = rows.get(name)
        if not row:
            body.append(f'<tr class="empty"><td class="item">{esc(name)}</td><td colspan="3">브리프에 없음</td></tr>')
            continue
        _, content, status, source = row
        cls = ' class="empty"' if status == "미확인" else ""
        badge = f'<span class="badge {BADGE.get(status, "b-user")}">{esc(status)}</span>'
        body.append(f'<tr{cls}><td class="item">{esc(name)}</td><td>{cell(content)}</td>'
                    f'<td>{badge}</td><td class="src">{esc(source)}</td></tr>')
    return ('<div class="table-wrap"><table><thead><tr><th>항목</th><th>내용</th><th>상태</th><th>근거</th>'
            '</tr></thead><tbody>' + "".join(body) + "</tbody></table></div>")


def render(brief: dict, source_name: str) -> str:
    rows, open_list = brief["rows"], brief["open"]
    statuses = [r[2] for n, r in rows.items() if n != "미확인"]
    now = [e for e in open_list if e[3] == "지금"]
    stat = lambda v, l, extra="": f'<div class="stat{extra}"><div class="v">{v}</div><div class="l">{l}</div></div>'
    stats = "".join((
        stat(sum(s in ("사용자 확정", "[측정/기록]") for s in statuses), "확정·기록된 항목"),
        stat(sum(s in ("[추론]", "[추측]") for s in statuses), "해석이 섞인 항목"),
        stat(sum(s == "미확인" for s in statuses), "값이 없는 항목", " open"),
        stat(len(open_list), f"미확인 (지금 {len(now)}건)", " open"),
    ))
    meta = "".join(f"<span><b>{esc(k)}</b> {esc(v)}</span>" for k, v in brief["meta"])
    now_html = ("<ol class=\"now\">" + "".join(
        f'<li><span class="what"><span class="badge b-open">{esc(e[0])}</span>{esc(e[1])}</span>'
        f'<span class="how">{esc(e[2])}</span></li>' for e in now) + "</ol>") if now else \
        '<p class="none">다음 판단을 막는 미확인은 없습니다.</p>'
    later = []
    for stage, hint in STAGES:
        entries = [e for e in open_list if e[3] == stage]
        if not entries:
            continue
        trs = "".join(f'<tr><td class="item">{esc(e[0])}</td><td>{esc(e[1])}</td><td>{esc(e[2])}</td></tr>' for e in entries)
        later.append(f'<h3 class="stage">{esc(stage)} <small>{esc(hint)} · {len(entries)}건</small></h3>'
                     '<div class="table-wrap"><table><thead><tr><th>항목</th><th>무엇</th><th>확인 방법</th></tr>'
                     f"</thead><tbody>{trs}</tbody></table></div>")
    later_html = "".join(later) or '<p class="none">남은 미확인이 없습니다.</p>'
    log_html = ("<section id=\"changes\"><div class=\"head\"><span class=\"num\">05</span><h2>바뀐 것</h2></div>"
                "<ul class=\"log\">" + "".join(f"<li>{esc(l)}</li>" for l in brief["log"]) + "</ul></section>") if brief["log"] else ""
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(brief["title"])} · 브리프 검수</title>
<style>
{CSS}
</style>
</head>
<body><main>
<header class="cover" id="cover">
<p class="kicker">DESIGN BRIEF · 검수용</p>
<h1>{esc(brief["title"])}</h1>
<div class="meta">{meta}<span><b>원본</b> {esc(source_name)}</span></div>
<div class="stats">{stats}</div>
</header>
<section id="now"><div class="head"><span class="num">01</span><h2>먼저 정할 것</h2></div>
<p class="lead">답이 없으면 다음 판단으로 넘어갈 수 없는 것입니다. 위에서부터 차례로 정합니다.</p>
{now_html}
</section>
<section id="what"><div class="head"><span class="num">02</span><h2>무엇을, 왜, 누구에게</h2></div>
{item_table(rows, WHAT_ITEMS)}
</section>
<section id="terms"><div class="head"><span class="num">03</span><h2>주고받는 조건</h2></div>
<p class="lead">의뢰인이 넘길 자료, 시안을 정하는 방법, 납품과 권리입니다.</p>
{item_table(rows, TERMS_ITEMS)}
</section>
<section id="later"><div class="head"><span class="num">04</span><h2>남은 확인</h2></div>
{later_html}
</section>
{log_html}
<section class="signoff" id="signoff"><h2>검수</h2>
<p class="lead">위 내용이 의뢰와 맞는지 확인하고, 고칠 것은 아래에 적어 주세요.</p>
<dl><dt>확인한 사람</dt><dd></dd><dt>날짜</dt><dd></dd><dt>고칠 것</dt><dd></dd></dl>
</section>
<p class="foot">이 페이지는 {esc(source_name)}에서 만든 검수용 화면입니다. 내용을 고칠 때는 원본 브리프를 다음 버전으로 쓰고 다시 만듭니다.</p>
</main></body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path, help="brief-vN.md")
    parser.add_argument("-o", "--output", type=Path, help="output path (default: same name with .html)")
    args = parser.parse_args(argv)
    output = args.output or args.brief.with_suffix(".html")
    try:
        page = render(parse(args.brief.read_text(encoding="utf-8")), args.brief.name)
        output.write_text(page, encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "BLOCKED", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps({"status": "WRITTEN", "output": str(output)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
