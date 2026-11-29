# 실행 기록 · smpm-catalog-2027-01

- 실행 경로: runs/smpm-catalog-2027-01/ (새 의뢰, 2026-11-29)
- 최신 브리프: brief-v2.md (check_brief PASS, brief-v2.html 생성). v1 → v2: 제약에 작가별 묶음·도판 크기 3단 추가(발화 2)
- 최신 보고서: review-v2.html (check_report PASS, 9절, 채택 절 포함). review-v1.html은 채택 전 판으로 유지
- 실행 방식: 하위 에이전트 호출 불가 환경 → 총괄이 같은 입출력 계약으로 과제를 순차 수행

## 질문 이력

- 보낸 맥락 질문 없음. 의뢰가 판단할 질문(다시 찾기 지면 구조·도판 위계)과 출력(시안 없이 방향과 근거)을 명시해 결과를 바꾸는 정성 질문이 남지 않았다고 판정.
- 답변 끝에 보낼 다음 한 질문(사실 확인, 4단계 '다음 한 질문'): "68점의 전시실 배정과 평면도가 2027-02-10 인쇄 입고 전에 확정되나요?"

## 중간 조건 합의(운영 기록, 승인 게이트 아님)

- 질문: 관람객이 전시장에서 도판·캡션을 다시 찾을 수 있는 지면 구조와 도판 크기 위계를 정할 근거와 가능한 방향
- 출력: review-v1.html(원칙·DIR 후보·근거), 시안·시각 값 없음
- 범위: materials/ 제공 자료 5종 + 공개 웹 검색
- 판정할 수 없는 범위: 전수 문의 분포, 나머지 메타데이터 38점, PDF 원본 값, 2025 룸 번호 방식의 효과, 관람객의 도록 사용 실태(직접 관찰 없음)

## 과제표

| ID·버전 | 질문 | 카드 | 근거 | 선행 | 완료 기준 | 상태 |
| --- | --- | --- | --- | --- | --- | --- |
| T-01 v1 | 다시 찾기 흐름(도록↔전시장) 단계별로 어디서 몇 건이 무엇을 못 했나 | 05-current-state/journey-map.md | EV-01, EV-07 | T-02 | 단계별 막힘·건수·원문 위치, 근거 없는 칸 표시 | 부분 완료 |
| T-02 v1 | 문의 표본 40건이 어떤 내용 코드로 나뉘나 | 04-evidence-analysis/content-analysis.md | EV-01 | — | 코드별 건수/40, 대표 원문, 미분류 공개 | 완료 |
| T-03 v1 | 지난 도록 3종의 장 기준·도판 단계·캡션·식별자·위치 표기·색인은 어떻게 달랐나 | 01-desk-research/content-inventory-audit.md | EV-02, EV-03, EV-04, EV-06 | — | 같은 항목 비교표, 비교 불가 값 표시 | 완료 |
| T-04 v1 | 메타데이터가 캡션·번호·위치 표기를 채울 수 있나 | 01-desk-research/content-inventory-audit.md | EV-05 | — | 필드별 누락 수·작품 ID, 없는 필드 | 부분 완료(38점 미확인) |
| T-05 v1 | 일정상 위치 표기를 인쇄할 수 있는 조건은 | 01-desk-research/key-facts.md | 사용자 확정, EV-01 | — | 날짜 차이·교정·불일치 기록 | 부분 완료(교정 일자 없음) |
| T-06 v1 | 대상 조건에 맞는 공개 1차 연구가 있나 | 01-desk-research/literature-existing-materials.md | EV-07 | — | 검색어·DB·결과·등급 기록 | 부분 완료 |
| T-07 v1 | 68점의 전시실 배정은 언제 확정되나 | 01-desk-research/key-facts.md | 없음 | — | 관 배정표와 확정 시점 | 대기(의뢰인 자료) |
| T-08 v1 | 근거가 지지하는 주장·재정의·원칙·방향은 | 04-evidence-analysis/triangulation.md, 06-reframing/design-principles-generation.md, 06-reframing/how-might-we.md | EV-01~EV-07 | T-01~T-06 | 수렴표, 렌즈표, 원칙·DIR별 근거·예외 | 완료 |

## 방법 선택·자료 판정

- 대상 원자료는 문의 표본(EV-01, B)뿐 → 내용 분석·여정 지도. 관찰 기록이 없어 과업 분석·행동 지도는 필수 입력 부족으로 쓰지 않음.
- 지난 도록·메타데이터는 콘텐츠 감사 카드의 입력(대상 파일·메타데이터)을 충족.

## 검색 기록(시도 한도 3회)

1. "exhibition catalogue visitor use study museum visitors catalogue during visit wayfinding" → Tate Papers 11 열람(EV-07, C)
2. "전시 도록 관람객 이용 연구 KCI 도록 활용" → KoreaScience JAKO202431953048382 열람: MMCA 앱·큐레이팅봇 연구, 도록 아님 → 미등록
3. "museum visitors match object labels numbers to artworks ..." → 벽 레이블 연구만, 도록 아님 → 미등록. 한도 도달, 종료.
- 차단·거부된 요청 없음.

## 자기 점검

- check_brief: PASS / check_report: PASS
- 분석 기준 6절 항목: review-v1.html 부록 '검증과 남은 한계'에 기록

## 사람의 판정

- 2026-11-29 review-v1: DIR-01, DIR-02 미채택.
- 2026-11-29 발화 2(의뢰인): "B안(작가별 묶음 + 도판 크기 3단)으로 확정, 인계서 정리". B안 → DIR-02 대응은 [추론](작가별 장 후보가 DIR-02 하나뿐이라 추가 질문 없이 진행). DIR-02 채택, DIR-01 반려(사유 미진술). 채택 절: review-v2.html#adoption, 기준 brief-v2.md. 말하지 않은 구성 요소(공통 번호·위치 모음)는 U-02, 대응 확인은 U-01.
- T1 끝의 질문(전시실 배정 확정 시점)은 답을 받지 못해 U-04로 이관. T-07 대기 유지.
