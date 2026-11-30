# 미학 축의 원문 확보와 12축 분류 가설 (2026-12-01)

레벨 2의 계산 축(`visual-design-drafting/references/aesthetic-axes.md`, `scripts/measure_render.py`)이 기대는 원문과 사용자 참고문헌 15편의 원문 상태를 등록하고 식을 대조하며, 아키텍처 문서(2026-11-30)의 12축을 어떻게 나눌지에 대한 경쟁 가설을 정리한다. 원문은 저장소에 복사하지 않고 위치와 확인한 내용만 적는다.

## 1부. 원문 확보

### 1.1 원문 등록부

상태 어휘: **열람** = 이 작업에서 전문을 열어 내용을 확인함. **공개·미열람** = 공개 전문이 있으나 이 작업 환경에서 열지 못함(봇 차단·승인 대기). **대체본** = 논문은 유료이고 같은 내용의 공개 문서(특허 등)로 확인함. **유료** = 공개 전문을 찾지 못함, 기관 접근이나 저자 요청이 필요함. 작업 공간 셸은 외부 사이트에 닿지 않아 PDF 파일 자체는 저장하지 않았다. 저장소에도 원문을 복사하지 않는다.

#### 사용자 참고문헌 15편

| 문헌 | 상태 | 위치 | 확인한 것 |
| --- | --- | --- | --- |
| Saadi, Yang, Chong 2023, IDETC, "Form Attributes to Measure and Understand Aesthetic Preferences" | 열람 | par.nsf.gov/servlets/purl/10475564 (MIT DSpace 1721.1/154876) | 통사 속성 67개·7범주(복잡도·치수·응집·곡률·질감·강도·색), 실험 4속성(폭·길이·곡률·복잡도), 118명, 제품 간 선호 일관성 61.3%(곡률 70.7%). 속성 목록 표 본문은 추출되지 않음 |
| Lenau & Boelskifte 2004 | 미식별 | — | 2004년 논문의 정확한 제목을 찾지 못함. 같은 저자의 공개본: Nordes 2005 "Verbal communication of semantic content in products"(archive.nordes.org, DRS 디지털 라이브러리 doi:10.21606/nordes.2005.059), Johnson·Lenau·Ashby ICED 2003 "The aesthetic and perceived attributes of products"(Design Society 공개). 원 서지 정보가 필요함 |
| Johannessen, Qwist, Buch 2022, Information Design Journal 27(3), 278–294 | 유료 + 공개·미열람 | 출판사 doi:10.1075/idj.21005.joh(초록만). 저자 프리프린트: ResearchGate(봇 차단). 코드·데이터: Zenodo doi:10.5281/zenodo.7186968 (cmjohannessen/quali-font, 승인 대기로 못 엶) | 변별 자질 8개(무게·긴장·대비·방향·확장·기울기·연결·곡률)와 PCA. 측정 방법은 미확인 |
| Schölgens, Müller, Bauer, Tilly, Schoder 2016, DocEng, pp. 21–30 | 열람 | 저자 공개 accepted version, chbeu.github.io/publications/schoelgens-2016-aesthetics/ | 식은 싣지 않고 Ngo·Harrington을 가리킴. 브로슈어 37권 744쪽, 36개 척도. 운영화 교훈(1.3) |
| An et al. 2026, ICLR, AesEval-Bench | 열람 | arxiv.org/abs/2603.01083 | 4차원 12지표 정의, 최고 정답률 0.7252(GPT-5), 추론 모델 이점 없음, 사람 기준선 없음 |
| Gips & Stiny 1975, IJCAI, "Artificial Intelligence and Aesthetics", pp. 907–910 | 열람 | ijcai.org/proceedings/1975/0143.pdf | 미학 체계 = 해석·참조 판정·평가·평가 비교의 네 알고리즘. 평가식은 이 논문에 없고 후속 문헌으로 미룸. 같은 저자의 책 Algorithmic Aesthetics(1978)는 위키백과 외부 링크에 전문 공개본이 있다고 표시됨(주소 미확인) |
| Graf 1992, DFKI RR-92-15, "Constraint-Based Graphical Layout of Multimodal Presentations" | 열람 | publikationen.sulb.uni-saarland.de (doi:10.22028/D291-24845). 후속 RR-93-41 LayLab도 공개 | 제약 강도 계층(필수·선택·기본값), 두 해결기(SIVAS 증분 계층 해결기, FIDOS 유한 영역 해결기), 정렬·그룹·대칭·근접을 강도가 다른 제약으로 표현 |
| Glez-Morcillo et al. 2010, IAAI/AAAI 24(2), 1775–1780, Gaudii | 공개·미열람 | ojs.aaai.org/index.php/AAAI/article/view/18811 (봇 차단). doi:10.1609/aaai.v24i2.18811 | 진화 계산 + 퍼지 규칙으로 포스터 생성. 규칙 수 등 세부는 2차 요약만 있어 미확인 |
| O'Donovan, Agarwala, Hertzmann 2014, IEEE TVCG 20(8), 1200–1213 | 부록 열람, 본문 미열람 | 부록: dgp.toronto.edu/~donovan/layout/appendix.pdf. 본문은 IEEE 유료, 저자 페이지 링크 미확인 | 에너지 항 전체 식(1.2) |
| Lu, Yang, Zeng, Guo 2025, IEEE QRS-C, pp. 426–433, "A Translation Engine for Mapping User Intent to Design Artifacts via Aesthetic Rule Compilation" | 유료 | doi:10.1109/QRS-C65679.2025.00060 | 서지만 확인. 본문 수치(사용자 목록의 "RAcc 94.97%"가 이 논문 것인지 포함) 미확인 |
| Kong et al. 2023, IEEE TVCG 29(6), 3093–3104, Aesthetics++ | 유료 | doi:10.1109/TVCG.2022.3151617. Microsoft Research 페이지는 초록만 | 디자인 원칙으로 후보를 만들고 사람 선호로 학습한 순위 모델로 고르는 2단계 |
| Xu, Shi, Hu, Fu, Huang, GTLayout | 공개·미열람 | 학회판 2024(LNCS, doi:10.1007/978-981-97-2092-7_7, 유료). 확장판 Computational Visual Media 12(3), 677–699, 2026, CC BY 4.0 (sciopen.com, PDF 23 MB) | 일반 트리 + 재귀 신경망으로 구조화된 격자 레이아웃 생성. 노드 유형·평가 지표는 PDF에 있음 |
| Rebelo, Merelo, Bicker, Machado 2024, "Evaluation Metrics for Automated Typographic Poster Generation" | 열람 | arxiv.org/abs/2402.06945 | 휴리스틱 지표 10개(가독성·미학·의미), 가독성을 제약으로 둔 진화 생성 |
| Goyal et al. 2025, WACV, Design-o-meter | 열람 | arxiv.org/abs/2411.14959 | 데이터 기반 점수기 + 메타휴리스틱 수정기(SWAN) |
| Xu 2026, Discover Artificial Intelligence 6, art. 1750, "Deep-learning-assisted adaptive optimization of spatial art layout parameters" | 열람(오픈 액세스) | doi:10.1007/s44163-026-02619-9 | 아래 1.4 참고. 사용자 목록의 수치 두 개를 이 원문으로 바로잡음 |

#### 축 식이 기대는 원전

| 문헌 | 상태 | 위치 | 확인한 것 |
| --- | --- | --- | --- |
| Ngo & Byrne 2001, AMCS 11(2), 515–535 | 열람 (CC BY 4.0) | zbc.uz.zgora.pl 저장소 | Balance, Equilibrium, Unity, Proportion, Simplicity, Density, Economy 식 (1)~(21) |
| Ngo, Teo, Byrne 2000, Visual Mathematics 2(4) | 열람(식은 그림) | mi.sanu.ac.rs/vismath/ngo/ | 14개 척도의 변수 정의와 식 번호. Symmetry·Sequence·Cohesion·Regularity·Homogeneity·Rhythm 식은 그림이라 글자로 대조 못 함 |
| Ngo, Teo, Byrne 2003, Information Sciences 152, 25–46 | 유료 | doi:10.1016/S0020-0255(02)00404-8 (기관 저장소는 직원 전용) | 미확보 |
| Ngo, Teo, Byrne 2002, Knowledge and Information Systems 4, 46–79 | 유료 | doi:10.1007/s10115-002-8193-6 | 미확보 |
| Harrington et al. 2004, DocEng | 대체본 | Xerox 특허 US 7,092,552 외 같은 계열 | balance(VOB·VLR), uniformity, white-space fraction, trapped white space, alignment, regularity, page security, proportion 식 |
| Balinsky, Wiley, Roberts 2009, DocEng, pp. 56–65 | 대체본 | HP 특허 출원 US 2011/0035661 | 정렬선 무게·강도, 연결 그래프, 격자 규칙성·비례. 단일 결합식 없음 |
| Haraguchi et al. 2024, "Can GPTs Evaluate Graphic Design Based on Design Principles?" | 열람 | arxiv.org/abs/2410.08885 | O'Donovan 공식을 휴리스틱으로 쓰고 60명 평가와 GPT 평가 비교 |
| CODS 2025 | 열람 | arxiv.org/abs/2506.18455 | LLM이 사용자 요구에서 하드·소프트 제약을 도출해 최적화 |

### 1.2 이 저장소의 식과 원문 대조

| 축 | 원문 식 | 대조 결과 |
| --- | --- | --- |
| `balance` | Harrington VOB = 1 − √{[((xₘ−x_c)/dₓ)² + ((yₘ−y_c)/d_y)²]/2}, (xₘ,yₘ)는 시각 무게 가중 중심, (x_c,y_c)는 페이지 높이 1/20 위로 올린 시각 중심 | 같은 식. 차이는 기하 중심 사용과 dₓ·d_y를 반폭·반높이로 둔 것 |
| (참고) Ngo Equilibrium | EM = 1 − (|EMₓ|+|EM_y|)/2, EMₓ = 2Σaᵢ(xᵢ−x_c)/(b_frame·Σaᵢ) | 같은 무게중심 편차를 L1로 합침. 이 저장소는 L2 |
| (참고) Ngo Balance | BM = 1 − (|BM_v|+|BM_h|)/2, 좌우·상하 무게 wⱼ = Σ aᵢⱼ·dᵢⱼ(넓이×중심선 거리)의 차 | 다른 척도. 필요하면 별도 값으로 추가 |
| `density` | Ngo DM = 1 − 2·|0.5 − Σaᵢ/a_frame|; Harrington Vws = 1 − 4·(ΣAᵢ/A_p − 0.5)²; O'Donovan white space = 덮이지 않은 픽셀 수/(w·h) | 원값은 O'Donovan과 같은 합집합 비율. Ngo·Harrington은 넓이를 겹침째 더하고 50% 목표로 점수화. 이 저장소는 목표를 넣지 않음 |
| `alignment` | O'Donovan: 정렬 유형 a(왼쪽·위 등)별로 정렬된 요소 쌍의 비율을 1/n²로 정규화, 미세한 어긋남은 arctan 비용으로 따로 벌점. Harrington: 모서리 위치 히스토그램 점수 | 개념은 같고 단위가 다름(쌍 대신 요소). 어긋남 벌점은 없음 |
| `spacing` | O'Donovan: x로 겹치고 사이에 다른 요소가 없는 텍스트 쌍의 세로 간격 분산 | 분산 대신 변동계수, 모든 요소, 위→아래 순서의 이웃 |
| `scale_contrast` | Ngo Economy = 1/n_size; O'Donovan 텍스트 크기 = 높이/줄 수/캔버스 높이, 그 분산 | 최대÷최소 비와 크기 단계 수. 원문에 같은 식은 없음 |
| `symmetry` | Ngo SYM은 사분면 모멘트, O'Donovan은 클래스별 픽셀을 뒤집어 다른 픽셀 수를 셈 | O'Donovan 방식을 상자 합집합에 적용한 단순화 |
| `margin` | O'Donovan border margin: 요소별 경계까지 최소 거리. Harrington page security: 객체 중심과 변 사이 가중 최소 거리 | 내용 외곽 상자 기준 |

### 1.3 원문에서 가져올 교훈

- **목표값은 매체에 따라 다르다.** Schölgens 등은 브로슈어에서 원래의 50% 목표 대신 여백 20%, 밀도 80%가 현실적이라고 보고했다. 그래서 절대 목표 대신 상대 목표를 기본으로 하는 계약이 맞다.
- **합친 척도는 나쁜 배치를 숨긴다.** 정렬과 간격을 하나로 합친 Regularity는 정렬이 나쁜 배치도 높게 칠 수 있어서 둘로 나눴다고 한다. 축을 합칠 때 같은 위험이 있다.
- **허용 오차가 결과를 좌우한다.** Schölgens는 위치 5%, 크기 5%를 썼고 O'Donovan은 문턱값을 공개하지 않았다. 이 저장소는 정렬 0.5%, 크기 5%다. 참고 작업으로 민감도를 확인해야 한다.
- **선호 이전은 약하다.** Saadi 등은 화병과 캐노피 사이 개인 형태 선호가 61.3% 일관됐다고 보고했다(곡률 70.7%). 한 작업의 태도 위치를 다른 작업에 그대로 옮기기 어렵다는 근거다.

### 1.4 원문으로 바로잡은 인용

- **Xu 2026의 수치.** 사용자 목록에 있던 "MAE 46.1%"는 개선이 아니다. 규칙 기반 대리 라벨을 빼면 랜덤 포레스트의 MAE가 0.3125에서 0.4565로 나빠지는데, 논문은 이를 46.1% 악화라고 부른다. "RAcc 94.97%"는 이 논문 어디에도 없다. 출처가 Lu et al. 2025인지는 유료라 확인하지 못했고, 확인 전까지 쓰지 않는다.
- **Xu 2026의 한계.** 학습한 점수는 사람의 미적 선호가 아니라 복합 평가표와의 일치도이고, 사람 검증을 하지 않았다. 라벨은 언어 모델 둘과 규칙 대리 하나가 매겼고 평가자 간 일치도가 낮다(ICC(2,1) = 0.2532). 그래서 이 논문은 "명시적 기하 제약 + 학습 대리"라는 구조의 사례로만 쓰고, 미학 판단의 근거로 쓰지 않는다. 쓸 만한 것은 제약 문턱의 예다: 작은 요소 넓이의 0.35를 넘는 겹침, 정렬 허용 오차 0.015, 중심 편차 0.25, 원래 배치 대비 이동 0.06.
- **AesEval-Bench.** 사람 기준선을 내지 않았다. "사람과 격차"가 아니라 "정답 라벨 대비 0.7 남짓"이 정확한 요약이다.

### 1.5 아직 열지 못한 것과 여는 방법

| 문헌 | 막힌 이유 | 여는 방법 |
| --- | --- | --- |
| Johannessen 2022 | 출판사 유료, 프리프린트·Zenodo는 이 환경에서 열지 못함 | 브라우저로 ResearchGate 프리프린트 또는 Zenodo 저장소(코드 포함)를 받기. 축 7(서체 무게·대비)에 가장 먼저 필요 |
| Gaudii 2010 | AAAI 사이트 봇 차단 | 브라우저로 열면 무료 PDF |
| GTLayout 2026 확장판 | 23 MB PDF, 이 환경에서 못 엶 | sciopen.com에서 내려받기(CC BY 4.0) |
| O'Donovan 2014 본문 | IEEE 유료, 저자 페이지 링크 미확인 | 저자 페이지 또는 기관 접근 |
| Ngo 2003, Ngo 2002 | 유료 | 기관 접근. Symmetry·Rhythm 식 대조에 필요 |
| Harrington 2004, Balinsky 2009 | ACM 유료 | 특허 대체본으로 식은 확인됨. 논문과 특허가 같은지 확인하려면 ACM 접근 |
| Lu et al. 2025, Aesthetics++ 2023 | IEEE 유료 | 기관 접근 또는 저자 요청 |
| Lenau & Boelskifte 2004 | 제목 미식별 | 사용자 목록의 원 서지 정보 |
| Stiny & Gips 1978 책 | 공개본 주소 미확인 | 위키백과 George Stiny 문서의 외부 링크 |

## 2부. 12축 분류 가설

분류의 질문은 둘이다. 각 축을 **무엇으로 재는가**(상자·픽셀·서체 파일·사람의 말), 그리고 **12개가 정말 서로 다른 12개인가**. 아래 가설은 서로 배타적이지 않다. H1은 작업 분류이고, H2~H5는 그것을 바꿀 수 있는 반대 가설이다.

### H1. 측정 원천 가설 (작업 분류)

축을 필요한 입력으로 나눈다. 상자: 1·2·3·4·5. 벡터·픽셀: 6·8. 서체 파일: 7. 사람의 말: 9~12.

- 근거: 구현 비용과 재현성이 입력 종류로 갈린다. 상자 척도는 원문 식이 가장 많이 남아 있다.
- 약점: 의미가 아니라 도구로 나눈 것이다. 같은 축(밀도)도 상자와 픽셀 값이 다를 수 있다.
- 지금 쓰는 표는 `aesthetic-axes.md` §3.

### H2. 태도는 조형의 함수다

태도 4축(9~12)은 조형 8축의 조합으로 대부분 설명된다. 예를 들어 공식↔캐주얼은 정렬 엄격도·직각·모듈 통일성·서체로 예측된다.

- 맞다면: 태도 축은 독립 좌표가 아니라 조형 축에서 계산하는 파생값이 되고, 사람 평가는 보정용으로만 남는다.
- 반증: 참고 작업에 사람이 매긴 태도 위치를 조형 측정값으로 회귀했을 때 설명력이 낮다(문턱은 실행 전에 정함).

### H3. 태도는 질료에 실린다

태도는 배치보다 질료(서체 시대감·색 온도·사진 톤)가 정한다. 같은 배치에 질료만 바꾸면 인상이 크게 바뀌고, 같은 질료에 배치만 바꾸면 덜 바뀐다.

- 맞다면: 태도 축은 좌표보다 아키텍처 문서의 "고유 맥락·질료 선택 규칙"으로 옮겨야 한다. 조형 8축은 태도를 예측하지 못한다(H2와 반대).
- 반증 실험: 2×2 교차(배치 A/B × 질료 A/B)로 같은 원고 시안 4장을 만들고, 사람의 태도 판단이 어느 쪽 교체에 더 크게 움직이는지 본다.
- 관련 근거: Saadi 등에서 형태 속성 중 곡률의 선호 일관성이 가장 높았다. 질료와 가까운 속성이 더 안정적일 수 있다는 약한 신호다.

### H4. 일부 축은 둘이 섞여 있다 (분해)

- 축 2 대칭↔비대칭에는 거울 대칭과 무게 균형이 섞여 있다. 비대칭이지만 균형 잡힌 배치가 흔하다. 원문도 Symmetry와 Balance·Equilibrium을 따로 잰다. → `symmetry`와 `balance`로 나눔(적용함).
- 축 7 서체 무게·대비에는 획 굵기와 획 대비가 섞여 있다. Johannessen의 변별 자질도 무게와 대비를 따로 둔다. → 7a 무게, 7b 획 대비.
- 축 5 모듈 통일성에는 크기 가짓수(Ngo Economy)와 간격 가짓수(Regularity의 간격 성분)가 섞여 있다. → `size_steps`와 `spacing`.
- 반증: 분해한 두 값의 상관이 높으면(합칠 문턱 이상) 분해할 필요가 없다.

### H5. 몇몇 축은 같은 것을 잰다 (축소)

- 1 여백↔밀도와 8 선/글자↔색면은 둘 다 "얼마나 덮였나"를 잰다. 8을 "종이색이 아닌 면의 비율"로 정의하면 1과 상관이 높을 수 있다.
- 4 정렬 엄격도, 5 모듈 통일성, 2의 대칭은 하나의 "질서" 요인에 실릴 수 있다. Ngo도 질서를 여러 척도의 합으로 정의했다.
- 예측: 참고 작업의 조형 측정값에 주성분 분석을 하면 8개가 아니라 4~6개 요인이 나온다.
- 반증: 축 사이 상관이 모두 합칠 문턱 아래다.

### H6. 축의 뜻은 장르마다 다르다

같은 밀도 값도 포스터와 브로슈어에서 다른 위치다. 브로슈어의 현실적 여백 목표가 원래 목표와 크게 달랐다는 보고가 근거다.

- 맞다면: 분류표와 범위는 `DEL` 품목(장르·매체)별로 따로 두고, 절대 범위는 같은 장르의 참고 작업에서만 가져온다. 상대 목표 기본값은 그대로 유효하다.
- 반증: 장르가 다른 참고 작업 묶음끼리 측정값 분포가 거의 같다.

### H7. 인상어로 충분하다 (영가설)

12축 좌표가 인상어 라벨보다 같은 에스테틱을 더 잘 묶지 못한다. 아키텍처 문서의 반증 기준 1(군집 분리성)이 이것을 시험한다.

- 맞다면: 좌표는 A/B를 갈라 만드는 도구로만 쓰고, 에스테틱 식별은 사람의 라벨에 맡긴다.

### 가설을 가르는 공통 실험

같은 자료 하나로 H2~H7을 함께 시험한다. 실행 전에 문턱을 이 문서에 먼저 적는다.

1. 포스터 한 장르에서 성격이 다른 참고 작업 20~30장을 고르고 사람이 에스테틱 라벨을 붙인다.
2. 모두 `layout.json`으로 만들어 계산 축과 분해한 값(대칭·균형, 크기 단계·간격)을 잰다. 가능하면 픽셀 척도(색면 비율)도 잰다.
3. 사람 2~3명이 태도 4축 위치를 말로 고르고, 서로 일치하는지 본다(일치가 낮으면 그 축은 평가 축으로도 불안정하다).
4. 분석
   - 상관 행렬과 주성분 분석 → H4(분해 유지 여부), H5(축소)
   - 태도 위치를 조형 측정값으로 예측 → H2
   - 라벨별 군집이 좌표 공간에서 분리되는지 → H7
5. 별도로 2×2 질료·배치 교차 시안 → H3
6. 다른 장르(브로슈어 등) 묶음을 하나 더 재서 분포 비교 → H6

### 지금 정한 것과 정하지 않은 것

- 적용함: H1 작업 분류, H4의 축 2 분해(`symmetry` 추가), 축 이름 `rhythm` → `spacing`(Ngo의 Rhythm과 뜻이 달라 혼동을 피함).
- 정하지 않음: 태도 4축의 위치(H2·H3), 축 수 축소(H5), 장르별 범위(H6). 모두 위 실험 결과로 정한다.
