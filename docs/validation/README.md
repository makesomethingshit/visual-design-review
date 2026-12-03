# 검증 기록 색인

각 파일은 작성 당시의 범위와 한계를 그대로 보존한 기록이다. 새 검증은 기존 파일을 덮어쓰지 않고 `<주제>-<YYYY-MM-DD>.md` 이름으로 추가한다. 정적 검사 통과를 실제 모델 행동이나 출력 품질의 합격으로 확대하지 않는다.

## 리뷰 스킬 버전 검증

| 기록 | 범위 |
| --- | --- |
| [review-v1.0.1-2026-10-18.md](review-v1.0.1-2026-10-18.md) | v1.0.1 F1–F3 후속 완료. 리뷰 스킬의 현재 검증 상태 |
| [review-v1.0.1-initial-2026-10-18.md](review-v1.0.1-initial-2026-10-18.md) | v1.0.1 초기 검증. 행동 합격 보류 당시 기록 |
| [review-v1.0.0-2026-10-18.md](review-v1.0.0-2026-10-18.md) | v1.0.0 구조·설치·출처 검증 |

평가 입력·원문·해시는 [리뷰 평가 기록](../../visual-design-review/tests/evaluation/README.md)에 있다.

## 레벨 1 기획 스킬

| 기록 | 범위 |
| --- | --- |
| [level1-eval-2026-11-27.md](level1-eval-2026-11-27.md) | E1~E4 실행 평가 r1~r8 (Claude 실행·판정, 대상 모델 아님, r4~r8은 네트워크 허용) |
| [brief-practice-research-2026-11-29.md](brief-practice-research-2026-11-29.md) | 실제 디자인 브리프·PRD·발주 문서 조사와 브리프 미확인 목록 형식 결정 (기획 1.5.0) |
| [aesthetic-axis-sources-2026-12-01.md](aesthetic-axis-sources-2026-12-01.md) | 레벨 2 계산 축의 원문 확보·식 대조와 12축 분류 경쟁 가설 (시안 0.3.0) |
| [aesthetic-gyeol-prior-work-2026-12-04.md](aesthetic-gyeol-prior-work-2026-12-04.md) | "결"의 어휘(Kobayashi 이미지 스케일, 의미 미분·감성공학)와 결의 유사도(Garces, Saleh, ALADIN, StyleBabel) 선행연구, 조작 축과의 역할 분담 |
| [aesthetic-axis-method.md](aesthetic-axis-method.md) | 미학 축 연구 방법: 주장 단계(L0~L4), 탐색·확인 세트 분리, 사전 등록, 자극 조작 점검, 다수 판정자 쌍 비교와 표본 크기, 분석·채택 기준, 축별 현재 위치 |
| [aesthetic-axis-formulas-2026-12-01.md](aesthetic-axis-formulas-2026-12-01.md) | 축 15개의 경쟁 가설을 구현 가능한 식으로 정의한 문서(공통 정의, 가설별 식, 상수 표, 겨루는 순서) |
| [aesthetic-axis-hypotheses-2026-12-01.md](aesthetic-axis-hypotheses-2026-12-01.md) | 축 15개마다 선행 연구(지각 판단으로 검증된 식)를 조사하고 경쟁 수식 가설 2~3개와 가설이 갈리는 쌍, 직관 비교의 판정 기준을 정한 문서 |
| [aesthetic-axis-discovery-2026-12-01.md](aesthetic-axis-discovery-2026-12-01.md) | 라벨 없이 재현성·퍼짐·비중복으로 새 축 후보 6개(채도, 명도 대비, 색상 분포, 연속 톤, 경계 방향, 바탕 명도)를 고른 기록 |
| [aesthetic-axis-validity-2026-12-01.md](aesthetic-axis-validity-2026-12-01.md) | 변수 하나만 바꾼 합성 포스터 500장으로 u1~u8이 자기 변수를 따라 움직이는지 본 실험. 8개 통과, u4 연속값으로 변경, u4·u5 계단형, u7b와 굵기 연동 |
| [aesthetic-pilot-2026-12-01.md](aesthetic-pilot-2026-12-01.md) | MoMA 포스터 12장과 한국 스튜디오(슬기와 민, 일상의실천) 6장에 미학 좌표를 적용한 파일럿. 상자 기반 좌표의 한계와 다음 수정 |
| [level1-html-report-2026-11-27.md](level1-html-report-2026-11-27.md) | HTML 검토 보고서와 분석 기준 확인 실행 2회, 샘플과 블라인드 비교 (분식 키오스크) |

## 설치·배포

| 기록 | 범위 |
| --- | --- |
| [install-routing-2026-10-19.md](install-routing-2026-10-19.md) | PR #3 설치 후 네이티브 라우팅 (`install-routing-2026-10-19.jsonl` 원문) |
| [install-macos-2026-10-19.md](install-macos-2026-10-19.md) | macOS 설치·업데이트 |
| [installer-ancestor-2026-10-23.md](installer-ancestor-2026-10-23.md) | 설치 경로의 심볼릭 링크 상위 디렉터리 회귀 |
| [plugin-distribution-2026-10-26.md](plugin-distribution-2026-10-26.md) | Codex 플러그인 배포 경로 |

## 리뷰 스크립트·지식 계약

| 기록 | 범위 |
| --- | --- |
| [pdf-preflight-2026-10-23.md](pdf-preflight-2026-10-23.md) | PDF preflight 검사 |
| [repair-artifacts-2026-10-23.md](repair-artifacts-2026-10-23.md) | 실제 파일 기반 before/after 검사 (`repair-artifacts-2026-10-23.json`) |
| [repair-declarations-2026-10-23.md](repair-declarations-2026-10-23.md) | 수정 효과 집계의 선언·검증 분리 |
| [finding-history-2026-10-23.md](finding-history-2026-10-23.md) | finding 이력의 재발·지속 상태 회귀 |
| [mixed-text-probe-2026-10-23.md](mixed-text-probe-2026-10-23.md) | 혼식 검사 PoC의 적용 범위 상태 회귀 |
| [mixed-script-corpus-2026-10-23.md](mixed-script-corpus-2026-10-23.md) | MIX-001–MIX-008 출처 코퍼스 |
| [font-pairing-2026-10-23.md](font-pairing-2026-10-23.md) | FP-01–FP-03 로컬 글꼴 조합 렌더 (`font-pairing-2026-10-23/`) |
| [reference-math-2026-10-23.md](reference-math-2026-10-23.md) | 문서 연결 산술 검사 보강 |
| [reference-generation-31.md](reference-generation-31.md) | 레퍼런스 생성 규칙 #31 적용 증거 (`reference-handoff-smoke-2026-10-26.json`) |
| [product-correct-2026-10-23.md](product-correct-2026-10-23.md) | Product Correct 행동 사전 점검 (`product-correct-2026-10-23.jsonl`) |

## 저장소 후속 검토

| 기록 | 범위 |
| --- | --- |
| [github-followup-2026-10-23.md](github-followup-2026-10-23.md) | GitHub 후속 변경 검토와 로컬 실행 |
| [repository-followup-2026-11-06.md](repository-followup-2026-11-06.md) | 전체 후속 검토와 글꼴 산출물 경로 보호 |
