# 새 축 후보 선정: 라벨 없이 고르기 (2026-12-01)

## 배경

좌표계를 포스터 18장 위에 띄워 놓고 사용자가 직관과 대조했다. 그 결과 대칭↔비대칭, 위계, 모듈, 직각↔곡선, 선·글자↔색면 다섯 축은 의미 있게 나뉘고, 나머지는 애매하다고 판단했다. 이 다섯은 모두 "어떻게 배치했나"를 재는 축이다. 그래서 "무엇으로 만들었나"(색, 표면, 형태의 결) 쪽에서 새 축 후보를 찾았다. 미리 정한 스타일 라벨은 쓰지 않았다. 라벨을 먼저 정하고 좌표가 그것을 맞히는지 보는 것은 검증의 순서가 뒤집힌 것이라는 사용자 판단을 따랐다.

## 방법

- **표본.** MoMA 포스터 39장. 모두 같은 소장 이미지에서 주석 없이 쟀다.
- **후보.** 픽셀 측정값 20개. 값은 `aesthetic-pilot-2026-12-01/corpus/moma39*.tsv`에 있다.
- **기준 1, 재현성.** 처음 측정(1024px 이미지 → 긴 변 400px)과 두 번의 재측정(512px 이미지 → 400px, 512px → 256px에 안쪽 3% 자르기)의 스피어만 상관 중 작은 값이 0.8 이상이어야 한다. 재측정값은 `retest.json`에 있다.
- **기준 2, 퍼짐.** 가운데 80%가 전체 범위의 절반 이상을 덮고, 이웃 값 사이 최대 틈이 범위의 35% 이하이며, 서로 다른 값이 6개 이상이어야 한다. 한쪽에 몰린 축은 시안끼리 비교하는 데 쓸 수 없다.
- **기준 3, 비중복.** 이미 받아들인 축의 픽셀 대리값(밀도, 거울 κ)과 먼저 뽑힌 후보 모두와 |ρ| < 0.6이어야 한다. 재현성이 높은 후보부터 차례로 뽑았다.
- **눈으로 확인.** 뽑힌 축마다 양 끝 5장이 축 이름과 맞는지 봤다.
- 코드는 `select_axes.py`에 있다.

## 결과

| 후보 | 재현성 | 가운데 80% | 최대 틈 | 판정 |
| --- | --- | --- | --- | --- |
| 채도 `saturation` | 1.00 | 0.68 | 0.17 | **선정** |
| 명도 대비 `lum_contrast` | 0.97 | 0.68 | 0.11 | **선정** |
| 색상 분포 `hue_entropy` | 0.95 | 0.75 | 0.20 | **선정** |
| 연속 톤 `photo` | 0.90 | 0.75 | 0.09 | **선정** |
| 수직·수평 경계 `ortho` | 0.86 | 0.58 | 0.17 | **선정** |
| 바탕 명도 `ground_L` | 0.80 | 0.93 | 0.09 | **선정** |
| 색채감 `colorfulness` | 1.00 | 0.76 | 0.10 | 채도와 중복(ρ 0.86) |
| 색상 가짓수 `hues` | 0.99 | 0.57 | 0.14 | 색상 분포와 중복(0.79) |
| 바탕 채도 `ground_sat` | 0.96 | 0.85 | 0.16 | 채도와 중복(0.67) |
| 가는 선 비율 `thin` | 0.90 | 0.56 | 0.17 | 명도 대비와 중복(0.67) |
| 색 수 `colours` | 0.92 | 0.38 | 0.33 | 몰림 |
| 경계 밀도 `edge_density` | 0.96 | 0.38 | 0.29 | 몰림 |
| 질감 `texture` | 0.82 | 0.45 | 0.25 | 몰림 |
| 잔 디테일 `hi_freq` | 0.87 | 0.42 | 0.17 | 몰림 |
| 방향 분포 `orient_entropy` | 0.69 | 0.25 | 0.68 | 재현성·퍼짐 미달 |
| 조각 수 `log_comps` | 0.57 | 0.67 | 0.20 | 재현성 미달 |
| 최대 덩어리 `largest` | 0.80 | 0.76 | 0.18 | 재현성 기준 경계에서 미달(반올림 전 0.8 미만) |

선정한 여섯 축끼리의 |ρ|는 모두 0.29 이하다.

**양 끝 확인**

| 축 | 낮은 쪽 끝 | 높은 쪽 끝 |
| --- | --- | --- |
| 탁한 색 ↔ 선명한 색 | Müller-Brockmann 콘서트 포스터들, Crouwel Vorm Gevers, Weingart Kunstkredit (회색·흑백) | Bauen in unserer Zeit, Diva, Moscoso Junior Wells, Ruder Miró, Gerstner Liberal |
| 명도 대비 낮음 ↔ 높음 | Moscoso Junior Wells(같은 명도의 보색이 떨림), Musica Viva, Gerstner, Ruder | Werner Bischof, Glaser Dylan, Giselle, Tanaka, Crouwel (흑백 대비) |
| 색상 한두 계열 ↔ 여러 계열 | Giselle, Müller-Brockmann 콘서트, Crouwel 둘 | Tanaka, Wilson The Sound, Greiman Workspace, Yokoo, Glaser |
| 그래픽(평평한 면) ↔ 연속 톤 | Musica Viva, Hofmann Gewerbemuseum, Tanaka, Ohr + Auge, Kamekura SP | Weingart Schweizer Plakat, Bauen, Matter Pontresina, Yokoo, Gerstner |
| 사선·곡선 경계 ↔ 수직·수평 경계 | Musica Viva 두 장, Diva, Pontresina, Weingart Schweizer Plakat | Crouwel 두 장, Tanaka Biennial, Matter 두 장 |
| 어두운 바탕 ↔ 밝은 바탕 | Giselle, Siebenschläfer, Some People, Jefferson Airplane, Kamekura SP | Michaux, Tokyo 1964, Didacta, Noise, Snow White |

여섯 축 모두 양 끝이 이름과 맞았다. 다만 수직·수평 경계의 높은 쪽에 든 Matter 사진 포스터 두 장은 그리드 때문이 아니라 사진 속 건물과 수평선 때문으로 보인다. 이 축은 "그리드 구성"이 아니라 "경계 방향"이다.

## 해석과 다음

- 받아들인 다섯 축(배치)에 여섯 축(색 셋, 표면 하나, 방향 하나, 바탕 하나)을 더하면 서로 겹치지 않는 11축이 된다. 명도 대비 축의 낮은 끝이 사이키델릭 포스터의 "같은 명도 보색의 떨림"을 잡은 것은 기존 12축 표에 없던 축이다.
- 이 여섯은 아직 **후보**다. 사용자가 좌표계 화면에서 직관과 맞는지 본 다음에 정식 축으로 올린다. 그 뒤 `measure_render.py`에 넣고 합성 개입 실험(축별 타당도)에 개입을 추가한다.
- 질감, 잔 디테일, 경계 밀도는 39장이 한쪽에 몰려 있어 이번 표본으로는 판단할 수 없다. 질감이 다양한 포스터(판화, 콜라주, 손그림)를 더하면 다시 볼 수 있다.
