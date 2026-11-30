# 미학 목표 계약 (`15-aesthetic.json`)

A/B 시안이 어느 축에서 어떻게 다른지, 지켜야 할 제약이 무엇인지를 시안을 만들기 전에 한 파일로 정한다. 시안을 만든 뒤에는 렌더를 재서(`measure_render.py`) 이 파일과 대조한다(`preflight_draft.py`). 축 정의는 [미학 축 정의](../aesthetic-axes.md)에 있다.

## 파일과 순서

| 파일 | 만드는 때 | 만드는 것 |
| --- | --- | --- |
| `drafts/15-aesthetic.json` | `10-intake.md` 판정 뒤, `20-translation.md` 전 | 사람과 정한 제약·차이 축 |
| `drafts/draft-a/layout.json` | 시안 렌더 뒤 | `scripts/extract_layout.js` 또는 같은 형식을 쓰는 도구 |
| `drafts/draft-a/measures.json` | `layout.json` 뒤 | `scripts/measure_render.py` |
| `drafts/draft-a/preflight.md` | `measures.json` 뒤 | `scripts/preflight_draft.py` |

## `15-aesthetic.json`

```json
{
  "version": 1,
  "hard": {
    "safe_margin_mm": {"value": 10, "source": "C-02"},
    "min_text_pt": {"body": {"value": 9, "source": "C-03"}},
    "required_roles": {"value": ["title", "date", "place"], "source": "DEL-01"},
    "allowed_overlaps": {"value": [["text", "image"]], "source": "DIR-01"}
  },
  "tracks": {
    "draft-a": {
      "axes": {
        "density": {"relative": "lt", "than": "draft-b", "status": "CANDIDATE",
                    "source": "NEW: 정보 밀도를 차이 축으로 둠 (U-02)"}
      },
      "rated": [{"axis": "인상", "position": "조용하고 여백이 큼", "decided_by": null}]
    },
    "draft-b": {
      "axes": {
        "density": {"relative": "gt", "than": "draft-a", "status": "CANDIDATE",
                    "source": "NEW: 정보 밀도를 차이 축으로 둠 (U-02)"}
      },
      "rated": [{"axis": "인상", "position": "빽빽하고 정보가 먼저 보임", "decided_by": null}]
    }
  }
}
```

### `hard` (제약 H)

| 키 | 값 | 검사 |
| --- | --- | --- |
| (항상) | — | `H-INSIDE` 캔버스 밖 요소 없음, `H-OVERLAP` 허용 밖 겹침 없음 |
| `safe_margin_mm` | 네 변 최소 여백(mm) | `H-MARGIN` |
| `min_text_pt` | 역할 → 최소 글자 크기(pt) | `H-MINSIZE <역할>` |
| `required_roles` | 반드시 있어야 할 역할 | `H-ROLES` |
| `allowed_overlaps` | 겹쳐도 되는 종류 쌍(`text`·`image`·`shape`) | `H-OVERLAP`의 예외 |

- 모든 값에 `source`가 있어야 한다: `C-xx`·`DEL-xx`·`DIR-xx`, 브리프 행, 레벨 3 ID. 근거가 없으면 `NEW: 이유`로 적고 사람에게 확인한다. 최소 글자 크기 같은 값을 레벨 2가 발명하지 않는다.
- mm·pt 검사는 `layout.json`에 실제 판형 폭(`physical_width_mm`)이 있을 때만 판정한다. 없으면 `UNVERIFIED`이고 `PASS`가 아니다.

### `tracks` (축 목표 u)

- 트랙 이름은 `10-intake.md`의 시안 트랙(`draft-a`, `draft-b`, 필요 시 `draft-c`)을 쓴다.
- 계산 축 목표는 둘 중 하나로 적는다.
  - 상대 목표 `{"relative": "lt"|"gt", "than": "<다른 트랙>"}`: 기본값. 절대 수치를 발명하지 않고 "A가 B보다 밀도가 낮다"만 정한다.
  - 범위 `{"min": .., "max": ..}`: 참고 작업을 같은 방식으로 잰 값이나 사람이 준 값이 있을 때만. `source`에 그 출처를 적는다.
- `status`는 `CANDIDATE` 또는 `DETERMINED`다. `DETERMINED`는 사람이 고른 뒤에만 쓰고 `decided_by`에 사람과 `40-selection.md`의 항목을 적는다.
- 비교하는 트랙끼리 목표가 다른 계산 축은 1~2개다. 3개 이상이면 검사가 막는다. 차이 축은 레벨 2 §3.1의 차이 축과 같은 것이다.
- `rated`는 평가 축이다. `position`에 사람이 쓴 말을 적고 숫자를 넣지 않는다.

## `layout.json`

```json
{
  "canvas": {"width": 420, "height": 594, "unit": "px", "physical_width_mm": 420},
  "elements": [
    {"id": "title", "kind": "text", "role": "title", "x": 40, "y": 39, "w": 234.14, "h": 53, "font_size": 48},
    {"id": "photo", "kind": "image", "role": "photo", "x": 40, "y": 200, "w": 340, "h": 240}
  ]
}
```

- 좌표·크기·`font_size`는 모두 캔버스와 같은 단위다. `physical_width_mm`이 있으면 그 비율로 mm·pt를 계산한다.
- `kind`는 `text`·`image`·`shape`, `text`는 `font_size`가 필요하다. `ink`(0~1, 기본 1)는 균형 가중치다.
- HTML 시안은 아트보드에 `data-canvas`(실제 폭이 있으면 `data-width-mm`), 요소에 `data-role`을 달고 `extract_layout.js`를 페이지에서 실행해 얻는다. 텍스트 상자는 조판된 줄의 범위다.

## 명령

```bash
python3 scripts/preflight_draft.py drafts/15-aesthetic.json --check-target
python3 scripts/measure_render.py drafts/draft-a/layout.json -o drafts/draft-a/measures.json
python3 scripts/preflight_draft.py drafts/15-aesthetic.json --track draft-a \
  --measures drafts/draft-a/measures.json --peer draft-b=drafts/draft-b/measures.json \
  -o drafts/draft-a/preflight.md
```

종료 코드: 0 통과, 1 제약 위반(`--strict-axes`이면 축 목표 이탈도), 2 입력을 쓸 수 없음(BLOCKED).

## 결과를 읽는 법

- `H-*`가 `FAIL`이면 시안을 고치거나, 제약이 틀렸으면 사람에게 확인한다. 조용히 제약을 바꾸지 않는다.
- `U <축>`이 `IN`이면 시안이 정한 위치에 있다는 뜻이고, `BELOW`·`ABOVE`·`OUT`이면 아니라는 뜻이다. 어느 쪽도 좋고 나쁨이 아니다. 이탈하면 시안을 옮기거나, 사람이 그 위치가 더 낫다고 하면 목표를 고치고 `40-selection.md`에 남긴다.
- 프리플라이트 결과는 `30-evidence-map.md`의 `verification`에 `TOOL_APPLIED`로 옮길 수 있다. 렌더를 눈으로 확인한 것(`OUTPUT_INSPECTED`)을 대신하지 않는다.
