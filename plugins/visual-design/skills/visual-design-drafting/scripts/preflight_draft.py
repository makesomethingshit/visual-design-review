"""Check one draft's measures against drafts/15-aesthetic.json.

Two kinds of rows come out:

- hard predicates H(L): inside the canvas, no unallowed overlap, safe margin,
  minimum text size per role, required roles present. A FAIL here means the
  draft breaks a constraint that came from level 1 or level 3, and the exit
  code is 1. Without the physical canvas size the mm/pt checks are UNVERIFIED,
  never PASS.
- axis targets u(L): where the measured value sits against the track's target
  (IN / BELOW / ABOVE, or for a relative target, whether it is lower/higher
  than the named peer track). These say whether the draft sits where the
  person chose to put it on that axis. They are not a quality score, and they
  do not fail the run unless --strict-axes is given.

Usage:
  preflight_draft.py TARGET --check-target
  preflight_draft.py TARGET --track draft-a --measures draft-a/measures.json \
      [--peer draft-b=draft-b/measures.json] [-o draft-a/preflight.md] [--strict-axes]

A layout.json may be given wherever a measures file is expected; it is
measured first. Exit 0 pass, 1 a hard predicate (or, with --strict-axes, an
axis target) failed, 2 the target or an input cannot be used (BLOCKED).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_render  # noqa: E402  (same folder)

AXES = measure_render.AXES
STATUSES = ("CANDIDATE", "DETERMINED")
RELATIVE = {"lt": "<", "gt": ">"}
KINDS = measure_render.KINDS
MAX_DIFFERENCE_AXES = 2
HARD_KEYS = ("safe_margin_mm", "min_text_pt", "required_roles", "allowed_overlaps",
             "min_margin_ratio", "max_alignment_lines", "max_colors")


def _source(value, label, errors):
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{label}: source is required (C-xx, DEL-xx, brief row, level 3 ID, or NEW: reason)")


def _hard_value(spec, label, errors):
    if not isinstance(spec, dict) or "value" not in spec:
        errors.append(f"{label}: expected {{\"value\": ..., \"source\": ...}}")
        return None
    _source(spec.get("source"), label, errors)
    value = spec["value"]
    if value is None:
        errors.append(f"{label}.value must not be null")
        return None
    return value


def check_target(target) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for a 15-aesthetic.json object."""
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(target, dict):
        return ["target must be a JSON object"], warnings
    if target.get("version") != 1:
        errors.append("version must be 1")

    hard = target.get("hard", {})
    if not isinstance(hard, dict):
        errors.append("hard must be an object")
        hard = {}
    for key in hard:
        if key not in HARD_KEYS:
            errors.append(f"hard.{key}: unknown predicate")
    if "safe_margin_mm" in hard:
        value = _hard_value(hard["safe_margin_mm"], "hard.safe_margin_mm", errors)
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0):
            errors.append("hard.safe_margin_mm.value must be a non-negative number")
    for key, kind in (("min_margin_ratio", float), ("max_alignment_lines", int), ("max_colors", int)):
        if key in hard:
            value = _hard_value(hard[key], f"hard.{key}", errors)
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))
                                      or value < 0 or (kind is int and value != int(value))):
                errors.append(f"hard.{key}.value must be a non-negative {'integer' if kind is int else 'number'}")
    if "min_text_pt" in hard:
        roles = hard["min_text_pt"]
        if not isinstance(roles, dict) or not roles:
            errors.append("hard.min_text_pt must map role -> {value, source}")
        else:
            for role, spec in roles.items():
                value = _hard_value(spec, f"hard.min_text_pt.{role}", errors)
                if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0):
                    errors.append(f"hard.min_text_pt.{role}.value must be a positive number")
    if "required_roles" in hard:
        value = _hard_value(hard["required_roles"], "hard.required_roles", errors)
        if value is not None and (not isinstance(value, list) or not all(isinstance(v, str) and v for v in value)):
            errors.append("hard.required_roles.value must be a list of role names")
    if "allowed_overlaps" in hard:
        value = _hard_value(hard["allowed_overlaps"], "hard.allowed_overlaps", errors)
        if value is not None and (not isinstance(value, list) or not all(
                isinstance(p, list) and len(p) == 2 and all(k in KINDS for k in p) for p in value)):
            errors.append("hard.allowed_overlaps.value must be a list of [kind, kind] pairs")

    tracks = target.get("tracks")
    if not isinstance(tracks, dict) or not tracks:
        errors.append("tracks must name at least one draft track")
        return errors, warnings
    for name, track in tracks.items():
        if not isinstance(track, dict):
            errors.append(f"tracks.{name} must be an object")
            continue
        axes = track.get("axes", {})
        if not isinstance(axes, dict):
            errors.append(f"tracks.{name}.axes must be an object")
            continue
        for axis, spec in axes.items():
            label = f"tracks.{name}.axes.{axis}"
            if axis not in AXES:
                errors.append(f"{label}: unknown axis (computed axes: {', '.join(AXES)})")
                continue
            if not isinstance(spec, dict):
                errors.append(f"{label} must be an object")
                continue
            status = spec.get("status")
            if status not in STATUSES:
                errors.append(f"{label}: status must be CANDIDATE or DETERMINED")
            if status == "DETERMINED" and not spec.get("decided_by"):
                errors.append(f"{label}: DETERMINED needs decided_by (the person and the 40-selection entry)")
            _source(spec.get("source"), label, errors)
            has_range = "min" in spec or "max" in spec
            has_relative = "relative" in spec
            if has_range == has_relative:
                errors.append(f"{label}: give either min/max or relative+than")
                continue
            if has_range:
                for bound in ("min", "max"):
                    if bound in spec and (isinstance(spec[bound], bool) or not isinstance(spec[bound], (int, float))):
                        errors.append(f"{label}.{bound} must be a number")
                if isinstance(spec.get("min"), (int, float)) and isinstance(spec.get("max"), (int, float)) \
                        and spec["min"] > spec["max"]:
                    errors.append(f"{label}: min is greater than max")
            else:
                if spec.get("relative") not in RELATIVE:
                    errors.append(f"{label}.relative must be lt or gt")
                than = spec.get("than")
                if than == name or than not in tracks:
                    errors.append(f"{label}.than must name another track in this file")
        rated = track.get("rated", [])
        if not isinstance(rated, list):
            errors.append(f"tracks.{name}.rated must be a list")
        else:
            for i, item in enumerate(rated):
                if not isinstance(item, dict) or not item.get("axis") or not item.get("position"):
                    errors.append(f"tracks.{name}.rated[{i}] needs axis and position (words, not a score)")
                elif any(isinstance(v, (int, float)) and not isinstance(v, bool) for v in item.values()):
                    errors.append(f"tracks.{name}.rated[{i}]: rated axes take words from the person, not numbers")

    # Drafts compared side by side may differ on at most two computed axes.
    names = list(tracks)
    if len(names) >= 2 and not errors:
        def key(spec):
            return {k: v for k, v in spec.items() if k not in ("status", "source", "decided_by", "note")}
        differing = set()
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                axes_a, axes_b = tracks[a].get("axes", {}), tracks[b].get("axes", {})
                for axis in set(axes_a) | set(axes_b):
                    if axis not in axes_a or axis not in axes_b or key(axes_a[axis]) != key(axes_b[axis]):
                        differing.add(axis)
        if len(differing) > MAX_DIFFERENCE_AXES:
            errors.append("tracks differ on %d computed axes (%s); compared drafts differ on 1~2"
                          % (len(differing), ", ".join(sorted(differing))))
        if not differing and not any(tracks[n].get("rated") for n in names):
            warnings.append("tracks do not differ on any axis; A/B would be the same draft")
    return errors, warnings


def _load_measures(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "elements" in data:
        return measure_render.measure(measure_render.load_layout(data))
    if not isinstance(data, dict) or "u" not in data or "facts" not in data:
        raise measure_render.LayoutError("not a measures or layout file")
    return data


def preflight(target: dict, track: str, measures: dict, peers: dict) -> list[dict]:
    rows = []
    hard = target.get("hard", {})
    facts = measures["facts"]
    physical = measures["canvas"].get("physical_width_mm")

    rows.append({"check": "H-INSIDE", "result": "FAIL" if facts["outside"] else "PASS",
                 "value": ", ".join(facts["outside"]) or "모두 캔버스 안", "rule": "캔버스 밖으로 나간 요소 없음",
                 "source": "기본"})

    allowed = {tuple(sorted(p)) for p in hard.get("allowed_overlaps", {}).get("value", [])}
    bad = [o for o in facts["overlaps"] if tuple(sorted(o["kinds"])) not in allowed]
    rows.append({"check": "H-OVERLAP", "result": "FAIL" if bad else "PASS",
                 "value": ", ".join(f"{o['a']}×{o['b']}" for o in bad) or "허용 밖 겹침 없음",
                 "rule": "허용: " + (", ".join("×".join(p) for p in sorted(allowed)) or "없음"),
                 "source": hard.get("allowed_overlaps", {}).get("source", "기본")})

    if "safe_margin_mm" in hard:
        need = hard["safe_margin_mm"]["value"]
        sides = measures["detail"].get("margin_sides_mm")
        if not physical or not sides:
            result, value = "UNVERIFIED", "실제 판형(physical_width_mm) 없음"
        else:
            low = {k: v for k, v in sides.items() if v < need}
            result = "FAIL" if low else "PASS"
            value = ", ".join(f"{k} {v}mm" for k, v in low.items()) or f"최소 {min(sides.values())}mm"
        rows.append({"check": "H-MARGIN", "result": result, "value": value,
                     "rule": f"네 변 ≥ {need}mm", "source": hard["safe_margin_mm"]["source"]})

    for role, spec in sorted(hard.get("min_text_pt", {}).items()):
        items = [t for t in facts["text"] if t["role"] == role]
        if not items:
            result, value = "UNVERIFIED", "이 역할의 텍스트 없음"
        elif not physical:
            result, value = "UNVERIFIED", "실제 판형(physical_width_mm) 없음"
        else:
            low = [t for t in items if t["pt"] < spec["value"]]
            result = "FAIL" if low else "PASS"
            value = ", ".join(f"{t['id']} {t['pt']}pt" for t in low) or f"최소 {min(t['pt'] for t in items)}pt"
        rows.append({"check": f"H-MINSIZE {role}", "result": result, "value": value,
                     "rule": f"≥ {spec['value']}pt", "source": spec["source"]})

    for key, fact, label, rule in (
            ("min_margin_ratio", "margin_ratio", "H-MARGIN-RATIO", "≥"),
            ("max_alignment_lines", "alignment_lines", "H-ALIGN-LINES", "≤"),
            ("max_colors", "color_count", "H-COLORS", "≤")):
        if key not in hard:
            continue
        need, value = hard[key]["value"], facts.get(fact)
        if value is None:
            result, shown = "UNVERIFIED", "측정값 없음" + (" (--image 필요)" if fact == "color_count" else "")
        else:
            ok = value >= need if rule == "≥" else value <= need
            result, shown = ("PASS" if ok else "FAIL"), str(value)
        rows.append({"check": label, "result": result, "value": shown,
                     "rule": f"{rule} {need}", "source": hard[key]["source"]})

    if "required_roles" in hard:
        present = set(measures.get("roles", []))
        missing = [r for r in hard["required_roles"]["value"] if r not in present]
        rows.append({"check": "H-ROLES", "result": "FAIL" if missing else "PASS",
                     "value": ", ".join(missing) or "모두 있음",
                     "rule": ", ".join(hard["required_roles"]["value"]),
                     "source": hard["required_roles"]["source"]})

    axes = target["tracks"][track].get("axes", {})
    pixel_form_axes = {"u1_density", "u2_asymmetry", "u2b_offset"}
    for axis in AXES:
        if axis not in axes:
            continue
        spec = axes[axis]
        value = measures["u"].get(axis)
        tag = f"{spec['status']} · {spec['source']}"
        if value is None:
            reason = measures.get("missing", {}).get(axis, "측정 불가")
            rows.append({"check": f"U {axis}", "result": "NO_VALUE", "value": reason,
                         "rule": "-", "source": tag})
            continue
        if "relative" in spec:
            peer = peers.get(spec["than"])
            sign = RELATIVE[spec["relative"]]
            if peer is None or peer["u"].get(axis) is None:
                result, rule = "NO_PEER", f"{sign} {spec['than']} (측정값 없음)"
            elif axis in pixel_form_axes:
                source = measures.get("coordinate_detail", {}).get("form_source", "boxes")
                peer_source = peer.get("coordinate_detail", {}).get("form_source", "boxes")
                if source != "pixels" or peer_source != "pixels":
                    result = "BLOCKED"
                    rule = f"{sign} {spec['than']} (두 트랙 모두 pixel form 측정 필요)"
                else:
                    other = peer["u"][axis]
                    ok = value < other if spec["relative"] == "lt" else value > other
                    result, rule = ("IN" if ok else "OUT"), f"{sign} {spec['than']} ({other})"
            else:
                other = peer["u"][axis]
                ok = value < other if spec["relative"] == "lt" else value > other
                result, rule = ("IN" if ok else "OUT"), f"{sign} {spec['than']} ({other})"
        else:
            low, high = spec.get("min"), spec.get("max")
            if low is not None and value < low:
                result = "BELOW"
            elif high is not None and value > high:
                result = "ABOVE"
            else:
                result = "IN"
            rule = f"{'' if low is None else low} ~ {'' if high is None else high}"
        rows.append({"check": f"U {axis}", "result": result, "value": str(value),
                     "rule": rule, "source": tag})
    return rows


def render(track: str, rows: list[dict]) -> str:
    out = [f"# 프리플라이트 · {track}", "",
           "H는 제약 위반 여부, U는 사람이 정한 축 위치와의 차이다. U는 품질 점수가 아니다.", "",
           "| 검사 | 결과 | 측정 | 기준 | 출처 |", "| --- | --- | --- | --- | --- |"]
    for r in rows:
        out.append(f"| {r['check']} | {r['result']} | {r['value']} | {r['rule']} | {r['source']} |")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("target", type=Path, help="drafts/15-aesthetic.json")
    parser.add_argument("--check-target", action="store_true", help="only validate the target file")
    parser.add_argument("--track", help="track name in the target, e.g. draft-a")
    parser.add_argument("--measures", type=Path, help="measures.json (or layout.json) of that track")
    parser.add_argument("--peer", action="append", default=[], metavar="TRACK=PATH",
                        help="measures of another track, for relative targets")
    parser.add_argument("-o", "--output", type=Path, help="write the Markdown report here")
    parser.add_argument("--strict-axes", action="store_true", help="exit 1 when an axis target is missed")
    args = parser.parse_args(argv)

    try:
        target = json.loads(args.target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"BLOCKED: {args.target}: {exc}", file=sys.stderr)
        return 2
    errors, warnings = check_target(target)
    for w in warnings:
        print(f"WARNING: {w}", file=sys.stderr)
    if errors:
        for e in errors:
            print(f"BLOCKED: {e}", file=sys.stderr)
        return 2
    if args.check_target:
        print("OK: target is usable")
        return 0
    if not args.track or not args.measures:
        print("BLOCKED: --track and --measures are required", file=sys.stderr)
        return 2
    if args.track not in target["tracks"]:
        print(f"BLOCKED: track {args.track} is not in the target", file=sys.stderr)
        return 2
    try:
        measures = _load_measures(args.measures)
        peers = {}
        for item in args.peer:
            name, _, path = item.partition("=")
            if not name or not path:
                raise measure_render.LayoutError(f"--peer {item}: expected TRACK=PATH")
            peers[name] = _load_measures(Path(path))
    except (OSError, json.JSONDecodeError, measure_render.LayoutError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2

    rows = preflight(target, args.track, measures, peers)
    report = render(args.track, rows)
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")
    blocked = any(r["result"] == "BLOCKED" for r in rows)
    failed = any(r["result"] == "FAIL" for r in rows)
    missed = args.strict_axes and any(r["result"] in ("BELOW", "ABOVE", "OUT") for r in rows)
    return 2 if blocked else (1 if failed or missed else 0)


if __name__ == "__main__":
    sys.exit(main())
