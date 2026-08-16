# 08. FDM / PLA 제품설계 가이드

> 조사일 **2026-08-10** · 수집 **330건** · 출처 간 충돌 **61건** · 확보 실패 **69건**
> 6갈래 병렬 조사(Sonnet 서브에이전트)로 수집하고, 각 항목의 출처 URL을 원문 확인한 결과입니다.

## ⚠️ 이 문서의 검증 상태 — 먼저 읽으십시오

이 문서를 만든 워크플로는 **조사 → 반대심문 → 합성** 3단계로 설계했는데,
**반대심문 36건과 합성이 세션 한도로 전부 실패**했습니다(`resets 3:30pm`).

| 단계 | 결과 |
|---|---|
| 조사 6갈래 | ✅ 전부 성공 — 330건 수집 |
| 반대심문 36건 | ❌ **전부 실패** (세션 한도) |
| 합성 | ❌ 실패 (세션 한도) |

따라서 **아래 모든 수치는 `미검증` 상태**입니다. 조사 에이전트가 원문을 확인했다고 보고했지만,
**제3자가 그 보고를 재확인하지 않았습니다.** 설계에 쓰기 전에 출처 링크를 직접 열어보십시오.

## 0. 등급 표기

| 표기 | 의미 |
|---|---|
| **제조사** | 프린터·재료 제조사 공식 문서 (Stratasys, Prusa, Formlabs, Raise3D, Hydra Research 등) |
| **뷰로** | 제조 서비스 뷰로 설계 가이드 (Protolabs Network, Xometry, Forge Labs, Markforged 등) |
| **대학** | 대학·연구기관 공개 자료 |
| **논문** | 피어리뷰 논문 |
| **규격** | ISO / ASTM |
| **⚠️커뮤니티** | 블로그·포럼 — 근거로 쓰지 말 것 |
| **[사출]** | ⚠️ **사출성형 규칙** — FDM에 해당하지 않음 |

등급 분포: 제조사 154건 · 뷰로 123건 · 논문 28건 · 대학 14건 · ⚠️커뮤니티 10건 · 규격 1건

---

## 1. 치수 · 공차 · 끼워맞춤

수집 80건 (FDM 78 · 사출 2)

| 항목 | 값 | 조건 | 출처 | 등급 |
|---|---|---|---|---|
| 일반 치수공차 — 시제품(데스크탑급) FDM | ± 0.5%, 하한 ± 0.5 mm (± 0.02") | Protolabs Network 네트워크 내 Prototyping FDM 서비스 | [Protolabs Network (구 Hubs) Manufacturing Stan…](https://www.hubs.com/manufacturing-standards/) | 뷰로 |
| **일반 치수공차 — 산업용 FDM** (2개 출처) | ± 0.3%, 하한 ± 0.3 mm (± 0.012") | Protolabs Network Industrial FDM 서비스 | [Protolabs Network (구 Hubs) Manufacturing Stan…](https://www.hubs.com/manufacturing-standards/) | 뷰로 |
| 〃 | ± 0.3% (하한 ± 0.2 mm). 주의: 같은 발행처 Manufacturing Standards 는 ± 0.3 mm 로 적고 있어 자체 모순됨 | 산업용 FDM | [Protolabs Network — What is FDM 3D printing?](https://www.hubs.com/knowledge-base/what-is-fdm-3d-printing/) | 뷰로 |
| 일반 치수공차 — 데스크탑 FDM | ± 0.5% (하한 ± 1.0 mm). 주의: 같은 발행처의 Manufacturing Standards 페이지는 하한을 ± 0.5 mm 로 적고 있어 자체 모순됨 | 데스크탑 FDM, 빌드볼륨 약 200×200×200 mm 급 | [Protolabs Network — What is FDM 3D printing?](https://www.hubs.com/knowledge-base/what-is-fdm-3d-printing/) | 뷰로 |
| 일반 치수공차 — FFF 전반 | ± 0.5%, 하한 ± 0.5 mm | FFF 일반 | [Raise3D — 3D Printing Tolerances](https://www.raise3d.com/blog/3d-printing-tolerances/) | 제조사 |
| 일반 치수공차 — 산업용 FDM (Stratasys Fortus 360mc/400mc) | ± 0.005 in. (± 0.127 mm) 또는 ± 0.0015 in. 중 큰 값. 주의: 원문 괄호 환산이 "± 0.0015 mm" 로 인쇄돼 있으나 0.0015 in = 0.0381 mm 이므로 내부 모순. 두 번째 항은 인치당 비율(in/in) 표기일 가능성이 높으나 원문이 그렇게 명시하지 않아 단정하지 않음 | Fortus 360mc / 400mc | [Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf) | 제조사 |
| 일반 치수공차 — 산업용 FDM (Stratasys Fortus 900mc / F900) | ± 0.0035 in. (± 0.089 mm) 또는 ± 0.0015 in. 중 큰 값 (위와 동일한 환산 모순 있음) | Fortus 900mc / Stratasys F900 | [Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf) | 제조사 |
| 일반 치수공차 — 산업용 FDM (누적식) | 첫 1인치에 대해 ± 빌드 레이어 두께 1장분, 이후 1인치마다 ± 0.002" 추가 | 레이어 두께 0.010" (14×16in 이내 부품), 0.013" (초과 부품), 데스크탑 FDM/FFF 플랫폼은 0.008" | [Xometry Manufacturing Standards — FDM](https://www.xometry.com/manufacturing-standards/) | 뷰로 |
| 일반 치수공차 — 서비스뷰로 산업용 FDM | ± 0.3% (최소 ± 0.25 mm). TPU 92A 는 ± 0.3% (최소 ± 0.15 mm) | 레이어 127–330 µm, 표준 254 µm (0.010"), 빌드볼륨 914×609×914 mm | [Forge Labs — FDM Design Guidelines](https://forgelabs.com/design-guides/fdm) | 뷰로 |
| 일반 치수공차 — 데스크탑 FDM 실측 편차 | 어느 방향으로든 0.1–0.2 mm 편차 발생 가능 | F370CR 등 데스크탑/벤치탑 FDM, XY 평면 | [Oakland University SECS Senior Design — 3D Pr…](https://www.secs.oakland.edu/~latcha/ME4999/3Dprinting.html) | 대학 |
| 최소 벽 두께 — 레이어 두께 배수 규칙 | 권장 최소 벽 두께 = 레이어(슬라이스) 두께의 약 4배. 표: 슬라이스 0.127 mm→벽 0.508 mm / 0.18→0.72 / 0.25→1.00 / 0.33→1.32 / 0.508→2.54 mm. 특수 형상은 예외적으로 0.008" (0.2032 mm) 까지 가능 | Stratasys 산업용 FDM, 레이어 0.127–0.508 mm | [Stratasys Direct Manufacturing — FDM Design G…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 뷰로 |
| 최소 벽 두께 — 단일 컨투어(외곽선 1줄) 최소값 | 슬라이스 0.18 mm → 최소 벽 0.36 mm / 0.25 → 0.50 mm / 0.33 → 0.66 mm (즉 슬라이스의 2배) | Stratasys 산업용 FDM | [Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 최소 벽 두께 — 일반 권장값 (동일 문서) | 슬라이스 0.18 mm → 0.71 mm / 0.25 → 1.02 mm / 0.33 → 1.32 mm | Stratasys 산업용 FDM | [Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 최소 벽 두께 — 노즐(툴패스) 폭 배수 규칙, 방향별 | Z 방향 최소 벽 = 레이어 두께. X-Y 평면 최소 벽 = 툴패스 폭의 2배 (Single Bead 기법 미사용 시). 안전 권장값은 툴패스 폭의 3배: 슬라이스 0.18 mm→0.91 mm / 0.25→1.22 mm / 0.33→1.37 mm (원문 표 첫 행 0.005"→0.015"(0.56 mm) 는 인치-mm 환산이 맞지 않아 인용 보류) | Stratasys 산업용 FDM | [Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf) | 제조사 |
| 최소 벽 두께 — 압출선 폭 배수 규칙 | 최소 압출선 2줄 폭, 통상 0.9 mm | 압출선 폭 약 0.45 mm 기준 (0.4 mm 노즐) | [Hydra Research (Nautilus FFF 프린터 제조사) — Desig…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 최소 벽 두께 — 노즐 직경 배수 규칙 | 노즐 직경의 약 2~3배, 통상 0.8–1.2 mm | 0.4 mm 노즐 기준 | [Protolabs Network — What is FDM 3D printing?](https://www.hubs.com/knowledge-base/what-is-fdm-3d-printing/) | 뷰로 |
| **최소 벽 두께 — 지지벽 vs 비지지벽** (3개 출처) | 지지벽(supported) 0.8 mm / 비지지벽(free, unsupported) 0.8 mm — 두 값이 동일하게 제시됨 | Protolabs Network FDM 서비스 | [Protolabs Network — DFM tips for 3D printed p…](https://www.hubs.com/knowledge-base/dfm-tips-for-3d-printed-parts-with-thin-walls/) | 뷰로 |
| 〃 | 지지벽 1 mm / 비지지벽 1 mm — 두 값이 동일. 추가로 0.4 mm 노즐 사용 시 벽 두께를 0.4 의 배수로 잡아 1 mm 대신 1.2 mm 를 쓰라고 권고 | FDM, 0.4 mm 노즐 | [Formlabs — Minimum Wall Thickness for 3D Prin…](https://formlabs.com/blog/minimum-wall-thickness-3d-printing/) | 제조사 |
| 〃 | 지지벽(2면 이상 연결) 1 mm (0.039") / 비지지벽(1면 연결) 1 mm (0.039") — 두 값이 동일. 비지지벽은 처짐(sagging) 우려가 있다고 별도 명시 | Stratasys 산업용 FDM 서비스 | [Forge Labs — FDM Design Guidelines](https://forgelabs.com/design-guides/fdm) | 뷰로 |
| 최소 벽 두께 — 솔리드 vs 중공 부품 | 솔리드 부품 최소 벽 1.5 mm, 중공(hollowed) 부품 최소 벽 2.5–3 mm | 데스크탑/벤치탑 FDM | [Oakland University SECS Senior Design — 3D Pr…](https://www.secs.oakland.edu/~latcha/ME4999/3Dprinting.html) | 대학 |
| 최소 피처 크기 — 일반 | 경험칙으로 0.016 in. (0.4 mm). 0.005 in. (0.127 mm) 슬라이스 설정에서 가능 | 슬라이스 0.127 mm | [Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf) | 제조사 |
| 최소 피처 크기 — XY / Z 방향별 | XY 평면 피처는 노즐 직경에 제한되어 통상 0.4–0.5 mm, Z 방향 피처는 레이어 높이보다 작아질 수 없어 통상 0.1–0.2 mm | 레이어 높이 50–400 µm | [Protolabs Network — What is FDM 3D printing?](https://www.hubs.com/knowledge-base/what-is-fdm-3d-printing/) | 뷰로 |
| 최소 피처 크기 — 일반 피처 | 압출선 폭의 4배 이상, 즉 1.8 mm 미만으로 만들지 말 것 | 압출선 폭 약 0.45 mm | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 최소 부품 치수 (핀·리브 기준선) | X 1.6 mm (0.063"), Y 1.6 mm (0.063"), Z 0.8 mm (0.031") | Markforged 조형기, Onyx, 100 µm 레이어, Eiger 기본 설정 | [Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf) | 제조사 |
| 최소 핀·포스트 직경 | XY 방향 1.6 mm (0.063"), Z 방향 2.0 mm (0.079"). 추가로 포스트 높이 H 가 직경 D 의 5배를 넘지 않게 할 것 (H ≤ 5D) | Markforged, Onyx, 100 µm 레이어 | [Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf) | 제조사 |
| **최소 핀 직경** (2개 출처) | 압출선 폭의 4배 이상, ø1.8 mm | 압출선 폭 약 0.45 mm | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 〃 | 3 mm (0.118") | Stratasys 산업용 FDM | [Forge Labs — FDM Design Guidelines](https://forgelabs.com/design-guides/fdm) | 뷰로 |
| 최소 핀 직경 (수직 와이어) | 3 mm | FDM | [Formlabs — Minimum Wall Thickness for 3D Prin…](https://formlabs.com/blog/minimum-wall-thickness-3d-printing/) | 제조사 |
| 핀 굵기 임계값 — 인필 유무 | 직경 5 mm 초과 핀은 페리미터 + 인필로 출력되지만, 5 mm 미만 핀은 페리미터만으로 구성될 수 있다 | — | [Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| 최소 핀·컬럼 크기 (커스텀 설정) | 커스텀 그룹 설정 시 0.019 in. (0.48 mm) 까지 축소 가능 | Stratasys 산업용 FDM, 프로젝트 엔지니어링 협의 필요 | [Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 최소 각인 문자 크기 (수평/수직면) | 상·하단 빌드면 16 point 볼드체, 수직벽 10 point 볼드체. 바깥으로 돌출된 문자는 돌출량이 0.020 in. (0.51 mm) 미만이면 서포트 없이 출력 가능 | Stratasys 산업용 FDM | [Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf) | 제조사 |
| 최소 각인 문자 크기 | Courier New 같은 고정폭(monospaced) 볼드 폰트, 24 point 이상 권장 | Stratasys 산업용 FDM | [Stratasys Direct Manufacturing — FDM Design G…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 뷰로 |
| 최소 양각(돌출) 텍스트 크기 | 0.040 in. (약 1.02 mm) 미만의 양각 문자는 완전히 형상화되지 않거나 매우 취약해질 수 있음 | — | [Xometry Manufacturing Standards — FDM](https://www.xometry.com/manufacturing-standards/) | 뷰로 |
| 최소 음각(engraved) 피처 크기 | Z 레이어면 피처: 깊이 H 0.10 mm (0.004"), 폭 W 0.50 mm (0.020"). 수평 XY 피처: 깊이 D 0.20 mm (0.008"), 높이 H 0.80 mm (0.031"). 수직 XY 피처: 깊이 D 0.20 mm (0.008"), 폭 W 0.50 mm (0.020") | Markforged, Onyx, 100 µm 레이어 | [Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf) | 제조사 |
| 최소 양각(embossed) 피처 크기 + 노즐 배수 규칙 | Z 레이어면: 높이 H 0.10 mm, 폭 W 0.80 mm. 수평 XY: D 0.20 mm, H 0.80 mm. 수직 XY: D 0.20 mm, W 0.80 mm. 중요: 폭 2 mm (0.078") 미만 피처는 양각 폭을 0.4 mm (0.016") 의 정수배로 설계할 것 | Markforged, 0.4 mm 압출 폭 | [Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf) | 제조사 |
| **최소 음각·양각 디테일** (3개 출처) | 수평면: 양각 폭 0.9 mm 초과 × 깊이 0.9 mm 미만, 음각 폭 0.5 mm 초과 × 깊이 0.9 mm 미만. 수직면: 양각 폭 0.9 mm 초과 × 높이 2 mm 미만, 음각 폭 0.5 mm 초과 × 깊이 2 mm 미만 | 압출선 폭 약 0.45 mm | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 〃 | 음각(debossed) 폭 1 mm × 깊이 0.3 mm, 양각(embossed) 폭 1 mm × 높이 0.5 mm. 돌출 문자는 1.5–2 mm 두께 필요. 문자 크기는 상·하면 16 point, 수직벽 10 point 볼드 | Stratasys 산업용 FDM | [Forge Labs — FDM Design Guidelines](https://forgelabs.com/design-guides/fdm) | 뷰로 |
| 〃 | 음각 디테일 폭 0.6 mm × 깊이 2 mm, 양각 디테일 폭 0.6 mm × 높이 2 mm | FDM | [Formlabs — Minimum Wall Thickness for 3D Prin…](https://formlabs.com/blog/minimum-wall-thickness-3d-printing/) | 제조사 |
| 리브·보스 두께 — FDM 에서는 벽 대비 감육 불필요 | "FDM 부품에서는 보스, 리브, 거싯의 벽 두께를 줄일 필요가 없다(It is not necessary to reduce wall thickness of a boss, rib, or gusset in FDM parts)." 보스는 일반적으로 부품 두께와 같거나 최대 0.02 in. (0.5 mm) 얇게 하면 된다 | FDM 전반 | [Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 구멍 치수 보정 — 정량 보정량 | 구멍 직경은 최소 0.2 mm (0.008 in) 키울 것. 반대로 외형 치수는 최소 0.2 mm (0.008 in) 줄일 것 | 데스크탑/벤치탑 FDM, XY 평면 | [Oakland University SECS Senior Design — 3D Pr…](https://www.secs.oakland.edu/~latcha/ME4999/3Dprinting.html) | 대학 |
| 구멍 치수 보정 — 언더사이즈 경향과 대응 | FDM 으로 만든 25 mm (1 in) 미만 구멍은 통상 약간 작게 나온다. 더 엄격한 공차가 필요하면 드릴링·리밍으로 정확도를 확보한다. 모든 재료에서 0.0625 in. (1.6 mm) 까지 구멍 생성 가능. 수평 구멍은 내경 0.200 in. (5.0 mm) 미만이면 서포트를 수동 제거해 재료·시간을 줄일 수 있음 | Stratasys 산업용 FDM | [Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf) | 제조사 |
| 구멍 치수 보정 — 심(seam)과 후가공 | 보스에 있는 구멍을 포함해 구멍은 일반적으로 미세하게 작게 나온다. 각 레이어의 시작·정지 지점 때문에 구멍 내부에 심(seam)이 생길 수 있다. 도면에 임계 피처 공차가 지정되면 후가공에서 보링 또는 리밍으로 직경 정확도를 확보한다 | Stratasys 산업용 FDM | [Stratasys Direct Manufacturing — FDM Design G…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 뷰로 |
| 구멍 치수 보정 — 슬라이서 보정 의존 | 수직축 구멍의 직경 감소는 슬라이싱 프로그램이 반영하는 경우가 많지만 정확도는 편차가 있다. 원하는 정확도를 얻으려면 여러 번의 테스트 프린트가 필요할 수 있다 | — | [Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| 구멍 형상 왜곡 | 0.040 in. (약 1.02 mm) 미만 구멍, 수평 구멍, 돌출부는 레이어의 계단현상(stair-stepping) 때문에 약간 타원형으로 형성된다 | — | [Xometry Manufacturing Standards — FDM](https://www.xometry.com/manufacturing-standards/) | 뷰로 |
| **최소 구멍 직경** (3개 출처) | XY 방향(수직면 구멍) 1.5 mm (0.059"), Z 방향(수평면 구멍) 1.0 mm (0.039") | Markforged, Onyx, 100 µm 레이어 | [Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf) | 제조사 |
| 〃 | 직경 2 mm 미만의 구멍은 모델링하지 않는 것을 권장 | — | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 〃 | 0.5 mm (0.02 in). 수직 구멍이 더 정확하게 출력됨 | Stratasys 산업용 FDM | [Forge Labs — FDM Design Guidelines](https://forgelabs.com/design-guides/fdm) | 뷰로 |
| 첫 레이어 확장(elephant foot) 보정 | 0.4 mm 기본 노즐에서는 0.2 mm 내외 값이 대체로 잘 맞음. Prusa 공식 프로파일에는 기본 활성화되어 있음 | PrusaSlicer, 0.4 mm 노즐 | [Prusa Knowledge Base — Elephant foot compensa…](https://help.prusa3d.com/article/elephant-foot-compensation_114487) | 제조사 |
| 베드 접촉 모서리 처리 (치수·조립 영향) | 빌드 플레이트에 닿는 모든 모서리에 45° 챔퍼 또는 라운드를 넣을 것 | — | [Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| 베드 접촉 모서리 챔퍼 | 약 0.3 mm (첫 레이어 높이 + 레이어 높이) | 빌드 플레이트 접촉 코너 | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 끼워맞춤 틈새 — 억지/중간/헐거운 끼움 (직경 기준) | Press fit(억지) 0.00–0.05 mm (0.00–0.002"), Close fit(중간) 0.05–0.10 mm (0.002–0.004"), Free fit(헐거운) 0.10–0.20 mm (0.004–0.008"). 모두 직경 기준(diametral) 값 = 두 접합 부품 간 치수 차이의 총합 | Markforged 조형기, Onyx, 100 µm 레이어, 기본 설정. 직경(diametral) 기준 | [Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf) | 제조사 |
| 끼워맞춤 틈새 — 헐거운/타이트 | 헐거운 끼움 약 0.2 mm, 타이트 끼움 약 0.1 mm | 압출선 폭 약 0.45 mm | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 끼워맞춤 틈새 — 고정(정적) 조립 vs 운동 조립 | 별도 출력 후 조립하는 정적 조립: 접촉하는 모든 면 사이 최소 0.15 mm (0.006 in). 더 타이트하게 하려면 0.1 mm (0.004 in) + 후가공 기계가공, 헐겁게 하려면 0.2 mm (0.008 in). 운동(moving) 조립: 접촉면 사이 0.3 mm (0.012 in), 기계가공을 전제로 하면 0.2 mm (0.008 in). 위 값은 반경(radial) 기준이며 직경 기준으로는 2배 | 데스크탑/벤치탑 FDM. 반경(radial) 기준 값 | [Oakland University SECS Senior Design — 3D Pr…](https://www.secs.oakland.edu/~latcha/ME4999/3Dprinting.html) | 대학 |
| 끼워맞춤 틈새 — 조립 상태로 함께 출력할 때 | XY 방향 0.015 in. (0.381 mm), Z 방향은 슬라이스 두께 이상 (예: 0.005 in 레이어로 출력하면 Z 클리어런스 0.005 in) | 조립 상태(consolidated assembly)로 함께 출력하는 경우 | [Stratasys Direct Manufacturing — FDM Design G…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 뷰로 |
| 끼워맞춤 틈새 — 함께 출력 vs 따로 출력 | 완전 조립 상태로 출력할 때: Z 클리어런스 최소 = 슬라이스 두께, X/Y 클리어런스 = 권장 최소 벽두께에 기반한 기본 압출 폭 이상. 부품을 따로 출력해 나중에 조립하는 경우: 최소 클리어런스 = FDM 장비 자체의 공차와 같음 | Stratasys 산업용 FDM | [Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 끼워맞춤 틈새 — 압출 폭 배수 규칙 | 클리어런스 끼움은 압출 폭의 1~2배. 예: 노즐 0.6 mm → 압출 폭 0.75 mm → 타이트한 슬라이딩 끼움 약 0.75 mm, 자유롭게 움직이는 러닝 끼움 약 1.5 mm. 억지/중간 끼움에는 0.2 mm 크러시 리브(crush rib)를 원주에 세로로 배치하고 약 2° 테이퍼를 준다 (press fit 은 샤프트 전장에, 1회 조립 전용) | 고온 산업용 FFF, 노즐 0.6 mm / 압출 폭 0.75 mm 예시 | [AON3D — Engineering Fits: How to Design for 3…](https://www.aon3d.com/applications/engineering-fits-how-to-design-for-3d-printed-assemblies/) | 제조사 |
| 끼워맞춤 틈새 — 최소 클리어런스 / 압입 | 최소 클리어런스 0.5 mm (0.02 in), 최소 압입(press fit) 간섭 0.1 mm (0.004 in), 힌지 부시-볼트 간극 최소 0.6 mm | Stratasys 산업용 FDM, 레이어 127–330 µm | [Forge Labs — FDM Design Guidelines](https://forgelabs.com/design-guides/fdm) | 뷰로 |
| 접착 조립부 갭 | 부품 사이 0.004" (0.1 mm) – 0.008" (0.2 mm) | 접착(glue joint) 조립 | [Forerunner3D — FDM Part Design Guide](https://forerunner3d.com/fdm-part-design-guide/) | 뷰로 |
| **나사산 — 직접 조형 최소 크기** (3개 출처) | 1/16 in. (1.6 mm) 직경보다 작은 구멍이나 포스트에는 나사산 조형이 불가능하며, FDM 공정으로 만든 작은 나사산은 권장하지 않음. 나사 시작을 쉽게 하려면 최소 1/32 in. (0.8 mm) 의 "도그 포인트(dog point)" 헤드를 둘 것. 대안은 탭 또는 다이로 후가공 태핑 | Stratasys 산업용 FDM | [Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 〃 | 제조 경험칙으로 0.15 in. (3.81 mm) 보다 작은 나사 구멍, 0.08 in. (2.03 mm) 보다 작은 컬럼/포스트는 피할 것. 도그 포인트 길이는 약 0.040 in. (1.0 mm) | Stratasys 산업용 FDM | [Stratasys Direct Manufacturing — FDM Design G…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 뷰로 |
| 〃 | M5 또는 UNC #10 보다 작은 나사용 나사산은 모델링하지 않는 것을 권장 | 압출선 폭 약 0.45 mm | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 나사산 — 태핑/셀프태핑/열삽입 인서트 홀 치수 | 탭 가공(tapping) 용 홀 = 나사 호칭경(major diameter)의 90%. 셀프태핑 나사용 홀 = 호칭경의 96%. 열삽입 인서트(heat-set insert) 용 홀 = 인서트 외경(OD)의 98% | FFF, 압출선 폭 약 0.45 mm | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 열삽입 인서트 — 주변 보스 벽 두께 | 인서트 실제 외경으로부터 최소 0.080 in. (2.03 mm) 이상의 벽이 인서트를 둘러싸야 함. 이 벽 두께를 확보할 수 없으면 Heli-Coil 이 대안 | Dodge Ultrasert II 황동 인서트 기준(별도 지정이 없는 경우) | [Stratasys Direct Manufacturing — FDM Design G…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 뷰로 |
| 나사 체결 — 인서트 우선 원칙 | 플라스틱에 나사산을 직접 조형하거나 탭 가공하는 대신 금속 열삽입 인서트를 사용할 것. 인서트는 인두로 눌러 삽입해 주변 플라스틱을 재용융시킨다 | Markforged 복합재 FFF | [Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf) | 제조사 |
| 나사 체결 — 인서트/너트가 조형 나사산보다 강함 | 록너트, 매립 너트, 금속 인서트는 모두 FDM 플라스틱에 나사산을 직접 넣는 것보다 강한 체결 방식이다. 체결 하드웨어로는 캡스크류 또는 플랜지 캡스크류 사용을 권장하고, 와셔로 하중을 분산할 것 | FDM 전반 | [Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 나사 체결 — 조형 나사산과 탭 가공의 한계 | 조형 나사산은 권장하지 않으며 FDM 에서 일반적으로 약하다. 열삽입 인서트가 선호 방식. 탭 가공은 더 약한 나사산을 만들어 반복 사용에 부적합하다 | Stratasys 산업용 FDM | [Forge Labs — FDM Design Guidelines](https://forgelabs.com/design-guides/fdm) | 뷰로 |
| **최소 슬롯·간극 폭** (2개 출처) | 최소 갭 0.5 mm — "갭이나 슬롯을 너무 좁게 만들면 서로 융착될 수 있다". 가용성 서포트를 쓰는 중공 형상의 드레인(배출) 홀은 최소 4 mm | Stratasys 산업용 FDM, 가용성 서포트 사용 시 | [Forge Labs — FDM Design Guidelines](https://forgelabs.com/design-guides/fdm) | 뷰로 |
| 〃 | 부품에 갭을 둘 경우 폭을 5 mm 초과로 할 것을 권장. 가능하면 갭을 XY 축 방향으로 배치 | Stratasys F900 / 450mc 산업용 FDM | [GoProto (현 Uptive) — FDM Best Practices & Thi…](https://uptivemfg.com/wp-content/uploads/2023/05/GoProtoFDM-Guide.pdf) | 뷰로 |
| 최소 슬롯·간극 폭 — 비지지 수평 구조 제한 | 압출선 2줄 폭(경험칙 0.9 mm) 을 넘는 비지지 수평 구조는 피할 것 | 압출선 폭 약 0.45 mm | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| **서포트 없이 건널 수 있는 갭(브리징) 폭** (3개 출처) | 1/2 in. (12.7 mm) 이하의 갭을 가로지르는 오버행은 서포트 재료가 필요 없다. 자기지지 각도는 수직 기준 45° 이하 | Stratasys 산업용 FDM | [Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf) | 제조사 |
| 〃 | 5 mm 미만 | — | [Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| 〃 | 최대 10 mm | — | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 베이스 코너 라운드 (워프·치수 안정) | 최소 반경 4 mm | 빌드 플레이트 접촉 코너 | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 구멍 치수 보정 — 슬라이서 보정 원리 (원문 미확인) | 보정량은 실측 오차의 절반. 예: 구멍이 0.5 mm 작게 나오면 +0.25 mm 보정. 주의: Bambu Lab 위키 원문 페이지를 WebFetch 로 열지 못했음(HTTP 402 반복). 검색 스니펫만 근거이므로 수치 확정 금지 | Bambu Studio 슬라이서 파라미터 | [Bambu Lab Wiki — XY hole/contour compensation…](https://wiki.bambulab.com/en/software/bambu-studio/xy-hole-contour-compensation) | ⚠️커뮤니티 |
| 빌드 방향에 따른 정확도 우선순위 | 피처의 OML(외형선)이 X-Y 빌드 평면 상에 그려질 때 그 피처의 정확도가 가장 좋다 | — | [Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf) | 제조사 |
| 임계 치수 배치 원칙 | 3D 프린터는 빌드 플레이트에 평행한 평면에서 더 높은 정밀도를 갖는다. 임계 피처는 빌드 베드와 같은 평면에 놓일 때 최적으로 출력된다 | — | [Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf) | 제조사 |
| 끼워맞춤 검증 방법 (유닛 테스트) | 임계 피처를 본체에서 분리해 1시간 미만으로 출력되는 작은 시편으로 만들고, 클리어런스를 조금씩 바꾼 변형들을 출력·조립해 맞는 값을 고른 뒤 원본 CAD 에 반영할 것 | — | [Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf) | 제조사 |
| 수축 보정 책임 소재 | 수축률은 부품 처리 시 자동 적용되므로 설계에 수축을 반영할 필요가 없다. 대량 생산 시 형상에 따라 기본 수축값을 조정할 수 있다 | Stratasys 산업용 FDM 서비스 이용 시 | [Stratasys Direct Manufacturing — FDM Design G…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 뷰로 |

<details><summary><strong>출처가 밝힌 물리적 이유</strong> (52건)</summary>

- **일반 치수공차 — 산업용 FDM (Stratasys Fortus 360mc/400mc)** — FDM 은 고온에서 열가소성 수지를 적층하므로 부품 공차는 수축 거동에 좌우된다. 전처리 시 수축계수가 자동 적용되나, 열질량과 형상에 따라 기본 수축계수의 적합도가 달라져 부품마다 최종 공차가 변동한다  <sub>[Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf)</sub>
- **일반 치수공차 — 산업용 FDM (Stratasys Fortus 900mc / F900)** — 동일 (열수축 거동 의존)  <sub>[Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf)</sub>
- **일반 치수공차 — 데스크탑 FDM 실측 편차** — 프린트 헤드 폭(통상 0.4 mm)과 용융·냉각 거동 때문에 외형 피처는 바깥으로 커지고 구멍은 안쪽으로 줄어든다  <sub>[Oakland University SECS Senior Design — 3D Pr…](https://www.secs.oakland.edu/~latcha/ME4999/3Dprinting.html)</sub>
- **최소 벽 두께 — 레이어 두께 배수 규칙** — 최소 벽 수치는 내부 인필까지 포함한 내·외벽이 정상적으로 형성되기 위한 두께  <sub>[Stratasys Direct Manufacturing — FDM Design G…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf)</sub>
- **최소 벽 두께 — 단일 컨투어(외곽선 1줄) 최소값** — 이 수치는 단일 컨투어 폭이다. 최소 컨투어 폭으로 여러 레이어를 쌓으면 해당 피처가 취성(brittle)을 띤다. 또한 리브나 서포트 타워 없이 최소두께 수직벽이 넓게 이어지면 워프가 생길 수 있다  <sub>[Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **최소 벽 두께 — 일반 권장값 (동일 문서)** — 권장 최소 벽 두께를 쓰면 취성 문제가 사라진다  <sub>[Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **최소 벽 두께 — 노즐(툴패스) 폭 배수 규칙, 방향별** — FDM 은 이방성 해상도를 갖는 적층 공정이므로 최소 벽 두께는 면 법선 기준이 아니라 빌드 방향 기준으로 계산해야 한다. 두께가 툴패스 폭의 2배와 3배 사이에 있으면 부분 충전이 일어나 보이드(공극)가 생긴다. Z 방향에서는 최소 두께 근처에서 실제 두께가 슬라이스 두께의 배수로 내림 처리된다(예: 0.127 mm 슬라이스에서 0.178 mm 수평벽 → 0.127 mm 로 내려가고 0.051 mm 는 잘려나감)  <sub>[Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf)</sub>
- **최소 벽 두께 — 압출선 폭 배수 규칙** — 이보다 얇은 벽은 출력 성공률이 떨어지고 강도도 약하다  <sub>[Hydra Research (Nautilus FFF 프린터 제조사) — Desig…](https://www.hydraresearch3d.com/design-rules)</sub>
- **최소 벽 두께 — 지지벽 vs 비지지벽** — FDM 은 노즐로 용융 플라스틱을 토출하고 각 레이어가 가열·냉각되므로 얇은 단면은 워프·크랙·박리가 일어나기 쉽다. 벽 두께는 노즐 직경과 패스 간 융착 정도에 좌우된다  <sub>[Protolabs Network — DFM tips for 3D printed p…](https://www.hubs.com/knowledge-base/dfm-tips-for-3d-printed-parts-with-thin-walls/)</sub>
- **최소 벽 두께 — 지지벽 vs 비지지벽** — 벽 두께를 노즐 압출 폭에 정수배로 맞춰야 출력 품질과 구조 건전성이 확보된다  <sub>[Formlabs — Minimum Wall Thickness for 3D Prin…](https://formlabs.com/blog/minimum-wall-thickness-3d-printing/)</sub>
- **최소 벽 두께 — 지지벽 vs 비지지벽** — 비지지벽은 한쪽 면만 연결돼 처지기 쉽다  <sub>[Forge Labs — FDM Design Guidelines](https://forgelabs.com/design-guides/fdm)</sub>
- **최소 피처 크기 — 일반** — 최소 피처 크기는 슬라이스 두께, 툴패스 폭, 방향의 함수다. 최소 두께에 근접한 피처는 해당 방향으로 전처리해 충전이 충분한지 검증해야 하며, 작은 피처에는 커스텀 툴패스 파라미터가 필요한 경우가 많다  <sub>[Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf)</sub>
- **최소 부품 치수 (핀·리브 기준선)** — 최소 부품 크기는 각 비드의 압출 폭·높이에 제한된다. 이 값은 부품이 성공적으로 출력되는 데 필요한 최소 루프(roof)·플로어(floor) 레이어 수와 쉘 수에서 도출된 것  <sub>[Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf)</sub>
- **최소 핀·포스트 직경** — 직경이 너무 작은 포스트는 정밀하게 출력되지 않는다. 높은 포스트는 레이어 라인을 따라 전단(shear)이 일어나기 쉬우므로 다웰·핀 삽입을 고려하고, 접합부 모서리는 필렛으로 응력집중을 줄일 것  <sub>[Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf)</sub>
- **최소 핀 직경** — 최소 2개의 완전한 페리미터(외곽선)가 출력되도록 보장하기 위함  <sub>[Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules)</sub>
- **최소 핀 직경** — 방향, 노즐 크기, 핀 길이에 따라 달라진다  <sub>[Forge Labs — FDM Design Guidelines](https://forgelabs.com/design-guides/fdm)</sub>
- **핀 굵기 임계값 — 인필 유무** — 작은 핀은 인필 재료가 없어 결합이 약해지고 부러지기 쉽다  <sub>[Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/)</sub>
- **최소 핀·컬럼 크기 (커스텀 설정)** — 최소 핀/컬럼 크기는 부품 방향, 팁(노즐) 크기, 길이의 함수  <sub>[Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **최소 각인 문자 크기 (수평/수직면)** — 수직 문자를 안쪽으로 음각하면 FDM 의 작은 간격 브리징 능력 덕분에 문자용 서포트를 대개 제거할 수 있다  <sub>[Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf)</sub>
- **최소 각인 문자 크기** — 이 크기의 고정폭 폰트는 재료·레이어 높이·표면 방향과 무관하게 대체로 선명하고 판독 가능한 문자를 만든다  <sub>[Stratasys Direct Manufacturing — FDM Design G…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf)</sub>
- **최소 음각(engraved) 피처 크기** — 음각 피처가 너무 작으면 모델의 나머지 면에 묻혀 구분되지 않는다  <sub>[Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf)</sub>
- **최소 양각(embossed) 피처 크기 + 노즐 배수 규칙** — 0.4 mm 는 플라스틱 압출 1줄의 폭이며, 정수배로 맞추지 않으면 피처 내부에 갭(빈틈)이 생긴다. 양각 피처가 너무 작으면 주변 면에 묻힌다  <sub>[Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf)</sub>
- **리브·보스 두께 — FDM 에서는 벽 대비 감육 불필요** — FDM 부품은 보스·리브로 지지되는 중공 설계 대신 솔리드로 만드는 편이 빌드 시간과 서포트 재료를 줄인다. 보스는 거싯이나 리브로 지지해야 견딜 수 있는 응력이 커진다  <sub>[Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **구멍 치수 보정 — 정량 보정량** — 프린트 헤드 폭(통상 0.4 mm)과 재료의 용융·냉각 거동 때문에 외형 피처는 바깥으로 자라고 구멍은 안쪽으로 수축한다  <sub>[Oakland University SECS Senior Design — 3D Pr…](https://www.secs.oakland.edu/~latcha/ME4999/3Dprinting.html)</sub>
- **구멍 치수 보정 — 언더사이즈 경향과 대응** — 최소 구멍 크기는 재료마다 팽창·수축률이 다르기 때문에 사용 재료에 따라 달라진다. 구멍을 자기지지형 다이아몬드나 눈물방울 형상으로 재설계하면 구멍 크기와 무관하게 서포트가 불필요해진다  <sub>[Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf)</sub>
- **구멍 치수 보정 — 심(seam)과 후가공** — FDM 빌드 과정에서 각 레이어의 시작점과 정지점이 존재하기 때문에 내부 심이 생긴다  <sub>[Stratasys Direct Manufacturing — FDM Design G…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf)</sub>
- **구멍 형상 왜곡** — 레이어에 의한 계단현상(stair-stepping)  <sub>[Xometry Manufacturing Standards — FDM](https://www.xometry.com/manufacturing-standards/)</sub>
- **최소 구멍 직경** — 직경이 너무 작은 구멍은 출력 중 막힐 수 있거나 부정확하게 나온다. 수평면 구멍(Z)이 수직면 구멍(XY)보다 더 정밀하게 출력된다  <sub>[Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf)</sub>
- **최소 구멍 직경** — 구멍이 제대로 형상화되도록 하기 위함이며, 작게 나온 구멍은 출력 후 드릴로 정확도를 맞출 수 있다  <sub>[Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules)</sub>
- **첫 레이어 확장(elephant foot) 보정** — 출력 시 첫 레이어가 가열된 베드에 눌려(squished) 설계보다 폭이 넓어지므로, 이 설정이 첫 레이어를 축소해 보정한다. PrusaSlicer 는 첫 레이어의 얇은 선을 자동 감지해 과도하게 줄이지 않는다  <sub>[Prusa Knowledge Base — Elephant foot compensa…](https://help.prusa3d.com/article/elephant-foot-compensation_114487)</sub>
- **베드 접촉 모서리 처리 (치수·조립 영향)** — 조립과 치수에 영향을 주는 elephant's foot 벌어짐과 워핑 문제를 줄인다  <sub>[Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/)</sub>
- **베드 접촉 모서리 챔퍼** — 첫 레이어가 눌려 생기는 립(lip) 형성을 줄인다  <sub>[Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules)</sub>
- **끼워맞춤 틈새 — 억지/중간/헐거운 끼움 (직경 기준)** — Press fit 은 냉간 압입으로 힘을 가해야 조립되고, Close fit 은 손으로 조립·분해 가능하며 클리어런스가 거의 없고, Free fit 은 조립 후 자유롭게 미끄러지거나 회전한다. 재료와 형상에 따라 세부값은 달라진다  <sub>[Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf)</sub>
- **끼워맞춤 틈새 — 헐거운/타이트** — 재료 수축과 압출 공차를 흡수하기 위함  <sub>[Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules)</sub>
- **끼워맞춤 틈새 — 고정(정적) 조립 vs 운동 조립** — 조립 상태로 함께 출력하는 경우에는 서포트 재료가 들어갈 여유 공간이 추가로 필요하다  <sub>[Oakland University SECS Senior Design — 3D Pr…](https://www.secs.oakland.edu/~latcha/ME4999/3Dprinting.html)</sub>
- **끼워맞춤 틈새 — 조립 상태로 함께 출력할 때** — 빌드 중 접합 부품끼리 서로 융착(fusing)되는 것을 막기 위해 충분한 클리어런스가 필요하다  <sub>[Stratasys Direct Manufacturing — FDM Design G…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf)</sub>
- **끼워맞춤 틈새 — 함께 출력 vs 따로 출력** — 접합 부품이 서로 융착되지 않도록 적절한 클리어런스를 줘야 한다  <sub>[Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **끼워맞춤 틈새 — 압출 폭 배수 규칙** — 압출된 필라멘트 비드는 이론적 경로보다 약간 부풀어 나오므로 비드 폭 편차와 표면 요철을 보상해야 한다. 크러시 리브는 조립 시 국부적으로 변형되어 주변 형상의 응력을 최소화하면서 제어된 간섭을 만든다. 또한 감산가공용 ISO 286 은 재료압출 공정의 큰 치수 편차 때문에 FDM 3D 프린팅에는 대체로 무의미하다고 명시  <sub>[AON3D — Engineering Fits: How to Design for 3…](https://www.aon3d.com/applications/engineering-fits-how-to-design-for-3d-printed-assemblies/)</sub>
- **끼워맞춤 틈새 — 최소 클리어런스 / 압입** — 클리어런스가 부족하면 부품이 서로 융착된다  <sub>[Forge Labs — FDM Design Guidelines](https://forgelabs.com/design-guides/fdm)</sub>
- **나사산 — 직접 조형 최소 크기** — 조형 나사산은 날카로운 모서리를 피하고 루트에 라운드를 줘야 한다. 플라스틱 부품에서 날카로운 모서리는 응력집중부가 되기 때문. 루트와 크레스트가 둥근 ACME 나사 형상이 FDM 에서 잘 작동한다  <sub>[Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **나사산 — 직접 조형 최소 크기** — 사출성형과 마찬가지로 날카로운 모서리가 플라스틱 부품의 응력집중부가 되므로 루트에 라운드를 준다. 도그 포인트 설계는 나사산이 빌드 챔버 안에서 아래를 향해 서포트에 둘러싸일 때 조형을 쉽게 해 준다  <sub>[Stratasys Direct Manufacturing — FDM Design G…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf)</sub>
- **나사산 — 직접 조형 최소 크기** — 그보다 작은 나사산은 해상도 한계 때문에 제 기능을 하지 못한다  <sub>[Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules)</sub>
- **나사 체결 — 인서트 우선 원칙** — 주변 플라스틱이 재용융(reflow)되면서 국부적으로 등방성(isotropic) 강도를 만든다. 인서트는 조형 나사산이나 탭 가공 플라스틱 나사산보다 강하고 수명이 길다  <sub>[Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf)</sub>
- **나사 체결 — 인서트/너트가 조형 나사산보다 강함** — 캡스크류의 평평한 면이 다방향 응력에 의한 부품 균열을 방지하고, 와셔는 가능한 한 넓은 면적으로 하중을 분산한다  <sub>[Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **최소 슬롯·간극 폭** — 너무 좁으면 갭/슬롯이 융착되고, 서포트 재료 제거도 어려워진다  <sub>[Forge Labs — FDM Design Guidelines](https://forgelabs.com/design-guides/fdm)</sub>
- **최소 슬롯·간극 폭** — 필요 시 서포트 재료를 제거할 수 있게 하기 위함. XY 축 방향 배치는 해상도를 확보하고 서포트 필요성을 없앤다  <sub>[GoProto (현 Uptive) — FDM Best Practices & Thi…](https://uptivemfg.com/wp-content/uploads/2023/05/GoProtoFDM-Guide.pdf)</sub>
- **최소 슬롯·간극 폭 — 비지지 수평 구조 제한** — 출력 실패까지는 아니지만 이보다 크면 외관 결함이 생긴다  <sub>[Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules)</sub>
- **서포트 없이 건널 수 있는 갭(브리징) 폭** — 자기지지 각도는 재료와 툴패스 파라미터에 따라 약간 달라진다  <sub>[Stratasys — Designing for FDM Production Part…](https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf)</sub>
- **서포트 없이 건널 수 있는 갭(브리징) 폭** — 브리지가 5 mm 미만이 아니면 처짐이나 서포트 자국이 어느 정도 항상 남는다  <sub>[Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/)</sub>
- **서포트 없이 건널 수 있는 갭(브리징) 폭** — 이보다 긴 브리지는 수직 서포트 구조 없이는 결함 위험이 있다  <sub>[Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules)</sub>
- **베이스 코너 라운드 (워프·치수 안정)** — 둥근 코너는 냉각 수축력을 분산시키는 반면 날카로운 모서리는 응력을 집중시킨다  <sub>[Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules)</sub>
- **끼워맞춤 검증 방법 (유닛 테스트)** — 3D 프린팅은 형상 의존적 공정이므로 권장값이 모든 구현을 반영하지 못한다  <sub>[Markforged — Design Guide for 3D Printing wit…](https://static.markforged.com/downloads/CompositesDesignGuide.pdf)</sub>

</details>

### ⚠️ 1-X. 사출성형 규칙 — FDM에 해당 없음

아래는 **사출성형 기준**입니다. FDM에는 적용되지 않거나 다르게 적용됩니다.
특히 **리브 두께 = 벽의 50–60 %** 규칙은 **싱크마크 방지**용이고, FDM은 층별 적층이라 싱크마크가 없습니다.

| 항목 | 값 | 조건 | 출처 | 등급 |
|---|---|---|---|---|
| 리브 두께 = 벽의 50~60% 규칙 (사출성형 규칙, FDM 비적용) | 이 규칙은 사출성형의 싱크마크 방지용이며 FDM 설계 규칙이 아니다. Stratasys 공식 가이드는 정반대로 "FDM 부품에서 보스·리브·거싯의 벽 두께를 줄일 필요가 없다" 고 명시하며, 같은 문서에서 드래프트 각도도 "FDM 부품에는 불필요(Draft is unnecessary in FDM parts)" 라고 밝힌다. 단, 리브를 사출성형과 유사하게… | FDM 전반 | [Stratasys Direct Manufacturing — FDM Design G…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | [사출] 뷰로 |
| 언더컷·O링 홈 | FDM 은 적층 공정이므로 O링 홈 같은 언더컷 형상을 제조상 문제 없이 그대로 만들 수 있다 (사출성형의 언더컷 제약이 적용되지 않음) | FDM 전반 | [Stratasys — FDM Design Guidelines (Part Desig…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | [사출] 제조사 |

### 1-C. 출처 간 충돌 (17건)

**FDM 일반 치수공차 하한값 — 동일 발행처(Protolabs Network) 내부 모순**

> Manufacturing Standards 페이지: Prototyping FDM ±0.5% (하한 ±0.5 mm), Industrial FDM ±0.3% (하한 ±0.3 mm) [https://www.hubs.com/manufacturing-standards/] ↔ What is FDM 페이지: Desktop FDM ±0.5% (하한 ±1.0 mm), Industrial FDM ±0.3% (하한 ±0.2 mm) [https://www.hubs.com/knowledge-base/what-is-fdm-3d-printing/]. 백분율은 일치하나 하한값이 데스크탑에서 2배, 산업용에서 1.5배 차이

**데스크탑/시제품급 FDM 일반 공차**

> Protolabs Network(Manufacturing Standards): ±0.5%, 하한 ±0.5 mm ↔ Protolabs Network(What is FDM): ±0.5%, 하한 ±1.0 mm ↔ Raise3D: ±0.5%, 하한 ±0.5 mm ↔ Xometry: 첫 1인치 ±레이어 1장분 + 인치당 ±0.002" (누적식, 백분율 아님) ↔ Oakland University: 방향 무관 0.1–0.2 mm 편차

**산업용 FDM 일반 공차**

> Protolabs Network: ±0.3% (하한 ±0.3 mm 또는 ±0.2 mm, 페이지별 상이) ↔ Forge Labs: ±0.3% (최소 ±0.25 mm), TPU 92A 는 ±0.3% (최소 ±0.15 mm) ↔ Stratasys Fortus 360/400mc: ±0.005 in (±0.127 mm) 또는 ±0.0015 in 중 큰 값 ↔ Stratasys F900: ±0.0035 in (±0.089 mm) 또는 ±0.0015 in 중 큰 값. 표현 방식(백분율 vs 절대치+비율) 자체가 다르므로 직접 비교 불가

**최소 벽 두께 — 기준 자체가 다름 (노즐 배수 vs 레이어 배수)**

> 레이어(슬라이스) 배수 기준 — Stratasys Direct: 권장 최소 벽 = 레이어 두께의 약 4배 (0.25 mm 레이어 → 1.00 mm) ↔ 툴패스(노즐) 배수 기준 — Stratasys Best Practice: XY 최소 = 툴패스 폭의 2배, 안전 권장 = 3배 (0.25 mm 슬라이스 → 1.22 mm), Z 최소 = 레이어 두께 ↔ 노즐 직경 배수 — Protolabs Network: 노즐의 2~3배, 통상 0.8–1.2 mm ↔ 압출선 배수 — Hydra Research: 압출선 2줄 = 0.9 mm ↔ Formlabs: 1 mm 이지만 0.4 mm 노즐에서는 0.4 배수인 1.2 mm 로 올릴 것

**최소 벽 두께 — 절대값**

> Stratasys(단일 컨투어, 0.25 mm 슬라이스): 0.50 mm ↔ Protolabs Network(thin-wall DFM): 0.8 mm ↔ Hydra Research: 0.9 mm ↔ Formlabs: 1 mm (0.4 mm 노즐이면 1.2 mm) ↔ Forge Labs: 1 mm ↔ Stratasys(일반 권장, 0.25 mm 슬라이스): 1.02 mm ↔ Stratasys Best Practice(안전 권장, 0.25 mm 슬라이스): 1.22 mm ↔ Oakland University: 솔리드 1.5 mm / 중공 2.5–3 mm. 최소 0.50 mm 부터 최대 3 mm 까지 6배 차이

**지지벽(supported) vs 비지지벽(unsupported) 최소 두께 구분**

> 구분 없이 동일 값을 제시하는 출처 3곳 — Protolabs Network: 0.8 mm / 0.8 mm, Formlabs: 1 mm / 1 mm, Forge Labs: 1 mm / 1 mm(단 비지지벽은 처짐 우려 명시) ↔ Stratasys 는 지지/비지지 대신 빌드 방향(Z 최소 = 레이어 두께, XY 최소 = 툴패스 폭 2배)으로 구분하며 지지/비지지 구분을 쓰지 않음. 검색 스니펫에서 흔히 보이는 "비지지벽 = 노즐 3배, 지지벽 = 노즐 2배" 규칙은 1차 출처(제조사·서비스뷰로 공식 문서)에서 확인하지 못했으므로 채택하지 않음

**끼워맞춤 틈새 절대값 — 최대 20배 차이**

> Markforged(직경 기준): press 0.00–0.05 mm / close 0.05–0.10 mm / free 0.10–0.20 mm ↔ Hydra Research: 타이트 0.1 mm / 헐거움 0.2 mm ↔ Oakland University(반경 기준): 정적 0.15 mm(타이트 0.1, 헐거움 0.2) / 운동 0.3 mm ↔ Stratasys Direct(함께 출력 시): XY 0.381 mm ↔ Forge Labs: 최소 클리어런스 0.5 mm, 압입 간섭 0.1 mm ↔ AON3D: 압출 폭의 1~2배, 0.6 mm 노즐 기준 슬라이딩 0.75 mm / 러닝 1.5 mm. 주의: 직경(diametral) 기준과 반경(radial) 기준이 섞여 있어 그대로 비교하면 2배 오차가 난다

**나사산 직접 조형 최소 크기 — Stratasys 자체 문서 간 모순 포함**

> Stratasys 공식(2015/2017판): 1/16 in. (1.6 mm) 직경 미만 구멍·포스트는 불가 ↔ Stratasys Direct(2019판): 0.15 in. (3.81 mm) 미만 나사 구멍, 0.08 in. (2.03 mm) 미만 컬럼/포스트를 피할 것 ↔ Hydra Research: M5 / UNC #10 미만은 모델링 비권장. 같은 회사 문서에서도 1.6 mm 와 3.81 mm 로 2배 이상 차이

**도그 포인트 헤드 치수**

> Stratasys 공식(2017판): 최소 1/32 in. (0.8 mm) ↔ Stratasys Direct(2019판): 약 0.040 in. (1.0 mm) 길이 ↔ Forerunner3D: 최소 1/32 in. (0.8 mm)

**각인 문자 최소 크기 — Stratasys 자체 문서 간 모순**

> Stratasys 공식 FDM Design Guidelines / FDM Best Practice: 상·하단 빌드면 16 pt 볼드, 수직벽 10 pt 볼드 ↔ Stratasys Direct(2019판): 고정폭 볼드 폰트 24 pt 이상. Forge Labs 는 16 pt / 10 pt 볼드를 그대로 따름

**최소 음각·양각 디테일 치수**

> Markforged: 음각 폭 0.50 mm × 깊이 0.10–0.20 mm, 양각 폭 0.80 mm × 높이 0.10–0.20 mm (그리고 2 mm 미만 양각은 0.4 mm 정수배) ↔ Hydra Research: 양각 폭 >0.9 mm × 깊이 <0.9 mm, 음각 폭 >0.5 mm ↔ Formlabs: 음각 0.6 mm 폭 × 2 mm 깊이, 양각 0.6 mm 폭 × 2 mm 높이 ↔ Forge Labs: 음각 1 mm 폭 × 0.3 mm 깊이, 양각 1 mm 폭 × 0.5 mm 높이 ↔ Xometry: 0.040 in.(1.02 mm) 미만 양각은 형상화 실패 가능. 깊이 규정이 특히 상충 — Formlabs 는 2 mm 깊이를 최소로, Hydra 는 0.9 mm 를 최대로 제시(방향이 반대)

**최소 구멍 직경**

> Forge Labs: 0.5 mm ↔ Markforged: XY 1.5 mm / Z 1.0 mm ↔ Stratasys: 0.0625 in. (1.6 mm) — 전 재료 공통 ↔ Hydra Research: 2 mm ↔ Xometry: 0.040 in.(1.02 mm) 미만은 타원화 ↔ Oakland University: 프린트 헤드 폭(약 0.4 mm) 정도가 한계

**최소 슬롯·간극 폭 — 10배 차이**

> Forge Labs: 최소 0.5 mm (더 좁으면 융착) ↔ Hydra Research: 비지지 수평 구조는 0.9 mm 이하로 ↔ GoProto/Uptive: 5 mm 초과 권장 (서포트 제거를 위해). 목적이 다름 — 0.5/0.9 mm 는 "융착·외관" 기준, 5 mm 는 "서포트 제거 가능성" 기준

**서포트 없이 건널 수 있는 브리지 길이**

> Protolabs Network: 5 mm 미만 ↔ Hydra Research: 최대 10 mm ↔ Stratasys / GoProto: 1/2 in. (12.7 mm) 이하

**핀·포스트 최소 직경**

> Stratasys(커스텀 설정): 0.48 mm ↔ Markforged: XY 1.6 mm / Z 2.0 mm ↔ Hydra Research: 1.8 mm ↔ Formlabs: 3 mm ↔ Forge Labs: 3 mm ↔ Protolabs Network: 5 mm 미만이면 인필 없이 페리미터만으로 출력되어 취약

**ISO 286 끼워맞춤 체계의 FDM 적용 가능성**

> AON3D: 감산가공용 ISO 286 은 재료압출 공정의 치수 편차가 커서 FDM 에는 "대체로 무의미(mostly irrelevant)" ↔ Stratasys / Markforged 등은 ISO 286 을 언급하지 않고 자체 정성적 등급(press/close/free fit)만 제시. ISO 286 등급으로 FDM 공차를 규정한 제조사 공식 출처는 발견되지 않음

**오버행 자기지지 한계각**

> Stratasys / GoProto / Protolabs Network: 수직 기준 45° ↔ Markforged: 수평 기준 40°(Eiger 는 45° 미만에서 서포트 생성) ↔ Hydra Research: 수직 기준 최대 50°(최신 프린터는 어렵게 70°까지). 기준면(수직 기준 vs 수평 기준)이 달라 그대로 비교하면 안 됨

---

## 2. 형상 설계

수집 39건 (FDM 37 · 사출 2)

| 항목 | 값 | 조건 | 출처 | 등급 |
|---|---|---|---|---|
| 오버행 최대 각도 (기본 45° 규칙) | 45° (수직축 기준). "an overhang can usually be printed up to 45° without compromising quality. At 45°, the newly printed layer is supported by 50% of the previous layer." | 일반 FDM, 재료 무관 일반 규칙 | [Protolabs Network (구 3D Hubs) — How to design…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| 오버행 최대 각도 — 제조사 공식 범위 | 45~60°. "A 3D printer can cleanly print overhanging structures with an angle between 45 and 60 degrees." 단 "For smaller nozzles, like 0.25 mm, the angle might be less than 45 degrees." | 노즐경 의존. 0.25 mm 소구경 노즐에서는 45° 미만으로 떨어짐 | [Prusa Knowledge Base — Modeling with 3D print…](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135) | 제조사 |
| 45° 규칙의 예외 — 냉각 강화 시 실측 각도 | 75°. "Our FDM printer models with Nextruder and 360° cooling can print overhangs of up to 75° without supports." — 조사한 출처 중 제조사가 명시한 가장 큰 정량값 | Prusa Nextruder 탑재 + 360° 파트 쿨링 장착 기종 한정 | [Prusa Knowledge Base — Modeling with 3D print…](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135) | 제조사 |
| 45° 규칙의 예외 — 냉각 강화 시 실측 각도 (프린터 제조사 2) | 70°. 오버행 권장값은 "< 50°"이나, "modern printers can achieve reasonable overhang performance up to 70°" (프린터·재료 의존) | 프린터·재료 의존. 기본 권장은 50° 미만 | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 45° 규칙의 예외 — 냉각 강화 시 각도 (일반 서술) | 60° 이상. "With good airflow, many printers can handle 60 degrees or more." 기본은 "Most FDM printers can handle angles up to 45 degrees without supports" | 양호한 에어플로우(part cooling) 확보 시 | [Snapmaker — The Ultimate Guide to the 45-Degr…](https://www.snapmaker.com/blog/45-degree-rule-3d-printing/) | 제조사 |
| 오버행 최대 각도 — 수평 기준 표기 (주의: 기준축 다름) | 수평 기준 40°. "Minimum unsupported overhang angle θ: 40°. This is the minimum angle to the horizontal at which a feature of a part can print without needing supports to hold it up. Eiger will generate supports for angles below 45°, but may no… | Markforged 복합재 FFF, Eiger 슬라이서 기본 임계값은 45°(수평 기준) | [Markforged Composites Design Guide V1 (리셀러 AW…](https://www.awp1.com/wp-content/uploads/2018/10/CompositesDesignGuide_V1.pdf) | 제조사 |
| 오버행 최대 각도 (프린터 제조사 3) | 45° (수직 기준). "Overhangs that exceed 45° are susceptible to drooping and may require supports." | 고온 산업용 FFF 포함 일반 | [AON3D — Design for Additive Manufacturing Gui…](https://www.aon3d.com/hardware/dfam-guide/) | 제조사 |
| 오버행 최대 각도 (대학 랩 가이드) | 45°. "Supports must be added to surfaces that are angled more than 45 degrees away from the vertical direction." | 수직축 기준 각도 | [Stanford Lab64 — FDM Rules of Thumb](https://lab64.stanford.edu/hiddenoutdated-items/fdm-rules-of-thumb) | 대학 |
| 오버행 임계각 — 피어리뷰 실측 (원문 미열람) | PLA 수평 기준 약 20~25°, PETG 약 25~30° 까지 형상 적합(IOI 벽 적층 전략). 수직축 환산 시 PLA 약 65~70°. 논문은 45° 관행이 "originates from empirical practice and does not consistently represent process-specific behavior" 라고 지적. ※ 원문 페이지가 HTTP 402(페이월)로 열리지 않아 검색 결과 요약만… | 5~85° 를 5° 간격으로 시험, 벽 적층 전략 3종(IO/OI/IOI) 비교. PLA/PETG | [Mititelu 외, Investigation of the Critical Ove…](https://onlinelibrary.wiley.com/doi/full/10.1002/masy.70376) | ⚠️커뮤니티 |
| 브리징 최대 스팬 | 5 mm. "sagging or marks from support material are to some extent always present unless the bridge is less than 5mm." | 표면 품질이 중요한 경우 기준 | [Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| 브리징 최대 스팬 (프린터 제조사) | 10 mm. "Horizontal bridges without support should not be longer than 10 mm to avoid print defects and failures." | 무지지 수평 브리지. 더 긴 스팬은 서포트나 수직 구조 추가 권장 | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 브리징 최대 스팬 (프린터 제조사 2) | 20 mm. "Unsupported bridges greater than 20 mm will likely require supports." | 재료·압출온도 의존 | [AON3D — Design for Additive Manufacturing Gui…](https://www.aon3d.com/hardware/dfam-guide/) | 제조사 |
| 브리징 최대 스팬 — 논문이 인용한 업계 실무값 | 10 mm. 논문 본문: 업계 경험 데이터는 "a practical limit of 10 mm for the span length" 를 제시하나, 설계·공정 파라미터 최적화로 이 제약을 넘길 수 있음을 실험으로 보임. 시험 스팬 60/100/140 mm, 좌굴 임계 거더 폭은 스팬 60→140 mm 에서 1.2→4.3 mm 로 선형 증가 | PLA, FFF, 단일 스트랜드 및 거더 형상 | [He, Zhu, Zhang, Yang — Investigation on Bridg…](https://pmc.ncbi.nlm.nih.gov/articles/PMC12845589) | 논문 |
| 브리징 최대 스팬 (제조사, 원문 미열람) | 일반 필라멘트 10 mm 갭까지 무지지 가능, 능동 냉각 등 최적화 시 Tough PLA 로 25 mm 폭 브리지 인쇄 가능. ※ ultimaker.com 원문이 HTTP 403 으로 차단되어 검색 결과 요약만 확인 — 수치 미검증 | UltiMaker 프린터 + Tough PLA + 능동 냉각 최적화 시 25 mm | [UltiMaker — Design for FFF 3D printing: Maxim…](https://ultimaker.com/learn/design-for-fff-3d-printing-maximize-your-success/) | ⚠️커뮤니티 |
| 수평 구멍 — 티어드롭 적용 기준 (직경) | 직경 10 mm 초과 시. "The use of a 'teardrop' hole is recommended for holes larger than 10 mm." | 수평축(빌드플레이트와 평행한 축) 구멍 | [Pollen AM — Integration of holes in the 3D pr…](https://www.pollen.am/design_guidelines_holes/) | 제조사 |
| 수평 구멍 — 티어드롭 오프셋 치수 | 오프셋 a ≈ 0.3 mm (= 레이어 높이와 동일). 100 μm 등 얇은 레이어에서는 2×a 사용 | 레이어 높이 0.3 mm 기준. 얇은 레이어에서는 2배 | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 수평 구멍 — 최소 직경 및 티어드롭 권장 | 수평(벽 관통) 구멍 최소 직경 2.0 mm, 구멍 상부가 오버행이 되므로 티어드롭 형상 권장. 수직 구멍은 최소 1.0 mm | 정밀 끼워맞춤이 필요하면 언더사이즈로 뽑고 드릴 가공 권장 | [Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| 수평 구멍 — 티어드롭 꼭지각 | 45° 티어드롭 프로파일. "Keep critical overhangs at approximately 45° or less from the vertical axis" 와 함께 수평 힌지 구멍에 45° 티어드롭 프로파일 적용을 권장 (꼭지각 자체를 수치로 정의한 문장은 없음) | 프린트인플레이스 관절/힌지의 수평 구멍 | [Sovol — Print-in-Place 3D Printing: How to De…](https://www.sovol3d.com/blogs/news/print-in-place-3d-printing-how-to-design-hinges-joints-and-moving-parts-that-actually-work) | 제조사 |
| 수평 구멍 — 티어드롭 실측 보정(절단형 티어드롭) | "truncated teardrop" 사용. 슬라이서가 레이어 중앙에서 모델을 샘플링해 계단 근사하므로 상·하단 모서리가 원 안으로 파고든다. 해결책은 모델을 반 레이어 위·아래로 이동시킨 형상의 hull 을 취하는 것. 브리지 처짐은 약 0.15 mm 로 추정. 6 mm 절단형 티어드롭 / 0.25 mm 레이어로 검증, 플러그 게이지가 모든 구멍에 들어감 | 0.25 mm 레이어, 6 mm 구멍. NopSCADlib teardrop_plus() 로 구현 | [HydraRaptor (nophead) — Horiholes](https://hydraraptor.blogspot.com/2020/07/horiholes_36.html) | ⚠️커뮤니티 |
| 필렛 vs 챔퍼 사용 기준 | 바닥을 향하는(아래보기) 모서리에는 필렛 금지, 챔퍼 사용. "If oriented towards the print bed, fillets create a very steep overhang, which negatively affects the surface of the object. For this reason, use chamfer instead if a perfect part finish is a priority." | 표면 품질이 우선일 때. PrusaSlicer 가변 레이어 높이로 일부 개선 가능 | [Prusa Knowledge Base — Modeling with 3D print…](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135) | 제조사 |
| 필렛 vs 챔퍼 사용 기준 (제조사 2) | "do not use downward facing fillets" — 아래보기 필렛은 미관·표면 품질이 나빠지므로 챔퍼로 대체 | 빌드플레이트를 향하는 모서리 | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 필렛 vs 챔퍼 사용 기준 (제조사 3) | "Adding fillets ensures smooth edge transitions and reduces stress concentrations at corners. Filleting edges normal to the print bed reduces the potential for warping, while chamfering edges flush with the build plate makes part removal e… | 복합재 FFF (Markforged), 그러나 일반 FFF 형상 규칙으로 서술됨 | [Markforged Composites Design Guide V1 (리셀러 AW…](https://www.awp1.com/wp-content/uploads/2018/10/CompositesDesignGuide_V1.pdf) | 제조사 |
| 필렛 vs 챔퍼 — 3D 프린팅에서 필렛의 필요성 | "Because 3D printing is an additive process, there's no need to design a part assuming a tool will need to move around it... Fillets are sometimes added for stress relief... but beyond that, there's little need for them." (CNC 최소 필렛 0.4 mm… | FDM 등 적층 공정 일반. 기사 내 0.4 mm 등 수치는 CNC 전용 | [Fictiv — Fillets: When to Use 'Em, When to Lo…](https://www.fictiv.com/articles/fillets-when-to-use-em-when-to-lose-em) | 뷰로 |
| 바닥 챔퍼 크기 — 엘리펀트풋 대응 | 약 0.3 mm (초기 레이어 높이 + 레이어 높이) | 빌드플레이트 접촉 모서리 | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 바닥 챔퍼 — 각도/형상 규칙 | "include a 45° degree chamfer or radius on all edges of an FDM part touching the build plate" (치수는 미지정, 각도만 45°) | 조립·전체 치수가 기능상 중요한 파트 | [Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| 바닥 챔퍼 크기 (제조사 3, 프린트인플레이스) | 0.5 mm ~ 1.0 mm × 45° 챔퍼. "Apply a 0.5 mm to 1.0 mm × 45° chamfer to the bottom edges of both the pin and the surrounding socket." | 프린트인플레이스 핀/소켓 바닥 모서리 | [Sovol — Print-in-Place 3D Printing](https://www.sovol3d.com/blogs/news/print-in-place-3d-printing-how-to-design-hinges-joints-and-moving-parts-that-actually-work) | 제조사 |
| 엘리펀트풋 — 챔퍼 대신 슬라이서 보정 | 0.2 mm. "Values around 0.2 mm usually work well for the default 0.4 mm nozzle." (Prusa 공식 문서는 바닥 챔퍼를 권장하지 않고 슬라이서 elephant foot compensation 을 제시) | 0.4 mm 노즐 기본값 | [Prusa Knowledge Base — Elephant foot compensa…](https://help.prusa3d.com/article/elephant-foot-compensation_114487) | 제조사 |
| 모서리 라운딩 — 워핑 방지용 반경 | R > 4 mm (빌드플레이트 접촉 바닥 코너) | 대형 파트, 빌드플레이트 접촉 코너 | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 모서리 라운딩 — 워핑 방지 (정성) | 내부 날카로운 코너를 필렛으로 대체. "replacing sharp internal corners with fillets (rounded corners) prevents stress concentrations" — 반경 수치는 제시하지 않음 | 워핑 취약 재료·대면적 파트 | [Protolabs Network — What are the key design e…](https://www.hubs.com/knowledge-base/key-design-considerations-3d-printing/) | 뷰로 |
| 지지 없이 인쇄 가능한 형상 규칙 — YHT 규칙 | Y = 완만히 벌어지는 형상, 자립 가능 ("Generally speaking 45 degrees or less is perfectly safe"). H = 두 기둥 사이를 브리징, "relatively safe as well". T = 허공으로 내미는 90° 오버행, "right out as is" — "Dangling out into open air with nothing to latch on to will result … | Y 는 45° 이하가 안전 (본문 내 최대 70° 사례 일화적 언급). H 는 브리징 한계 거리 별도 확인 필요 | [3D Printing Professor — Designing with suppor…](https://www.3dpprofessor.com/2014/05/15/3d-printing-tip-designing-with-supports-in-mind-and-the-yht-rule/) | ⚠️커뮤니티 |
| 최소 필렛 반경 — FDM 근거 | > ø1 mm. Hydra Research 가 제시한 FFF 최소 필렛 반경. 단 출처는 물리적 이유를 밝히지 않음 | FFF 일반. 아래보기 필렛은 금지 | [Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules) | 제조사 |
| 리브 최소 두께 (FDM) | 1.5 mm 이상. "Keep your ribs at least 1.5mm (0.06 in) thick." — 벽 두께의 50~60% 같은 사출 규칙이 아니라 절대 최소 두께로 제시됨 | FDM 일반 | [Stanford Lab64 — FDM Rules of Thumb](https://lab64.stanford.edu/hiddenoutdated-items/fdm-rules-of-thumb) | 대학 |
| 수직 핀/포스트 — 필렛 적용 기준 | 직경 5 mm 미만 핀은 인필 없이 페리미터만으로 이루어져 약한 연결이 되므로 "Add small fillets on pin base". Markforged 는 "Avoid printing posts with heights (H) more than five times their diameter (D)" (H > 5D 금지) 및 "fillet interfacing edges to reduce stress concentratio… | 수직 핀/포스트 | [Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| FDM 고유 모서리 반경 (설계 무관 하한) | "corners and edges have a radius equal to the nozzle size" — 노즐 직경만큼의 반경이 자동으로 생기므로 그보다 날카로운 모서리는 FDM 으로 구현 불가 | 0.4 mm 노즐이면 약 0.4 mm 반경. 샤프 코너가 필요하면 SLA 권장 | [Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| 구멍 최소 직경 (제조사, 방향별) | XY(수직면 관통) 1.5 mm, Z(수평면 관통) 1.0 mm. "Holes with too small a diameter may close off during printing or print inaccurately. Horizontal surface holes (Z) print more precisely than vertical surface holes (XY)." | Markforged 복합재 FFF | [Markforged Composites Design Guide V1 (원문 PDF…](https://www.awp1.com/wp-content/uploads/2018/10/CompositesDesignGuide_V1.pdf) | 제조사 |
| 구멍 최소 직경 (대학 랩) | 1 mm 초과. "Holes should have a diameter greater than 1mm (0.04in) to maintain their circular shape." | FDM 일반 | [Stanford Lab64 — FDM Rules of Thumb](https://lab64.stanford.edu/hiddenoutdated-items/fdm-rules-of-thumb) | 대학 |
| 수직 구멍/핀 최소 치수 (프린터 제조사) | 수직 구멍 최소 직경 2 mm, 핀은 직경 3 mm 미만 회피 (레이어 간 냉각 부족으로 취약·변형) | 고온 산업용 FFF | [AON3D — Design for Additive Manufacturing Gui…](https://www.aon3d.com/hardware/dfam-guide/) | 제조사 |

<details><summary><strong>출처가 밝힌 물리적 이유</strong> (32건)</summary>

- **오버행 최대 각도 (기본 45° 규칙)** — 45°에서 새 레이어가 직전 레이어의 50%에 의해 지지된다. 그 이상이면 노즐에서 재료가 아래로 처지며(bulge down) 부풀어 떨어진다.  <sub>[Protolabs Network (구 3D Hubs) — How to design…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/)</sub>
- **오버행 최대 각도 — 제조사 공식 범위** — 레이어 단면이 직전 레이어보다 커지면 페리미터 일부가 아래 재료의 지지를 받지 못한다(오버행).  <sub>[Prusa Knowledge Base — Modeling with 3D print…](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135)</sub>
- **45° 규칙의 예외 — 냉각 강화 시 실측 각도** — Nextruder + 360° 냉각 구성이라는 하드웨어 조건만 명시. 출처가 물리적 메커니즘을 별도로 설명하지는 않음  <sub>[Prusa Knowledge Base — Modeling with 3D print…](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135)</sub>
- **45° 규칙의 예외 — 냉각 강화 시 실측 각도 (프린터 제조사 2)** — 권장 한계(<50°)의 이유로 "to prevent layers from drooping or curling on printed overhangs" 를 명시  <sub>[Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules)</sub>
- **45° 규칙의 예외 — 냉각 강화 시 각도 (일반 서술)** — "At around 45 degrees, each new layer still sits on about half of the layer below it." 강한 냉각이 필라멘트를 더 빨리 고화시켜 형상을 유지하게 함  <sub>[Snapmaker — The Ultimate Guide to the 45-Degr…](https://www.snapmaker.com/blog/45-degree-rule-3d-printing/)</sub>
- **오버행 최대 각도 — 수평 기준 표기 (주의: 기준축 다름)** — 출처는 물리 이유를 명시하지 않고, 서포트 없이 인쇄 가능한 최소 수평각으로만 정의  <sub>[Markforged Composites Design Guide V1 (리셀러 AW…](https://www.awp1.com/wp-content/uploads/2018/10/CompositesDesignGuide_V1.pdf)</sub>
- **오버행 최대 각도 (프린터 제조사 3)** — 45° 초과 시 처짐(drooping)에 취약해짐. 재료 종류·공정 설정 변경으로 개선 가능하다고만 언급  <sub>[AON3D — Design for Additive Manufacturing Gui…](https://www.aon3d.com/hardware/dfam-guide/)</sub>
- **브리징 최대 스팬** — 5 mm 를 넘는 무지지 스팬에서 재료가 처지고, 서포트를 쓰면 제거 자국이 남는다  <sub>[Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/)</sub>
- **브리징 최대 스팬 (프린터 제조사)** — 10 mm 초과 시 인쇄 결함·실패를 피하기 위함  <sub>[Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules)</sub>
- **브리징 최대 스팬 (프린터 제조사 2)** — 브리지가 길수록 인쇄 결함·실패 위험이 커진다. 재료 종류와 압출 온도가 최대 브리징 거리에 영향  <sub>[AON3D — Design for Additive Manufacturing Gui…](https://www.aon3d.com/hardware/dfam-guide/)</sub>
- **브리징 최대 스팬 — 논문이 인용한 업계 실무값** — 브리지 스트랜드의 좌굴(buckling)과 처짐이 지배 인자이며, 임계 거더 폭이 스팬에 선형 비례한다  <sub>[He, Zhu, Zhang, Yang — Investigation on Bridg…](https://pmc.ncbi.nlm.nih.gov/articles/PMC12845589)</sub>
- **수평 구멍 — 티어드롭 적용 기준 (직경)** — 수평축 구멍은 오버행 규칙의 영향을 받아 변형된다("suffer from the overhang rule and become slightly or strongly deformed"). 큰 구멍은 보통 서포트가 필요하나 작은 구멍은 문제없이 인쇄된다  <sub>[Pollen AM — Integration of holes in the 3D pr…](https://www.pollen.am/design_guidelines_holes/)</sub>
- **수평 구멍 — 티어드롭 오프셋 치수** — 가파른 오버행 구간에서 발생하는 처짐(drooping)과 구멍 바닥의 평탄화(flattening)를 보상하기 위함  <sub>[Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules)</sub>
- **수평 구멍 — 최소 직경 및 티어드롭 권장** — 수평 구멍의 최상단이 90° 오버행이 되기 때문  <sub>[Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/)</sub>
- **수평 구멍 — 티어드롭 꼭지각** — "Steeper angles cause filament tracks to print in thin air, drooping downward into the clearance gap and welding the joint." — 처진 재료가 클리어런스 갭으로 내려앉아 관절을 융착시킴  <sub>[Sovol — Print-in-Place 3D Printing: How to De…](https://www.sovol3d.com/blogs/news/print-in-place-3d-printing-how-to-design-hinges-joints-and-moving-parts-that-actually-work)</sub>
- **수평 구멍 — 티어드롭 실측 보정(절단형 티어드롭)** — 슬라이서가 레이어 중앙 단면으로 원을 계단 근사하기 때문에 상·하단 모서리가 원 내부로 침범한다. 반 레이어 상하 이동 hull 을 쓰면 계단 꼭짓점이 정확히 원 위에 놓인다  <sub>[HydraRaptor (nophead) — Horiholes](https://hydraraptor.blogspot.com/2020/07/horiholes_36.html)</sub>
- **필렛 vs 챔퍼 사용 기준** — 필렛의 곡률이 빌드플레이트 쪽을 향하면 접선이 수평에 가까워져 매우 가파른 오버행을 만들고 표면이 나빠진다  <sub>[Prusa Knowledge Base — Modeling with 3D print…](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135)</sub>
- **필렛 vs 챔퍼 사용 기준 (제조사 2)** — 아래보기 필렛은 표면·외관 품질이 떨어진다  <sub>[Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules)</sub>
- **필렛 vs 챔퍼 사용 기준 (제조사 3)** — 빌드플레이트에 수직인 모서리 필렛 → 워핑 감소 및 코너 응력집중 완화. 빌드플레이트에 면하는 모서리 챔퍼 → 파트 탈거 용이 + 첫 레이어 퍼짐(splaying) 방지. 구멍 등 인터페이스 모서리 챔퍼 → 조립 정렬 용이  <sub>[Markforged Composites Design Guide V1 (리셀러 AW…](https://www.awp1.com/wp-content/uploads/2018/10/CompositesDesignGuide_V1.pdf)</sub>
- **필렛 vs 챔퍼 — 3D 프린팅에서 필렛의 필요성** — 적층 공정은 절삭 공구의 진입·회전 반경 제약이 없으므로, 공구 기인 필렛 요구가 사라진다. 응력 완화 목적만 남는다  <sub>[Fictiv — Fillets: When to Use 'Em, When to Lo…](https://www.fictiv.com/articles/fillets-when-to-use-em-when-to-lose-em)</sub>
- **바닥 챔퍼 크기 — 엘리펀트풋 대응** — 과도하게 눌린 첫 레이어가 파트 바닥에 립(lip)을 만드는 것을 줄이기 위함  <sub>[Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules)</sub>
- **바닥 챔퍼 — 각도/형상 규칙** — 첫 레이어들이 벌어지는 엘리펀트풋(elephant's foot) 완화 및 불균일 냉각에 의한 워핑 감소  <sub>[Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/)</sub>
- **바닥 챔퍼 크기 (제조사 3, 프린트인플레이스)** — "This creates a physical relief zone that absorbs first-layer squish without reducing internal clearance." — 첫 레이어 눌림을 흡수하는 물리적 릴리프 영역을 만들되 내부 클리어런스는 줄이지 않는다  <sub>[Sovol — Print-in-Place 3D Printing](https://www.sovol3d.com/blogs/news/print-in-place-3d-printing-how-to-design-hinges-joints-and-moving-parts-that-actually-work)</sub>
- **엘리펀트풋 — 챔퍼 대신 슬라이서 보정** — 첫 레이어가 가열된 베드에 눌려("squished against the heated print bed") 의도보다 넓게 퍼진다  <sub>[Prusa Knowledge Base — Elephant foot compensa…](https://help.prusa3d.com/article/elephant-foot-compensation_114487)</sub>
- **모서리 라운딩 — 워핑 방지용 반경** — "rounded corners act to disperse" — 날카로운 코너는 냉각 수축력을 한 점에 집중시키지만, 라운드 코너는 그 힘을 분산시킨다  <sub>[Hydra Research — Design Rules & Best Practice…](https://www.hydraresearch3d.com/design-rules)</sub>
- **모서리 라운딩 — 워핑 방지 (정성)** — "rapid transition from a heated state to a solid state creates internal thermal stress. As the material cools, it contracts. If this contraction is uneven, the resulting tension causes the part to lift and 'warp'"  <sub>[Protolabs Network — What are the key design e…](https://www.hubs.com/knowledge-base/key-design-considerations-3d-printing/)</sub>
- **지지 없이 인쇄 가능한 형상 규칙 — YHT 규칙** — T 형상은 아래에 붙잡을 재료가 없어 인쇄가 실패한다  <sub>[3D Printing Professor — Designing with suppor…](https://www.3dpprofessor.com/2014/05/15/3d-printing-tip-designing-with-supports-in-mind-and-the-yht-rule/)</sub>
- **수직 핀/포스트 — 필렛 적용 기준** — 5 mm 미만 핀은 페리미터만으로 채워져 인필과의 불연속이 생기고, 그 결과 약한 연결부가 되어 파단하기 쉽다. 높은 포스트는 레이어 라인을 따라 전단에 취약  <sub>[Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/)</sub>
- **FDM 고유 모서리 반경 (설계 무관 하한)** — 압출 노즐의 물리적 직경이 최소 구현 반경을 결정한다  <sub>[Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/)</sub>
- **구멍 최소 직경 (제조사, 방향별)** — 직경이 너무 작으면 인쇄 중 구멍이 막히거나 부정확하게 인쇄된다  <sub>[Markforged Composites Design Guide V1 (원문 PDF…](https://www.awp1.com/wp-content/uploads/2018/10/CompositesDesignGuide_V1.pdf)</sub>
- **구멍 최소 직경 (대학 랩)** — 원형 형상을 유지하기 위함  <sub>[Stanford Lab64 — FDM Rules of Thumb](https://lab64.stanford.edu/hiddenoutdated-items/fdm-rules-of-thumb)</sub>
- **수직 구멍/핀 최소 치수 (프린터 제조사)** — 가는 핀은 레이어 사이 냉각 시간이 부족해 취약해지고 변형된다  <sub>[AON3D — Design for Additive Manufacturing Gui…](https://www.aon3d.com/hardware/dfam-guide/)</sub>

</details>

### ⚠️ 2-X. 사출성형 규칙 — FDM에 해당 없음

아래는 **사출성형 기준**입니다. FDM에는 적용되지 않거나 다르게 적용됩니다.
특히 **리브 두께 = 벽의 50–60 %** 규칙은 **싱크마크 방지**용이고, FDM은 층별 적층이라 싱크마크가 없습니다.

| 항목 | 값 | 조건 | 출처 | 등급 |
|---|---|---|---|---|
| 최소 필렛 반경 — R ≥ 0.5 × 두께 규칙의 출처 | R ≥ 0.5 × 인접 벽 두께 (내부 코너), 외부 코너는 1.5 × 벽 두께. "a radius equal to at least 0.5 times the adjacent wall thickness should be used" / "the radii at the tops of those walls would be rounded to three times… | 사출성형 전용. 용융 수지 유동·잔류응력 근거이므로 FDM 에는 그대로 적용되지 않음 | [Protolabs — How to Design Corners in Injectio…](https://www.protolabs.com/resources/design-tips/cutting-corners-on-injection-molded-parts/) | [사출] 뷰로 |
| 사출성형 규칙의 FDM 적용 여부 | 서비스뷰로 FDM 가이드가 "in general, follow wall design rules for injection molding to achieve a more uniform and consistent part for FDM printing" 라고 권하지만, 사출성형 관련 수치는 제시하지 않음. 즉 FDM 문헌에서 사출 규칙의 정량값 재사용 근거는 … | 벽 두께 균일성 관점에 한정 | [Forge Labs — FDM Design Guidelines](https://forgelabs.com/fdm-design-guide) | [사출] 뷰로 |

### 2-C. 출처 간 충돌 (8건)

**오버행 최대 각도 (수직축 기준)**

> 45° — Protolabs Network(hubs.com), AON3D, Stanford Lab64 / 45~60° — Prusa / 50° 미만 권장(현대 프린터 70°까지) — Hydra Research / 50° 상당(수평 기준 40°로 표기) — Markforged Composites Design Guide / 60° 이상(양호한 에어플로우) — Snapmaker / 75°(Nextruder + 360° 냉각) — Prusa / PLA 65~70°(수평 기준 20~25°) — Macromolecular Symposia 2026 논문(원문 402 페이월, 미검증). 주의: Markforged 와 해당 논문은 '수평 기준' 각도를 쓰므로 다른 출처와 기준축이 반대다.

**브리징 최대 스팬**

> 5 mm — Protolabs Network(hubs.com), Runsom / 10 mm — Hydra Research, Polymers 2026 논문이 인용한 업계 실무값 / 20 mm — AON3D / 10 mm(일반) 및 25 mm(Tough PLA + 능동 냉각) — UltiMaker(원문 403, 미검증). 4~5배 차이가 나며, 대부분의 출처가 재료·냉각 조건을 명시하지 않는다.

**바닥 챔퍼 크기 (엘리펀트풋 대응)**

> 약 0.3 mm (= 초기 레이어 높이 + 레이어 높이) — Hydra Research / 0.5~1.0 mm × 45° — Sovol / 45° 챔퍼 또는 라운드(치수 미지정) — Protolabs Network / 챔퍼 대신 슬라이서 보정 0.2 mm(0.4 mm 노즐) — Prusa. Prusa 는 공식 문서에서 바닥 챔퍼를 권장하지 않고 슬라이서 보정만 제시한다.

**수평 구멍 티어드롭 적용 기준**

> 직경 10 mm 초과 시 권장 — Pollen AM / 수평 구멍 전반(최소 직경 2.0 mm 이상)에 권장 — Protolabs Network / 절단형 티어드롭 + 반 레이어 hull 보정을 모든 크기에 적용 — HydraRaptor(nophead)

**티어드롭 형상 정의**

> 45° 프로파일(뾰족한 꼭지) — Sovol / 오프셋 a ≈ 0.3 mm(레이어 높이) 만큼 위로 이동시킨 형상 — Hydra Research / 위아래 반 레이어 이동 hull 을 취한 truncated teardrop — HydraRaptor. 세 정의가 서로 다른 기하학을 가리킨다.

**최소 필렛 반경**

> > ø1 mm (FDM/FFF) — Hydra Research / R ≥ 0.5 × 인접 벽 두께 (사출성형 전용, 용융 유동·잔류응력 근거) — Protolabs / 3D 프린팅에서는 응력 완화 외에 필렛이 거의 불필요, 0.4 mm 최소 필렛은 CNC 엔드밀 기준 — Fictiv

**워핑 방지 모서리 라운딩 반경**

> R > 4 mm (빌드플레이트 접촉 코너, 대형 파트) — Hydra Research / 반경 수치 없이 '내부 날카로운 코너를 필렛으로 대체' — Protolabs Network. 검색 스니펫에는 'R3 이상' 및 '1~3 mm' 값도 보였으나 원문 확인 실패로 채택하지 않음.

**필렛/챔퍼 배치 방향**

> 아래보기(빌드플레이트 향) 모서리에는 필렛 금지, 챔퍼 사용 — Prusa, Hydra Research / 빌드플레이트에 '수직인' 모서리에는 필렛(워핑 감소), 빌드플레이트에 '면하는' 모서리에는 챔퍼(탈거 및 첫 레이어 퍼짐 방지) — Markforged. Markforged 쪽이 방향별 역할을 더 세분한다.

---

## 3. 리브 · 거싯 · 보스

수집 38건 (FDM 29 · 사출 9)

| 항목 | 값 | 조건 | 출처 | 등급 |
|---|---|---|---|---|
| 리브·거싯·보스 두께 축소 불필요 (FDM 핵심 규칙) | "It is not necessary to reduce wall thickness of a boss, rib, or gusset in FDM parts." — FDM 파트에서는 보스·리브·거싯의 벽두께를 줄일 필요가 없다. 사출의 50~60% 축소 규칙이 FDM 에 해당 없다는 제조사 공식 근거. (원문 PDF 텍스트 직접 추출 확인) | — | [Stratasys / Stratasys Direct Manufacturing — …](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 리브·거싯·보스 두께 축소 불필요 (2019 개정판 재확인) | "It is important to use gussets or ribs to support the bosses in FDM parts in order to increase the amount of stress the feature can withstand. It is not necessary to reduce wall thickness of a boss, rib or gusset in FDM parts." 2015 판과 동일… | — | [Stratasys Direct — FDM Design Guide (2019, De…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 제조사 |
| 리브 두께 — 3D 프린팅은 제한 없음 (사출 60% 규칙 배제 근거) | 사출성형: "ribs and gussets should be designed to be 60% of the corresponding wall thickness". 3D 프린팅: "ribs and gussets may be designed at any thickness. The larger and beefier the rib, the better" 및 "ribs are not as essential as in injection… | — | [MatterHackers — Design for Manufacturing: Inj…](https://www.matterhackers.com/news/design-for-manufacturing-injection-molding-versus-3d-printing) | 뷰로 |
| 리브·거싯 정의 (리브 vs 거싯 구분) | 리브 = 파트 내부 벽으로, 스크류 보스를 측벽에 연결하거나, 큰 파트의 유연성을 없애 강성을 높이거나, 두 영역 사이의 크로스멤버 역할을 한다. 거싯 = 측벽 근처에 없는 스크류 보스의 강도를 높이거나 측벽이 아예 없는 지오메트리(선반 등)를 지지하는 '각진(angled) 리브'. 리브는 두 수직면 + 외피를 연결하고, 거싯은 외피 + 단 하나의 벽/지오메트리만 연결한다. | — | [MatterHackers — Design for Manufacturing: Inj…](https://www.matterhackers.com/news/design-for-manufacturing-injection-molding-versus-3d-printing) | 뷰로 |
| 리브·거싯 두께 (3D 프린팅 인클로저) | "To save on material, ribs and gussets can be designed to 75-80% of wall thickness." 또한 "While ribs and gussets are critical design features of injection molding and not essential for 3D printing their inclusion can help reduce and distrib… | — | [Protolabs Network (구 Hubs) — How do you desig…](https://www.hubs.com/knowledge-base/enclosure-design-3d-printing-step-step-guide/) | 뷰로 |
| 리브 두께·간격 (얇은 벽 DFM) | 리브 두께 "50–75% of the wall", 간격은 "space them to support the span" (구체 수치 없음). 같은 발행처의 인클로저 가이드(75~80%)와 값이 불일치. FDM 최소 벽두께는 지지된 벽·자립 벽 모두 0.8 mm. 내부 코너 필렛 반경 최소 0.5 mm. | — | [Protolabs Network (구 Hubs) — DFM tips for 3D …](https://www.hubs.com/knowledge-base/dfm-tips-for-3d-printed-parts-with-thin-walls/) | 뷰로 |
| 리브 두께 (프린터 제조사) | 리브 두께는 주 벽두께의 75~80%. 리브는 양쪽에서 모델 벽에 연결되어야 한다. 하중을 받거나 마모가 심한 부품의 내부 지지용. | — | [Zortrax Support — Tips for Modeling Custom 3D…](https://support.zortrax.com/tips-for-modeling-3d-parts/) | 제조사 |
| 거싯 역할 (프린터 제조사) | 거싯 = 지지되지 않는 요소를 보강하는 작은 벽 형태 피처. 단일 내부 벽이나 보스를 보강하는 데 사용. 정량 치수 제시 없음. | — | [Zortrax Support — Tips for Modeling Custom 3D…](https://support.zortrax.com/tips-for-modeling-3d-parts/) | 제조사 |
| 거싯 두께 (FDM 브래킷, 3:1 규칙) | 거싯 두께 ≈ 보강하는 주 벽두께의 1/3 ("the gusset should be approximately one-third the thickness of the main wall it is reinforcing"). 응력이 최대인 모서리에서 두껍고 끝단으로 갈수록 얇아지는 가변 두께(tapered) 권장. 프린터 제조사의 블로그 글. | — | [QIDI Tech — 3D Printed Shelf Brackets: Design…](https://qidi3d.com/blogs/print-lab/3d-printed-shelf-brackets-load-capacity-design) | 제조사 |
| 보스 크기 (FDM) | "Generally bosses can be the same size as the part thickness or up to 0.02 in. (0.5 mm) less." — 보스는 파트 두께와 동일하거나 최대 0.02 in (0.5 mm) 작게. (원문 PDF 텍스트 직접 추출 확인) | — | [Stratasys — FDM Design Guidelines (2015)](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 보스에 거싯·리브 필요 시점 (FDM) | "It is also important to use gussets or ribs to support the bosses in FDM parts." — FDM 보스에는 거싯 또는 리브 지지가 중요하다. 단, '외경 대비 높이 몇 배부터 필요' 같은 정량 임계값은 제시하지 않음. | — | [Stratasys — FDM Design Guidelines (2015)](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 보스 주변 벽두께 — 열간압입 인서트 (FDM) | "the wall surrounding the insert should be a minimum of 0.080" beyond the outer diameter of the actual insert" — 인서트 외경 바깥으로 최소 0.080 in (2.03 mm) 의 벽. 이 두께가 불가능하면 Heli-Coil 이 대안. (원문 PDF 텍스트 직접 추출 확인) | — | [Stratasys Direct — FDM Design Guide (2019)](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 제조사 |
| 보스 주변 벽두께 — 나사 체결부 (3D 프린팅) | "A minimum of 1 hole diameter for the wall thickness around the hole is a good starting point (e.g. if the hole is for an M5 screw include a minimum 5mm of wall thickness around the hole)." — 구멍 주변 벽두께 최소 구멍 지름 1배. | — | [Protolabs Network (구 Hubs) — How do you desig…](https://www.hubs.com/knowledge-base/enclosure-design-3d-printing-step-step-guide/) | 뷰로 |
| 보스 주변 벽두께 — 나사 체결부 (프린터 제조사) | 체결 구멍 주변 벽두께를 나사/볼트 지름 1배만큼 증가시킨다. 클리어런스 핏은 구멍을 나사보다 0.25 mm 크게, 간섭 핏은 0.25 mm 작게. | — | [Zortrax Support — Tips for Modeling Custom 3D…](https://support.zortrax.com/tips-for-modeling-3d-parts/) | 제조사 |
| 보스 주변 벽두께 — 절대값 (FDM 브래킷) | 나사 구멍 주위에 최소 3 mm 두께의 원통형 보강(보스). 벽 루프는 인필에 의존하기보다 6~8 페리미터로 늘릴 것을 권장. 안전율 5:1. | — | [QIDI Tech — 3D Printed Shelf Brackets: Design…](https://qidi3d.com/blogs/print-lab/3d-printed-shelf-brackets-load-capacity-design) | 제조사 |
| 리브 최소 두께 (대학 공개 가이드) | "Keep your ribs at least 1.5mm (0.06 in) thick." 또한 피처는 최소한 필라멘트 지름(1.75 mm)의 절반 이상, 구멍은 지름 1 mm(0.04 in) 초과, 텍스트 최소 두께·높이 1 mm(0.04 in). | — | [Stanford Lab64 — FDM Rules of Thumb](https://lab64.stanford.edu/hiddenoutdated-items/fdm-rules-of-thumb) | 대학 |
| 리브 최소 두께 (서비스 뷰로) | "a safe minimum rib thickness to follow is 0.06" (1.5 mm) to allow multiple layers" — 리브 최소 두께 0.06 in (1.5 mm). FDM 최소 벽두께는 0.047~0.06 in (1.2~1.5 mm). 최소 구멍 지름 0.04 in (1 mm). | — | [Xometry — Fused Deposition Modeling (FDM) Min…](https://www.xometry.com/resources/3d-printing/mini-guide-fdm-3d-printing/) | 뷰로 |
| 최소 벽 — 노즐 폭 배수의 물리적 하한 | "Walls thinner than one nozzle perimeter are not printable." MK3S 기본 0.4 mm 노즐의 PrusaSlicer 압출 폭은 0.45 mm → 1 페리미터 0.45 mm, 2 페리미터 0.9 mm, 3 페리미터 1.35 mm, 4 페리미터 1.8 mm. 중요: 원문 확인 결과 이 문서에는 리브·거싯·보스에 대한 언급이 전혀 없음(검색 스니펫이 이 페이지에 리브 규칙이 있는 것… | — | [Prusa Knowledge Base — Modeling with 3D print…](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135) | 제조사 |
| 최소 벽 — 노즐 지름 2배 규칙 | "The wall thickness should be at least twice the nozzle diameter." 0.4 mm 노즐 → 최소 0.8 mm. 다만 실제 권장 최소는 1.2 mm, 적정 범위 1.2~2.5 mm, 권장값 2.0 mm. 최대 벽두께는 2~3 mm. 리브·거싯·보스 지침은 이 문서에 없음. | — | [Raise3D — Wall Thickness in 3D Printing: Reco…](https://www.raise3d.com/blog/3d-printing-wall-thickness/) | 제조사 |
| 최소 벽 — 프린터 제조사 | FDM 최소 벽두께 0.8 mm, 인필을 수용하고 내구성을 높이려면 0.8 mm 보다 두껍게 할 것. | — | [Zortrax Support — Tips for Modeling Custom 3D…](https://support.zortrax.com/tips-for-modeling-3d-parts/) | 제조사 |
| 최소 벽 — 레이어 두께의 4배 규칙 (FDM) | "Recommended minimum wall thickness is generally 4x the layer or slice thickness." 표: 슬라이스 0.005 in(0.127 mm)→0.020 in(0.508 mm); 0.007 in(0.18)→0.028 in(0.72); 0.010 in(0.25)→0.040 in(1.00); 0.013 in(0.33)→0.052 in(1.32); 0.020 in(0.508)→… | — | [Stratasys Direct — FDM Design Guide (2019)](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 제조사 |
| 최소 벽 — 단일 컨투어 폭 하한 (슬라이서가 건너뛰지 않는 하한) | 단일 컨투어 폭 기준 최소 벽: 슬라이스 0.007 in(0.18 mm)→0.014 in(0.36 mm); 0.010 in(0.25)→0.020 in(0.50); 0.013 in(0.33)→0.026 in(0.66). 별도 '일반 권장' 표: 0.007→0.028 in(0.71 mm); 0.010→0.040 in(1.02 mm); 0.013→0.052 in(1.32 mm). 커스텀 그룹 사용 시 0.019 in(0.48 mm… | — | [Stratasys — FDM Design Guidelines (2015)](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 리브의 휨(warp) 방지 역할 — FDM | "to avoid potential warping (deformation of vertical walls) when building thin-walled sections of a model, designers might select to add ribs to the walls (similar to what would be done with standard injection molding processes)" 및 "warpin… | — | [Stratasys — FDM Design Guidelines (2015)](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 드래프트 각 — FDM 불필요 | "Draft is unnecessary in FDM parts." 필렛도 FDM 에서 필수는 아니지만 응력집중을 줄이고 파트 전체 강도를 높인다. 필렛 설계 시 외측 반경 = 내측 반경 + 벽두께 로 하여 두께를 일정하게 유지. | — | [Stratasys — FDM Design Guidelines (2015)](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 리브 대신 솔리드 설계 — FDM | "Many times the design of FDM parts can be solid rather than using a hollowed out design supported by bosses and ribs." — FDM 에서는 보스·리브로 지지되는 중공 설계 대신 솔리드로 설계해도 되는 경우가 많다. | — | [Stratasys — FDM Design Guidelines (2015)](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 리브 강성 정량 데이터 — FDM PLA 리브 토폴로지 비교 | FDM PLA 항공기 날개 리브 5종 2D 토폴로지 실험·해석. 실험 파괴하중(4개 시편 평균): A 152.83 N(±11.73), B 150.21 N(±4.73), C 125.80 N(±6.64), D 133.72 N(±7.23), E 120.72 N(±7.82). 해석 최대변위 0.96~1.23 mm, von-Mises 응력 3.29~4.78 MPa. 트러스형(A,B)이 최저 성능 대비 약 21% 우수. 주의: 이는 '… | — | [Rapid Prototyping Journal — Structural analys…](https://www.emerald.com/insight/content/doi/10.1108/rpj-02-2018-0044/full/html) | 논문 |
| FDM 이방성 — 리브 방향 결정 근거 | 압출 플라스틱은 x-y 평면 방향 인장에서 가장 강하고, Z 방향이 인장·전단 모두에서 가장 약하다. (원문 PDF 텍스트 직접 추출 확인) | — | [Stratasys — FDM Design Guidelines (2015)](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| FDM 이방성 — 정량 (브래킷) | 레이어가 하중 방향과 평행하게 출력된 브래킷은 수직 방향으로 출력한 것 대비 통상 40~60% 낮은 하중에서 파손된다. 리브·거싯 유무 비교 데이터는 아님. | — | [QIDI Tech — 3D Printed Shelf Brackets: Design…](https://qidi3d.com/blogs/print-lab/3d-printed-shelf-brackets-load-capacity-design) | 제조사 |
| 리브 배치 방향 (프린터 제조사) | FDM 은 인장 하중에는 레이어를 힘과 평행하게, 굽힘 하중에는 레이어를 힘과 수직으로 배치. (UV LCD 수지는 등방성이라 방향 영향이 적음) | — | [Zortrax Support — Tips for Modeling Custom 3D…](https://support.zortrax.com/tips-for-modeling-3d-parts/) | 제조사 |

<details><summary><strong>출처가 밝힌 물리적 이유</strong> (20건)</summary>

- **리브·거싯·보스 두께 축소 불필요 (2019 개정판 재확인)** — 거싯/리브로 보스를 지지하면 해당 피처가 견딜 수 있는 응력의 크기가 증가한다.  <sub>[Stratasys Direct — FDM Design Guide (2019, De…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf)</sub>
- **리브 두께 — 3D 프린팅은 제한 없음 (사출 60% 규칙 배제 근거)** — 사출에서 60% 로 줄이는 이유는 싱크마크 방지다. 싱크는 두꺼운 플라스틱 부위 반대편 표면이 다른 속도로 냉각되면서 표면에 눈에 보이는 함몰이 생기는 현상이다.  <sub>[MatterHackers — Design for Manufacturing: Inj…](https://www.matterhackers.com/news/design-for-manufacturing-injection-molding-versus-3d-printing)</sub>
- **리브·거싯 두께 (3D 프린팅 인클로저)** — 재료를 절약하기 위해서다. 리브·거싯은 응력을 파트 전체로 분산·감소시키고 강성을 개선한다.  <sub>[Protolabs Network (구 Hubs) — How do you desig…](https://www.hubs.com/knowledge-base/enclosure-design-3d-printing-step-step-guide/)</sub>
- **리브 두께·간격 (얇은 벽 DFM)** — 길고 얇은 벽 구간에서 하중을 분산시킨다. FDM 최소 벽두께는 노즐 지름에 의해 제한되며 패스 간 융착이 충분해야 한다. 필렛은 응력집중에 의한 균열을 줄인다.  <sub>[Protolabs Network (구 Hubs) — DFM tips for 3D …](https://www.hubs.com/knowledge-base/dfm-tips-for-3d-printed-parts-with-thin-walls/)</sub>
- **리브 두께 (프린터 제조사)** — 응력을 파트 전체에 분산시켜 균열 발생 가능성을 줄인다.  <sub>[Zortrax Support — Tips for Modeling Custom 3D…](https://support.zortrax.com/tips-for-modeling-3d-parts/)</sub>
- **거싯 역할 (프린터 제조사)** — 지지되는 요소를 더 뻣뻣하고 밑단에서 안정적으로 만든다.  <sub>[Zortrax Support — Tips for Modeling Custom 3D…](https://support.zortrax.com/tips-for-modeling-3d-parts/)</sub>
- **거싯 두께 (FDM 브래킷, 3:1 규칙)** — 이 비율이 높은 강성 대 중량비를 제공하면서, 출력 중 냉각에 기인한 휨(warping) 문제를 유발하지 않는다.  <sub>[QIDI Tech — 3D Printed Shelf Brackets: Design…](https://qidi3d.com/blogs/print-lab/3d-printed-shelf-brackets-load-capacity-design)</sub>
- **보스에 거싯·리브 필요 시점 (FDM)** — 해당 피처가 견딜 수 있는 응력의 크기가 증가한다.  <sub>[Stratasys — FDM Design Guidelines (2015)](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **보스 주변 벽두께 — 나사 체결부 (3D 프린팅)** — 부풀음(bulging), 변형(distortion), 파단 가능성을 줄인다.  <sub>[Protolabs Network (구 Hubs) — How do you desig…](https://www.hubs.com/knowledge-base/enclosure-design-3d-printing-step-step-guide/)</sub>
- **보스 주변 벽두께 — 나사 체결부 (프린터 제조사)** — 나사를 조일 때 균열과 표면 부풀음을 방지하고, 구멍이 있는 영역과 모델 전체에 강도를 더한다.  <sub>[Zortrax Support — Tips for Modeling Custom 3D…](https://support.zortrax.com/tips-for-modeling-3d-parts/)</sub>
- **리브 최소 두께 (대학 공개 가이드)** — 파트 강도를 높이고 서포트 재료 소요를 줄인다. 더 작은 피처는 구조적으로 약해지고 부러지기 쉽다.  <sub>[Stanford Lab64 — FDM Rules of Thumb](https://lab64.stanford.edu/hiddenoutdated-items/fdm-rules-of-thumb)</sub>
- **리브 최소 두께 (서비스 뷰로)** — 필라멘트가 한 층만 있는 피처는 약하고 부정확하다. 1.5 mm 는 리브 안에 여러 층의 필라멘트가 들어가 층 사이가 제대로 채워지게 한다. 리브는 힘을 더 넓은 표면적에 분산시킨다.  <sub>[Xometry — Fused Deposition Modeling (FDM) Min…](https://www.xometry.com/resources/3d-printing/mini-guide-fdm-3d-printing/)</sub>
- **최소 벽 — 노즐 지름 2배 규칙** — 충분한 접착과 강도를 확보하고, 구멍·틈 등 출력 결함과 취성·구조 파손을 방지한다. 최대치 제한은 열응력에 의한 균열·파단을 줄이고 재료 소비를 억제하기 위함.  <sub>[Raise3D — Wall Thickness in 3D Printing: Reco…](https://www.raise3d.com/blog/3d-printing-wall-thickness/)</sub>
- **최소 벽 — 프린터 제조사** — 벽은 제대로 출력될 만큼 두꺼워야 한다. 0.8 mm 는 재료 경로가 두 줄뿐이라 출력물이 부서지기 쉬워진다.  <sub>[Zortrax Support — Tips for Modeling Custom 3D…](https://support.zortrax.com/tips-for-modeling-3d-parts/)</sub>
- **최소 벽 — 레이어 두께의 4배 규칙 (FDM)** — 이 최소 벽 수치는 내부 인필을 포함한 내·외벽이 성공적으로 출력되기에 충분한 두께를 제공한다.  <sub>[Stratasys Direct — FDM Design Guide (2019)](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf)</sub>
- **최소 벽 — 단일 컨투어 폭 하한 (슬라이서가 건너뛰지 않는 하한)** — 최소 컨투어 폭으로 여러 층을 쌓으면 해당 피처가 취성(brittle)을 띠게 된다. 권장 최소 벽두께를 쓰면 취성이 제거된다.  <sub>[Stratasys — FDM Design Guidelines (2015)](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **리브의 휨(warp) 방지 역할 — FDM** — FDM 은 가열된 챔버에서 소량의 용융 재료를 적층하므로 휨은 흔한 문제가 아니지만, 고온 재료로 만든 얇은 벽은 빌드 중 휠 수 있다.  <sub>[Stratasys — FDM Design Guidelines (2015)](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **리브 대신 솔리드 설계 — FDM** — 빌드 시간을 줄이고 서포트 재료를 덜 사용한다(2019 판은 여기에 '비용 절감'을 추가).  <sub>[Stratasys — FDM Design Guidelines (2015)](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **리브 강성 정량 데이터 — FDM PLA 리브 토폴로지 비교** — 리브 설계를 제한한 것은 강도가 아니라 강성(stiffness rather than strength)이었다.  <sub>[Rapid Prototyping Journal — Structural analys…](https://www.emerald.com/insight/content/doi/10.1108/rpj-02-2018-0044/full/html)</sub>
- **FDM 이방성 — 리브 방향 결정 근거** — 레이어는 스트랜드 사이의 '핫 플로우(hot flow)'로 결합되는데, 한 스트랜드가 식는 동안 다른 스트랜드가 그 위에 놓이기 때문이다.  <sub>[Stratasys — FDM Design Guidelines (2015)](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>

</details>

### ⚠️ 3-X. 사출성형 규칙 — FDM에 해당 없음

아래는 **사출성형 기준**입니다. FDM에는 적용되지 않거나 다르게 적용됩니다.
특히 **리브 두께 = 벽의 50–60 %** 규칙은 **싱크마크 방지**용이고, FDM은 층별 적층이라 싱크마크가 없습니다.

| 항목 | 값 | 조건 | 출처 | 등급 |
|---|---|---|---|---|
| 리브 두께 — 사출성형 규칙 (FDM 해당 없음) | "ribs and gussets should be no more than 60 percent of nominal wall thickness" — 공칭 벽두께의 60% 이하. 사출성형 전용 규칙. | — | [Protolabs — Design Stronger Molded Parts: Rib…](https://www.protolabs.com/resources/design-tips/design-stronger-molded-parts/) | [사출] 뷰로 |
| 리브 두께·높이 — 사출성형 항목으로 명시 분리 | 사출성형 항목: 리브 두께 "60-80% of wall thickness", 리브 높이 "limited to three times the wall thickness or less", 강성 향상은 높이보다 개수 증가, 두꺼운 리브/교차부는 코어아웃. 3D 프린팅 항목: 드래프트 각이 불필요하므로 벽두께를 일정하게 유지할 수 있다는 서술만 있고 두께 비율 규… | — | [Fictiv — Best Practices for Adding Ribs & Gus…](https://www.fictiv.com/articles/best-practices-for-adding-ribs-and-gussets-to-3d-printed-parts-for-structural-integrity) | [사출] 뷰로 |
| 리브 두께·높이 (출처 미인용 블로그) | 리브 두께 = 벽의 50~60% (2 mm 벽 → 1~1.2 mm), 3D 프린팅 최소 0.8 mm(노즐 폭 2배), 리브 높이 최대 = 리브 두께의 3배, 리브 밑단 필렛 0.3~0.5 mm, 사출 드래프트 0.5~1°. 주의: 원문이 외부 출처를 전혀 인용하지 않음. 50~60% 는 사출 유래 수치. | — | [PartWork.ai Blog — Ribs and Gussets for Stiff…](https://www.partwork.ai/blog/ribs-and-gussets-for-stiffness/) | [사출] ⚠️커뮤니티 |
| 리브 높이 한계 — 사출성형 규칙 | "maximum height should not exceed 3 times the thickness of the primary wall" — 주 벽두께의 3배 이하. 사출성형 전용. | — | [SWCPU (Jiangzhi) — Injection Molding: Ribs an…](https://www.swcpu.com/blog/ribs-and-gussets/) | [사출] 뷰로 |
| 리브 간격 — 사출성형 규칙 | 리브 간격은 "no closer than their height" (리브 높이보다 가깝지 않게) 이며 "minimum space between ribs should be at least twice the wall thickness" (최소 벽두께의 2배). 사출성형 전용. | — | [SWCPU (Jiangzhi) — Injection Molding: Ribs an…](https://www.swcpu.com/blog/ribs-and-gussets/) | [사출] 뷰로 |
| 리브 두께 — 사출성형 규칙 (외관면 별도) | 리브 두께 "60-75% of the thickness of the main wall" (5 mm 벽 → 3~3.75 mm). 외관 중요면에서는 "no more than 50% of the nominal wall thickness". 사출 드래프트 0.25~2°(0.5~1° 일반). 사출성형 전용. | — | [SWCPU (Jiangzhi) — Injection Molding: Ribs an…](https://www.swcpu.com/blog/ribs-and-gussets/) | [사출] 뷰로 |
| 거싯 두께·높이 — 사출성형 규칙 | 거싯 두께 "60-75% of the thickness of the wall it supports", 거싯 높이 "should not exceed 3 times the thickness of the primary wall". 모서리는 라운드/베벨/챔퍼 처리. 사출성형 전용. 원문에 거싯 길이:높이 비, 거싯 간격, 보스 대비 거싯 높이 비율은 없음. | — | [SWCPU (Jiangzhi) — Injection Molding: Ribs an…](https://www.swcpu.com/blog/ribs-and-gussets/) | [사출] 뷰로 |
| 보스 높이 한계 — 사출성형 규칙 (FDM 해당 없음) | 보스 높이/지름 비 "not exceeding three times its diameter" (지름의 3배 이하). 보스 벽두께 공칭 벽의 40~60%(최대 75% 이내). 보스 간 최소 간격 = 공칭 벽두께의 2배. 밑단 반경 = 주 벽두께의 25% 이상 또는 최소 0.4 mm. 드래프트 OD 1~3°, ID 0.25° 이상. 사출성형 전용. | — | [SWCPU (Jiangzhi) — Bosses in Plastic Design: …](https://www.swcpu.com/blog/bosses-in-plastic-design/) | [사출] 뷰로 |
| 보스 강화 방법 — 사출성형 규칙 (FDM 해당 없음) | 보스 벽두께는 "between 40 and 60 percent of the thickness of the wall from which the boss rises". 보스를 두껍게 하지 않고 강화하는 가장 일반적인 방법은 "surround the boss with gussets to support and strengthen its walls". 보스가 수직… | — | [Protolabs — Plastic Boss Design on Molded Par…](https://www.protolabs.com/resources/design-tips/plastic-boss-design-on-molded-parts/) | [사출] 뷰로 |

### 3-C. 출처 간 충돌 (8건)

**리브 두께 (FDM 기준)**

> Stratasys 공식(2015·2019): '보스·리브·거싯의 벽두께를 줄일 필요 없음' — 축소 비율 자체가 없음 / MatterHackers: '3D 프린팅에서는 어떤 두께로도 가능, 크고 두꺼울수록 좋다' / Protolabs Network 인클로저 가이드: '벽두께의 75~80%' / Protolabs Network 얇은벽 DFM: '벽의 50~75%' (같은 발행처 내부 불일치) / Zortrax: '주 벽두께의 75~80%' / PartWork.ai(출처 미인용): '벽의 50~60%' / Protolabs·Fictiv·SWCPU: '60%' 또는 '60~80%' — 단 이들은 명시적으로 사출성형 규칙

**리브 높이 한계의 기준 치수**

> Fictiv·SWCPU(사출성형): '주 벽두께(wall thickness)의 3배 이하' / PartWork.ai(3D 프린팅이라 주장, 출처 미인용): '리브 두께(rib thickness)의 3배 이하'. 기준이 벽두께냐 리브두께냐에 따라 실제 허용 높이가 크게 달라짐 (2 mm 벽 + 1 mm 리브 기준 6 mm vs 3 mm). FDM 전용 공식 출처는 어느 쪽도 확인되지 않음

**거싯 두께**

> Stratasys 공식(FDM): '축소 불필요' / QIDI(FDM 브래킷): '주 벽두께의 1/3 (3:1 규칙)' / SWCPU(사출성형): '지지하는 벽 두께의 60~75%' / Protolabs(사출성형): '공칭 벽의 60% 이하'

**보스 주변 벽두께 / 보스 크기**

> Stratasys 공식(FDM): '파트 두께와 동일 또는 최대 0.5 mm 작게' / Protolabs Network(3D 프린팅): '구멍 주변에 구멍 지름 1배 이상 (M5 → 5 mm)' / Zortrax(FDM): '나사 지름 1배만큼 벽두께 증가' / QIDI(FDM): '나사 구멍 주위 최소 3 mm' / Stratasys Direct(FDM, 열간압입 인서트): '인서트 외경 바깥 최소 0.080 in(2.03 mm)' / Protolabs·SWCPU(사출성형): '공칭 벽의 40~60%, 최대 75%'

**리브 최소 두께 (슬라이서 하한)**

> Stanford Lab64(대학): '최소 1.5 mm (0.06 in)' / Xometry(서비스뷰로): '최소 0.06 in (1.5 mm)' / PartWork.ai(출처 미인용): '최소 0.8 mm = 노즐 폭 2배'. 즉 권위 있는 출처는 1.5 mm 로 일치하나, 노즐 폭 2배(0.8 mm) 주장과는 약 2배 차이

**FDM 최소 벽두께**

> Protolabs Network: '0.8 mm (지지·자립 모두)' / Zortrax: '0.8 mm' / Raise3D: '노즐 지름 2배 = 0.8 mm 이지만 실사용 최소 1.2 mm, 권장 2.0 mm' / Xometry: '1.2~1.5 mm' / Stratasys Direct 2019: '레이어 두께의 4배' (0.25 mm 레이어 → 1.00 mm) / Stratasys 2015: 단일 컨투어 기준 0.36~0.66 mm, 일반 권장 0.71~1.32 mm / Prusa: '1 페리미터(0.45 mm) 미만은 출력 불가, 2 페리미터 0.9 mm'

**Stratasys 자체 최소 벽 표 (2015 vs 2019)**

> 2015 판: 슬라이스 0.010 in → 일반 권장 최소 벽 0.040 in (1.02 mm), 단일 컨투어 0.020 in (0.50 mm) / 2019 판: 동일 슬라이스 0.010 in → 0.040 in (1.00 mm) 이며 '레이어 두께의 4배' 규칙으로 일반화하고 단일 컨투어 표는 삭제, 대신 0.005 in 와 0.020 in 행 추가

**리브 간격**

> SWCPU(사출성형): '리브 높이보다 가깝지 않게 + 최소 벽두께의 2배' / Protolabs Network(3D 프린팅): '스팬을 지지하도록 배치' (정량 수치 없음). FDM 전용 정량 간격 규칙은 어느 출처에서도 확인되지 않음

---

## 4. 빌드 방향 · 강도

수집 44건 (FDM 40 · 사출 4)

| 항목 | 값 | 조건 | 출처 | 등급 |
|---|---|---|---|---|
| 빌드 방향 선정 원칙 — XY평면 vs Z축 강도 | 압출된 플라스틱은 X-Y 평면 방향 인장에서 가장 강하고, Z 방향은 인장·전단 모두에서 가장 약하다. 주하중이 X-Y 평면을 지나도록 배치할 것. | — | [Stratasys Direct — FDM Design Guidelines (PDF…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 빌드 방향 선정 원칙 — XY:Z 인장강도 비율 | XY 평면 인장강도가 Z 방향보다 통상 4~5배 높다 | — | [Protolabs Network (구 Hubs) — How does part or…](https://www.hubs.com/knowledge-base/how-does-part-orientation-affect-3d-print/) | 뷰로 |
| 빌드 방향 선정 원칙 — 하중 유형별 배치 규칙 | 인장: 레이어가 힘 방향과 평행하게. 전단: 수평 배치하여 전단력이 수천 가닥의 고체 플라스틱 스트랜드를 가로질러 절단하게. 굽힘: 연속 셸 라인이 굽힘 길이 방향을 따라가게. | — | [Protolabs Network — How does part orientation…](https://www.hubs.com/knowledge-base/how-does-part-orientation-affect-3d-print/) | 뷰로 |
| 빌드 방향 선정 원칙 — 인장/압축 구분 | 인장력이 레이어와 평행(in line)일 때 부품이 더 강하다. 힘이 레이어에 수직(normal)일 때는 압축을 더 잘 견딘다. 즉 최대 인장응력 축에 레이어를 정렬하고, 최대 압축하중 축은 레이어가 가로지르게 한다. | — | [Protolabs — 3D Printing Part Orientation: Why…](https://www.protolabs.com/resources/blog/considerations-for-3d-printed-part-orientation/) | 뷰로 |
| 빌드 방향 선정 원칙 — 다축 하중 시 분할 검토 | 복합재 3D 프린팅 부품은 빌드 플레이트와 평행한 평면에서 더 강하다. 최대 힘이 XY 평면을 지나도록 설계하고, 큰 하중이 여러 축에 걸쳐 있으면 설계 수정 또는 여러 조각으로 분할을 검토하라. | — | [Markforged — Composites Design Guide (공식 PDF)](https://www.awp1.com/wp-content/uploads/2018/10/CompositesDesignGuide_V1.pdf) | 제조사 |
| 빌드 방향 — 빌드 시간 영향 | 레이어 높이 100 µm 기준, 수평 배치는 약 100 레이어, 수직 배치는 약 300 레이어 — 3배 차이 | — | [Protolabs Network — How does part orientation…](https://www.hubs.com/knowledge-base/how-does-part-orientation-affect-3d-print/) | 뷰로 |
| 빌드 방향 — 원형/취약 피처 배치 | 수직 실린더(축 정렬): 매끄럽고 정확한 원통면. 수평 실린더(축 수직): 원형 프로파일에 패싯 효과가 커지고 치수 정확도 저하. 구멍은 X-Y 평면에 수직(중심축 수직)으로 인쇄. 구멍 직경 1 mm (0.04 in) 이상. | — | [Stanford Lab64 — FDM Rules of Thumb](https://lab64.stanford.edu/hiddenoutdated-items/fdm-rules-of-thumb) | 대학 |
| 방향별 강도 실측 — flat / on-edge / upright (PLA) | 인장강도: flat 0° 55.49 MPa, flat 45° 53.47 MPa, flat 90° 51.77 MPa, on-edge 48.18 MPa, upright 35.52 MPa. upright는 flat 대비 36% 낮음. 조건: PLA, ASTM D638 Type IV, Creality Ender, 노즐 0.4 mm, 레이어 0.2 mm, 벽두께 0.8 mm, 외벽 3줄, 인필 30%, 노즐 200°C, 베드 60°C… | — | [Eryildiz, M. (2021) "Effect of Build Orientat…](https://dergipark.org.tr/en/download/article-file/1580962) | 논문 |
| 방향별 빌드 시간·재료 소모 (동일 시편) | flat 0°: 29분 / 필라멘트 1231.4 mm. on-edge: 59분 / 1846.5 mm. upright: 231분 / 2037.2 mm | — | [Eryildiz, M. (2021), European Mechanical Scie…](https://dergipark.org.tr/en/download/article-file/1580962) | 논문 |
| 방향별 강도 — 문헌 일반 경향 (ISO/ASTM 52921 표기 기준) | upright(ZXY/ZYX) 방향은 flat(XYZ/YXZ) 및 on-edge(XZY/YZX) 대비 물성이 유의하게 낮다. 다만 upright 인장 결과는 변동성이 크고 시편 전이부(transition area)에서 파단이 잦아 층간 접합 평가용으로는 신뢰도가 낮은 시험이다. | — | [Cole, D.P. et al. (2020) "Improved Test Metho…](https://www.torontomu.ca/content/dam/frames/publications/Cole_et_al_2020.pdf) | 논문 |
| 방향별 강도 — on-edge 우세 결과 (반대 사례) | flat / flat-support / edge / edge-45 / upright / upright-45 6방향, 두께 1.2·2.0·2.8 mm PLA 시험. edge 방향이 인장·굽힘 모두에서 우수, upright가 인장 최약, upright-45가 굽힘 최약. (초록 수준만 확인, 본문 수치 미확인) | — | [Katiyar, P.C. et al. (2022) "Effect of Build …](https://zenodo.org/records/8010233) | 논문 |
| 래스터각 — 인장강도 (PLA+) | 0°/0° (parallel) 38.2 MPa > 0°/90° (grid) 35.8 MPa > 45°/45° (crisscross) 31.5 MPa. 조건: PLA+, ASTM D638-22, 5 mm/min, 레이어 0.2 mm, 인필 30%, 노즐 220°C, 베드 60°C, 인쇄속도 50 mm/s, 외벽 1 / 내벽 3 | — | [Ramírez-Prieto, J.S., Martínez-Yáñez, J.S., G…](https://www.aimspress.com/aimspress-data/aimsmates/2025/2/PDF/matersci-12-02-019.pdf) | 논문 |
| 래스터각 — 굽힘강도 (PLA+) | 0°/0° (parallel) 평균 78 MPa > 0°/90° (grid) 52.1 MPa > 45°/45° (crisscross) 40.7 MPa. ASTM D790-17, 시편 127 × 12.7 × 3.2 mm | — | [Ramírez-Prieto, J.S. et al. (2025), AIMS Mate…](https://www.aimspress.com/aimspress-data/aimsmates/2025/2/PDF/matersci-12-02-019.pdf) | 논문 |
| 래스터각(적층각) × 레이어 높이 — 인장강도 (CF-PLA) | 인장강도(ASTM D3039): 0°각 → 0.1 mm 62.68 MPa (3917 N), 0.2 mm 48.04 MPa (3003 N), 0.3 mm 43.63 MPa (2727 N). 45°각 → 31.58 / 21.55 / 18.40 MPa. 90°각 → 27.74 / 16.95 / 11.32 MPa. 굽힘(ASTM D790, N): 0°각 87.01 / 89.06 / 88.7, 45°각 77.16 / 65.88 / 4… | — | [Araque, O., Sánchez-Echeverri, L.A., Cerón, I…](https://pmc.ncbi.nlm.nih.gov/articles/PMC12656341/) | 논문 |
| 층간 접착 향상 — 레이어 높이 / 압출폭 비율 | 강도 중시 부품은 레이어 높이를 압출폭의 약 50% 수준으로. 예: 압출폭 0.6 mm → 레이어 높이 0.30~0.40 mm | — | [AON3D — How to Design & 3D Print Stronger Par…](https://www.aon3d.com/material-science/how-to-design-3d-print-stronger-parts/) | 제조사 |
| 층간 접착 향상 — 비드 압착(오버랩) / 압출폭 증대 | 내부 공극을 줄이기 위해 압출량·라인폭을 노즐 대비 1.25배~최대 2배까지 증대. 과도하면 과압출 결함 발생 | — | [AON3D — How to Design & 3D Print Stronger Par…](https://www.aon3d.com/material-science/how-to-design-3d-print-stronger-parts/) | 제조사 |
| 층간 접착 향상 — 벽돌쌓기(brick-layer) 엇갈림 배치 | brick-layer staggering(레이어 간 비드를 엇갈리게 적층)은 30% 이상 강한 부품을 만든다고 보고됨 | — | [AON3D — How to Design & 3D Print Stronger Par…](https://www.aon3d.com/material-science/how-to-design-3d-print-stronger-parts/) | 제조사 |
| 층간 접착 향상 — 챔버 온도 | 비정질 폴리머: 챔버를 Tg보다 0~20°C 낮게 유지. 반결정성 폴리머: 폴리머 사슬 얽힘을 위해 Tm에 근접하게 | — | [AON3D — How to Design & 3D Print Stronger Par…](https://www.aon3d.com/material-science/how-to-design-3d-print-stronger-parts/) | 제조사 |
| 층간 접착 향상 — 외벽(perimeter) 수 | 모델 강도는 인필이 아니라 대부분 외벽(perimeter) 수로 결정된다. 더 강한 출력물을 원하면 외벽 수를 늘려라. Original Prusa 프로파일은 항상 최소 2개 외벽 사용 | — | [Prusa Knowledge Base — Layers and perimeters](https://help.prusa3d.com/article/layers-and-perimeters_1748) | 제조사 |
| 층간 접착 향상 — 굽힘 하중 시 인필보다 외벽/상하면 | 굽힘이 지배적인 부품은 인필 밀도만 올리는 것보다 외벽 수와 상/하면 레이어 수를 늘리는 것이 효율적. 인장 지배 부품은 인필 밀도 증가가 인장강도 향상 | — | [AON3D — How to Design & 3D Print Stronger Par…](https://www.aon3d.com/material-science/how-to-design-3d-print-stronger-parts/) | 제조사 |
| 계단형(stepped-lap) 접합 — 파단하중 실측 | 기존 평면 단일겹침(single-lap) 접합 1986.2 N → 3단 등길이 계단형(Design I) 2723.9 N (최대 2856.3 N). 중앙 단이 가장 큰 Design II 1986.7 N, 중앙 단이 가장 작은 Design III 1817.6 N. 강성 Design I 약 1008 N/m vs Design II 954 N/m. 조건: PLA 어드런드, 래스터각 ±45°, 래스터폭 0.75 mm, 레이어 0.2 m… | — | [Khosravani, M.R., Soltani, P., Reinicke, T. (…](https://www.open-access.bcu.ac.uk/14516/1/Effects%20of%20steps%20on%20the%20load%20bearing%20capacity%20of%203D-printed%20single%20lap%20joints.pdf) | 논문 |
| 기계적 인터로킹 접합 — 형상별 파단하중 (반대 결과 포함) | ABS FDM 어드런드, 평면 접합 vs 인터로킹 접합 최대하중: 대칭 단일겹침(SSL) 평면 1666~1758 N vs 인터로킹 917~1441 N (악화). 이중겹침(DL) 평면 3186~3358 N vs 인터로킹 1901~2718 N (악화). 비대칭 조글겹침(AJL) 평면 670~880 N vs 인터로킹 1048~1180 N (개선). 스카프 접합: 5° 2849 N, 10° 2589 N, 20° 2315 N. 조건:… | — | [Spaggiari, A., Favali, F. (2022) "Evaluation …](https://www.emerald.com/insight/content/doi/10.1108/RPJ-09-2021-0259/full/html) | 논문 |
| 부품 분할 기준 — 언제 나눠야 하나 (슬라이서 공식 문서) | 4가지: (1) 모델이 한 번에 인쇄하기엔 너무 큼, (2) 모델 일부만 인쇄하려 함, (3) 모델의 일부가 강도 향상을 위해 다른 인쇄 방향이 필요함, (4) 통짜로 인쇄하면 불필요하게 많은 서포트가 필요함 | — | [Prusa Knowledge Base — Cut tool](https://help.prusa3d.com/article/cut-tool_1779) | 제조사 |
| 부품 분할 기준 — 서비스 뷰로 공식 기준 (5가지) | (1) 빌드 챔버보다 큰 부품, (2) 과도한 서포트 구조 제거, (3) 빌드 방향 기준 상단의 오버행 피처를 잘라 별도 인쇄, (4) 후처리에서 손상될 수 있는 취약 피처 보존, (5) 취약 피처를 분리해 더 강한 방향으로 별도 인쇄 후 재접합. 단일 FDM 부품 최대 크기 36 × 24 × 36 in (914 × 610 × 914 mm) | — | [Stratasys Direct — FDM Design Guidelines (SEC…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 부품 분할 기준 — 제조사 설계 가이드 (4가지) | (1) 반복/커스터마이즈가 많은 부품은 코어 기본형상 + 교체형 모듈로 설계, (2) 마모·변형이 큰 요소는 정기 교체 가능한 부품으로 분리, (3) 여러 축에 걸쳐 특정 강도 프로파일이 필요한 설계는 서브 컴포넌트를 각기 다른 방향으로 인쇄 후 접합, (4) 중요 피처가 여러 평면에 걸친 복잡 부품은 분할해 서포트 감소·시간 단축·성공률 확보 | — | [Markforged — Composites Design Guide (Splitti…](https://www.awp1.com/wp-content/uploads/2018/10/CompositesDesignGuide_V1.pdf) | 제조사 |
| 부품 분할 — 워핑 관점 (차등 수축) | 소단면에서 대단면으로 급격히 전환되는 부위에서 재료 분포 불균일이 차등 수축을 일으킨다. 대응: (a) 방향을 기울여 레이어당 표면적과 응력을 줄이거나, (b) 눕혀 배치해 각 레이어의 표면적이 아래 레이어와 동일하게 한다 | — | [Protolabs — 3D Printing Part Orientation: Why…](https://www.protolabs.com/resources/blog/considerations-for-3d-printed-part-orientation/) | 뷰로 |
| 워핑 대응 — 빌드플레이트 접촉 모서리 챔퍼 | 조립이나 전체 치수가 기능상 중요하면, 빌드 플레이트에 닿는 모든 모서리에 45° 챔퍼 또는 라운드를 넣어라 (엘리펀트 풋·워핑 영향 감소) | — | [Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| 워핑 대응 — 얇은 벽 구간 리브 추가 (FDM에서 워핑은 드묾) | FDM은 가열 환경에서 소량의 용융 재료를 적층하므로 워핑이 흔한 문제는 아니다. 다만 얇은 벽 구간의 수직벽 변형을 막기 위해 벽에 리브를 추가할 수 있다(사출성형에서 하는 것과 유사) | — | [Stratasys Direct — FDM Design Guidelines (WAR…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 분할면 설계 — 정렬 핀 (제조사 공식) | 압입 다월 핀(pressed-in dowel pin) 또는 숄더 볼트로 여러 부품을 정밀 정렬하라. 접착 또는 볼팅 전에 다월 핀으로 정렬한다. 또한 수직 포스트는 레이어 라인을 따라 전단될 수 있으므로 다월/로드/핀을 삽입해 강한 포스트를 만들어라 | — | [Markforged — Composites Design Guide](https://www.awp1.com/wp-content/uploads/2018/10/CompositesDesignGuide_V1.pdf) | 제조사 |
| 분할면 설계 — 커넥터 종류 (슬라이서 공식) | Planar 모드 3종: Plug(한쪽에 플러그 추가, 반대쪽에서 공간 차감), Dowel(양쪽에서 핀을 차감하고 커넥터용 별도 객체 생성), Snap(한쪽에 스냅핏 커넥터 추가, 반대쪽 공간 차감). Dovetail 모드: 절단면에 사다리꼴 형상의 핀과 테일 생성. 조절 파라미터: 스타일, 형상, 깊이, 회전, 폭, 공차(tolerance). 공식 문서에 수치 기본값은 명시되어 있지 않음 | — | [Prusa Knowledge Base — Cut tool](https://help.prusa3d.com/article/cut-tool_1779) | 제조사 |
| 분할면 설계 — 접착 조인트 갭 및 조립 클리어런스 | 접착 조인트: 부품 사이 0.004~0.008 in (0.1~0.2 mm) 갭. 완전 조립 상태로 인쇄 시 Z 클리어런스 최소 = 슬라이스 두께, X/Y 클리어런스 최소 = 기본 압출폭. 조립하지 않고 별도 인쇄 시 최소 클리어런스 = FDM 장비 공차 | — | [Forerunner 3D Printing — FDM Part Design Guide](https://forerunner3d.com/fdm-part-design-guide/) | 뷰로 |
| 분할면 설계 — 접합면 표면 준비 | 강한 접착을 위해 맞닿는 면은 가능한 한 깨끗하고 평평해야 한다. 샌딩 및 오염물 제거 권장. (수치 공차는 명시 없음) | — | [Prusa — The Great Guide to Gluing and Assembl…](https://blog.prusa3d.com/the-great-guide-to-gluing-and-assembling-3d-prints_44908/) | 제조사 |
| 노즐 직경 / 레이어 높이 비율 — 상한 | 레이어 높이는 노즐 직경의 80% 미만이어야 한다. 예: 0.4 mm 노즐의 최대 레이어 높이 약 0.32 mm, 0.6 mm 노즐은 최대 0.48 mm. 레이어 높이는 노즐 직경보다 클 수 없다(PrusaSlicer가 오류 표시) | — | [Prusa Knowledge Base — Layers and perimeters](https://help.prusa3d.com/article/layers-and-perimeters_1748) | 제조사 |
| 노즐 직경 / 레이어 높이 비율 — 권장 범위 및 표 | 레이어 높이는 노즐 직경의 25%~75%, 80%를 초과하면 안 된다. 노즐별 (최소/표준/최대 mm): 0.2 → 0.05/0.1/0.15, 0.4 → 0.1/0.2/0.3, 0.6 → 0.15/0.3/0.45, 0.8 → 0.2/0.4/0.6, 1.0 → 0.25/0.5/0.75 | — | [Raise3D — 3D Printing Layer Height: Definitio…](https://www.raise3d.com/blog/3d-printing-layer-height/) | 제조사 |
| 노즐 직경 / 레이어 높이 비율 — Bambu Lab (원문 미확인) | 0.4 mm 노즐의 레이어 높이 범위 0.08~0.28 mm (노즐 직경의 약 20~70%), 첫 레이어 높이 = 노즐 직경 × 50% (0.4 mm 노즐 → 0.2 mm). ※ wiki.bambulab.com 이 HTTP 402 를 반환해 원문 페이지를 열지 못했음. 검색 스니펫 기반이므로 재확인 필요 | — | [Bambu Lab Wiki — Layer height (원문 접근 실패)](https://wiki.bambulab.com/en/software/bambu-studio/layer-height) | ⚠️커뮤니티 |
| 노즐 직경 — 압출폭 계산 및 강도 영향 | 압출폭 공식: 일반 = 노즐 직경 × 1.10, 인필 = × 1.12, 서포트 = × 0.85. 충격시험 결과: 0.6 mm 노즐 출력물은 0.4 mm 대비 최대 25.6% 더 많은 에너지 흡수, 0.25 mm 노즐은 0.4 mm 대비 3.6% 적게 흡수 (샘플 10개 중 최대·최소 제외 8개) | — | [Prusa — Everything about nozzles with a diffe…](https://blog.prusa3d.com/everything-about-nozzles-with-a-different-diameter_8344/) | 제조사 |
| 첫 레이어 높이 | Original Prusa 프린트 프로파일은 항상 0.20 mm 를 첫 레이어 높이로 사용. 절대값(예: 0.20 mm) 또는 기본 레이어 높이의 백분율(예: 150%)로 지정 가능 | — | [Prusa Knowledge Base — Layers and perimeters](https://help.prusa3d.com/article/layers-and-perimeters_1748) | 제조사 |
| 오버행 / 브리지 한계 (분할·서포트 판단 기준) | 서포트 없는 최대 오버행 각도 45° (이 각도에서 새 레이어가 이전 레이어의 50%로 지지됨). 서포트 없는 최대 브리지 길이 5 mm 미만. 수직 핀 직경 5 mm 미만은 인필 없이 외곽선만으로 구성되어 결합이 약함 | — | [Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| 최소 피처 크기 (대학 랩 기준) | 피처는 필라멘트 직경의 최소 절반 이상 (1.75 mm 필라멘트 기준 0.875 mm). 필라멘트 직경 이하 피처는 약해서 부러질 수 있음. 리브 최소 1.5 mm (0.06 in). 텍스트 최소 두께·높이 1 mm (0.04 in). 서포트는 수직 방향에서 45° 이상 기울어진 면에 추가 | — | [Stanford Lab64 — FDM Rules of Thumb](https://lab64.stanford.edu/hiddenoutdated-items/fdm-rules-of-thumb) | 대학 |
| 최소 벽두께 (슬라이스 두께 연동, 서비스 뷰로 기준) | 단일 컨투어 폭 최소 벽: 슬라이스 0.007 in (0.18 mm) → 0.014 in (0.36 mm), 슬라이스 0.010 in (0.25 mm) → 0.020 in (0.50 mm), 슬라이스 0.013 in (0.33 mm) → 0.026 in (0.66 mm). 취성 방지를 위한 권장 최소 벽: 각각 0.028 in (0.71 mm), 0.040 in (1.02 mm), 0.052 in (1.32 mm) | — | [Stratasys Direct — FDM Design Guidelines (WAL…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |

<details><summary><strong>출처가 밝힌 물리적 이유</strong> (27건)</summary>

- **빌드 방향 선정 원칙 — XY평면 vs Z축 강도** — 레이어는 스트랜드를 가로지르는 "hot flow"로 결합된다 — 한 스트랜드가 식는 동안 다른 스트랜드가 그 위에 놓이는 방식이라 Z 방향 결합이 가장 약하다  <sub>[Stratasys Direct — FDM Design Guidelines (PDF…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **빌드 방향 선정 원칙 — XY:Z 인장강도 비율** — 각 레이어 내부의 플라스틱 스트랜드는 화학적으로 결합하지만 레이어끼리는 기계적으로 적층될 뿐이라 Z 하중 시 델라미네이션이 발생한다  <sub>[Protolabs Network (구 Hubs) — How does part or…](https://www.hubs.com/knowledge-base/how-does-part-orientation-affect-3d-print/)</sub>
- **빌드 방향 선정 원칙 — 하중 유형별 배치 규칙** — 레이어 간 결합이 스트랜드 자체보다 항상 약하므로, 하중이 결합면이 아닌 연속 소재를 지나도록 해야 한다  <sub>[Protolabs Network — How does part orientation…](https://www.hubs.com/knowledge-base/how-does-part-orientation-affect-3d-print/)</sub>
- **빌드 방향 선정 원칙 — 인장/압축 구분** — FDM은 레이어가 기계적으로만 적층되어 SLA(화학 결합) 대비 이방성이 크다  <sub>[Protolabs — 3D Printing Part Orientation: Why…](https://www.protolabs.com/resources/blog/considerations-for-3d-printed-part-orientation/)</sub>
- **빌드 방향 선정 원칙 — 다축 하중 시 분할 검토** — Markforged 부품은 "transverse isotropic"(횡등방성)이다 — 한 축 방향 물성과 그 축에 수직인 평면의 물성이 서로 다르며, 특히 연속섬유 사용 시 XY 평면 강도가 Z축 강도보다 강하다  <sub>[Markforged — Composites Design Guide (공식 PDF)](https://www.awp1.com/wp-content/uploads/2018/10/CompositesDesignGuide_V1.pdf)</sub>
- **빌드 방향 — 빌드 시간 영향** — 총 레이어 수는 배치 방향의 높이에 의해 결정된다  <sub>[Protolabs Network — How does part orientation…](https://www.hubs.com/knowledge-base/how-does-part-orientation-affect-3d-print/)</sub>
- **빌드 방향 — 원형/취약 피처 배치** — 수평 구멍은 폭이 다른 레이어가 적층되어 원형이 덜 유지된다  <sub>[Stanford Lab64 — FDM Rules of Thumb](https://lab64.stanford.edu/hiddenoutdated-items/fdm-rules-of-thumb)</sub>
- **방향별 강도 실측 — flat / on-edge / upright (PLA)** — upright 시편은 하중 방향이 압출선 방향과 완전히 수직이라 선과 선 사이 결합이 약하고 인장 시 층간 파괴(interlayer fracture)가 쉽게 일어난다. flat은 층내 파괴(intra-layer fracture)로 압출 소재 자체 강도에 좌우된다  <sub>[Eryildiz, M. (2021) "Effect of Build Orientat…](https://dergipark.org.tr/en/download/article-file/1580962)</sub>
- **방향별 빌드 시간·재료 소모 (동일 시편)** — upright 방향은 레이어 수가 훨씬 많아 빌드 시간이 증가한다  <sub>[Eryildiz, M. (2021), European Mechanical Scie…](https://dergipark.org.tr/en/download/article-file/1580962)</sub>
- **방향별 강도 — 문헌 일반 경향 (ISO/ASTM 52921 표기 기준)** — 층간 용접(interlayer weld) 강도 개선 필요성이 일반적으로 인정되고 있으나, upright 인장시험 자체가 신뢰성이 낮다  <sub>[Cole, D.P. et al. (2020) "Improved Test Metho…](https://www.torontomu.ca/content/dam/frames/publications/Cole_et_al_2020.pdf)</sub>
- **래스터각 — 인장강도 (PLA+)** — 인장 하중 시에는 섬유(압출선)를 하중과 평행하게 정렬해야 저항이 높아진다. 45° 시편은 래스터 방향을 따라 파단되어 전단변형 경향을 보였고, 외벽과 인필 사이 계면 접착이 약해 델라미네이션이 관찰되었다  <sub>[Ramírez-Prieto, J.S., Martínez-Yáñez, J.S., G…](https://www.aimspress.com/aimspress-data/aimsmates/2025/2/PDF/matersci-12-02-019.pdf)</sub>
- **래스터각 — 굽힘강도 (PLA+)** — 굽힘에서는 섬유가 하중에 수직으로 정렬될 때 하중 지지 능력이 높아진다. grid(0°/90°)는 섬유의 50%가 하중에 수직이라 0°/0° 대비 강도가 낮고, 45° 배열은 전단변형으로 연성이 크나 강도는 최저  <sub>[Ramírez-Prieto, J.S. et al. (2025), AIMS Mate…](https://www.aimspress.com/aimspress-data/aimsmates/2025/2/PDF/matersci-12-02-019.pdf)</sub>
- **래스터각(적층각) × 레이어 높이 — 인장강도 (CF-PLA)** — 저각(0~15°)에서는 섬유가 하중과 완전히 정렬되어 응력 전달이 효율적이고 층간 파괴가 최소화된다. 고각(60~90°)에서는 하중이 레이어 계면에 수직으로 작용하는데 이 계면의 응집력이 구조적으로 더 약하다. 얇은 레이어는 적층선 밀도가 높고 층간 접착이 좋다  <sub>[Araque, O., Sánchez-Echeverri, L.A., Cerón, I…](https://pmc.ncbi.nlm.nih.gov/articles/PMC12656341/)</sub>
- **층간 접착 향상 — 레이어 높이 / 압출폭 비율** — 레이어 높이를 낮추면 비드 겹침(bead overlap)과 층간 열접촉이 증가해 인장·굽힘 성능이 향상된다  <sub>[AON3D — How to Design & 3D Print Stronger Par…](https://www.aon3d.com/material-science/how-to-design-3d-print-stronger-parts/)</sub>
- **층간 접착 향상 — 비드 압착(오버랩) / 압출폭 증대** — 비드 압착(squish)을 최대화해 내부 보이드를 줄인다  <sub>[AON3D — How to Design & 3D Print Stronger Par…](https://www.aon3d.com/material-science/how-to-design-3d-print-stronger-parts/)</sub>
- **층간 접착 향상 — 챔버 온도** — 폴리머 사슬 얽힘(chain entanglement)을 촉진해 층간 결합을 강화  <sub>[AON3D — How to Design & 3D Print Stronger Par…](https://www.aon3d.com/material-science/how-to-design-3d-print-stronger-parts/)</sub>
- **계단형(stepped-lap) 접합 — 파단하중 실측** — 일반 단일겹침 접합은 편심 하중(eccentric loading) 때문에 겹침부 양끝에 응력집중이 생겨 균열이 시작된다. 계단형 접합은 겹침부에서 균열의 급격한 진전을 막는다. 단의 길이가 모두 같을 때 성능이 가장 좋다  <sub>[Khosravani, M.R., Soltani, P., Reinicke, T. (…](https://www.open-access.bcu.ac.uk/14516/1/Effects%20of%20steps%20on%20the%20load%20bearing%20capacity%20of%203D-printed%20single%20lap%20joints.pdf)</sub>
- **기계적 인터로킹 접합 — 형상별 파단하중 (반대 결과 포함)** — 접착제가 모재 두께의 약 2~3배 두께 샌드위치 안에 갇힌 겹침 접합은 접합부가 아니라 모재에서 파단한다. 폴리머 어드런드와 시아노아크릴레이트의 탄성계수가 비슷해(둘 다 약 1200~2200 MPa) 금속 접합에서 나타나는 탄성 불일치 응력집중이 없다  <sub>[Spaggiari, A., Favali, F. (2022) "Evaluation …](https://www.emerald.com/insight/content/doi/10.1108/RPJ-09-2021-0259/full/html)</sub>
- **부품 분할 기준 — 서비스 뷰로 공식 기준 (5가지)** — 취약 피처를 제거하면 더 강한 부품이 나오는 방향으로 별도 제작할 수 있고, 재접합 방법은 여러 가지가 있다  <sub>[Stratasys Direct — FDM Design Guidelines (SEC…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **부품 분할 — 워핑 관점 (차등 수축)** — 레이어 간 단면적 급변이 차등 수축(differential shrink)을 유발한다  <sub>[Protolabs — 3D Printing Part Orientation: Why…](https://www.protolabs.com/resources/blog/considerations-for-3d-printed-part-orientation/)</sub>
- **분할면 설계 — 정렬 핀 (제조사 공식)** — 수직 인쇄된 포스트는 레이어 라인을 따라 전단(shear along layer lines)될 수 있다  <sub>[Markforged — Composites Design Guide](https://www.awp1.com/wp-content/uploads/2018/10/CompositesDesignGuide_V1.pdf)</sub>
- **노즐 직경 / 레이어 높이 비율 — 권장 범위 및 표** — 두꺼운 레이어는 층간 결합 강도를 떨어뜨려 구조를 약하게 만들 수 있다. 다만 강도는 레이어 높이 단독보다 재료·온도·외벽 수의 영향이 더 크다  <sub>[Raise3D — 3D Printing Layer Height: Definitio…](https://www.raise3d.com/blog/3d-printing-layer-height/)</sub>
- **노즐 직경 — 압출폭 계산 및 강도 영향** — 노즐 직경은 거의 전적으로 수평면의 디테일 수준에 영향을 주고, 레이어 높이는 수직 디테일에 영향을 준다 (서로 독립 파라미터)  <sub>[Prusa — Everything about nozzles with a diffe…](https://blog.prusa3d.com/everything-about-nozzles-with-a-different-diameter_8344/)</sub>
- **첫 레이어 높이** — 낮은 레이어 높이로 인쇄할 때도 베드 접착력을 높이기 위해 첫 레이어는 두껍게 인쇄하는 것이 좋다  <sub>[Prusa Knowledge Base — Layers and perimeters](https://help.prusa3d.com/article/layers-and-perimeters_1748)</sub>
- **오버행 / 브리지 한계 (분할·서포트 판단 기준)** — 45°에서는 새로 인쇄되는 레이어가 이전 레이어의 50%로 지지된다. 레이어 접합부는 작은 골(valley)을 만들어 응력집중을 일으키므로 FDM 부품은 한 방향으로 본질적으로 약하다  <sub>[Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/)</sub>
- **최소 피처 크기 (대학 랩 기준)** — 재료는 공중에 인쇄될 수 없으며, 새 재료는 아래 재료에 의해 완전히 또는 부분적으로 지지되어야 한다  <sub>[Stanford Lab64 — FDM Rules of Thumb](https://lab64.stanford.edu/hiddenoutdated-items/fdm-rules-of-thumb)</sub>
- **최소 벽두께 (슬라이스 두께 연동, 서비스 뷰로 기준)** — 최소 컨투어 폭으로 여러 레이어를 쌓으면 해당 피처가 취성을 띠게 된다  <sub>[Stratasys Direct — FDM Design Guidelines (WAL…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>

</details>

### ⚠️ 4-X. 사출성형 규칙 — FDM에 해당 없음

아래는 **사출성형 기준**입니다. FDM에는 적용되지 않거나 다르게 적용됩니다.
특히 **리브 두께 = 벽의 50–60 %** 규칙은 **싱크마크 방지**용이고, FDM은 층별 적층이라 싱크마크가 없습니다.

| 항목 | 값 | 조건 | 출처 | 등급 |
|---|---|---|---|---|
| 방향 표기 규격 (ISO/ASTM 52921) — flat/on-edge/upright 정의 기준 | 3문자 표기. 바운딩 박스의 최장 치수와 평행한 축을 먼저, 두 번째로 긴 치수와 평행한 축을 다음, 최단 치수와 평행한 축을 마지막에 표기. 예: 최장이 Z, 두 번째가 X, 최단이 Y이면 ZXY 방향. 6가지 조합(XYZ, XZY, YXZ, YZX, ZXY, ZYX)이 존재. | — | [ISO/ASTM 52921:2013 — Coordinate systems and …](https://cdn.standards.iteh.ai/samples/62794/f6b6cf67bd804bea9c27f9ae8641fd2f/ISO-ASTM-52921-2013.pdf) | [사출] 규격 |
| 리브·보스 두께 감소 규칙 — FDM 적용 여부 | FDM에서는 보스·리브·거싯의 벽두께를 줄일 필요가 없다. 보스는 부품 두께와 동일하거나 최대 0.02 in (0.5 mm)만 작게 하면 된다. 또한 FDM 부품에는 드래프트(draft)도 불필요하다. → 사출성형의 싱크마크 방지용 "리브 = 벽의 50~60%" 규칙은 FDM에 적용하지 말 것 | — | [Stratasys Direct — FDM Design Guidelines (BOS…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | [사출] 제조사 |
| 분할면 설계 — 인터로킹 조인트 클리어런스 (FDM) | FDM 0.5 mm. (참고: SLA 0.2 mm, SLS 0.2 mm, Material Jetting 0.1 mm, 사출성형 0.1 mm). 조립 보조와 응력집중 완화를 위해 부품 모서리에 작은 라운드를 추가하라 | — | [Protolabs Network — How to design interlockin…](https://www.hubs.com/knowledge-base/how-design-interlocking-joints-fastening-3d-printed-parts/) | [사출] 뷰로 |
| 분할면 설계 — 인터로킹 조인트 공차 (제조사 공식) | FDM 필요 공차 0.5 mm. 얇고 작은 부품은 0.2 mm 공차 갭, 크고 두꺼운 어셈블리는 최대 0.4 mm까지 증가 | — | [Formlabs — How to 3D Print Interlocking Parts…](https://formlabs.com/blog/how-to-3d-print-interlocking-joints/) | [사출] 제조사 |

### 4-C. 출처 간 충돌 (6건)

**flat vs on-edge — 어느 방향이 인장에서 가장 강한가**

> Eryildiz 2021 (PLA, ASTM D638 Type IV, 레이어 0.2 mm, 인필 30%): flat 0° 55.49 MPa > on-edge 48.18 MPa > upright 35.52 MPa → flat 이 최강 / Katiyar et al. 2022 (PLA, 6방향 × 3두께): edge 방향이 인장·굽힘 모두에서 우수 → on-edge 가 최강. 두 연구 모두 upright 가 최약이라는 점은 일치. (출처: https://dergipark.org.tr/en/download/article-file/1580962 , https://zenodo.org/records/8010233 )

> ### ⚠️ 충돌 추가 등재 (2026-08-15 반대심문) — **이 절이 놓치고 있던 2편**
>
> upright/flat 인장비가 **문헌 3편에서 3.9배까지 갈린다.** 이 절은 그중 Eryildiz 만 싣고
> 있었고, 정작 **계산기가 쓰는 값의 출처(Reverte)와 그것을 뒤집는 결과(Allum)를 둘 다
> 빠뜨렸다.** 요약표(§10)는 Reverte 의 11.5 MPa 를 인용하면서 근거로 이 §4 를 가리켜
> 문서 안에서 참조가 끊겨 있었다(2026-08-15 정정).
>
> | 출처 | flat | upright(Z) | upright/flat | 조건 |
> |---|---|---|---|---|
> | **Reverte 2020**, *Materials* 13(8):1924 (PMC7215744) Table 4 | 47.8 ± 1.1 | **11.5 ± 1.6** | **0.241** | ASTM D638, SMARFIL PLA, Ultimaker 2+, 인필 100 %, 레이어 0.16 mm, n=5 |
> | Eryildiz 2021, *Eur. Mech. Sci.* 5(3) | 55.49 | 35.52 | 0.640 | ASTM D638 Type IV, Ender, 인필 **30 %**, 레이어 0.2 mm |
> | Allum 2020 (→ [07 §9](07-dataset.md)) | 63.9 | 59.1 | **0.925** | — |
>
> **설계 채택: 0.241 (최악값).** `web/calc.py::K_DIR_PARA` 가 이 값이다.
> 인필 100 % vs 30 % 라는 조건 차이가 산포의 일부를 설명하지만 3.9배를 다 설명하지 못한다.
> **이 값을 0.640 이나 0.925 로 "정정"하면 볼트축 ∥ 층 구성의 설계가 2.7~3.8배 비보수해진다.**
> 사람이 타는 설계이므로 조건이 더 유리한 출처로 갈아타지 마라 — `req~build-orientation~1`.

**래스터각 — 0°/0° vs 45°/-45° 중 무엇을 권장하나**

> Ramírez-Prieto et al. 2025 (PLA+, ASTM D638-22/D790-17): 0°/0° 가 인장 38.2 MPa·굽힘 78 MPa 로 최고, 45°/45° 가 인장 31.5 MPa·굽힘 40.7 MPa 로 최저 / 같은 논문이 인용한 선행연구: Gopi et al. 은 45°/45° 가 0°/90° 대비 굽힘·충격 강도 우수, Ayatollahi et al. 은 45°/45° 가 파단신율과 파괴저항 최고. 즉 강도(0°/0°)와 연성·에너지흡수(45°/45°)의 트레이드오프. (출처: https://www.aimspress.com/aimspress-data/aimsmates/2025/2/PDF/matersci-12-02-019.pdf )

**레이어 높이 / 노즐 직경 비율 권장값**

> Prusa: 노즐 직경의 80% 미만 (0.4 mm → 최대 0.32 mm) / Raise3D: 25~75%, 80% 초과 금지 (0.4 mm → 0.1~0.3 mm, 표준 0.2 mm) / Bambu Lab: 20~70% (0.4 mm → 0.08~0.28 mm) ※원문 미확인 / AON3D: 강도 중시 시 압출폭(노즐 아님)의 약 50% — 분모가 다름에 주의. (출처: https://help.prusa3d.com/article/layers-and-perimeters_1748 , https://www.raise3d.com/blog/3d-printing-layer-height/ , https://wiki.bambulab.com/en/software/bambu-studio/layer-height , https://www.aon3d.com/material-science/how-to-design-3d-print-stronger-parts/ )

**분할면 조인트 클리어런스 / 접착 갭 수치**

> Protolabs Network: FDM 인터로킹 조인트 0.5 mm / Formlabs: FDM 필요 공차 0.5 mm 이지만 얇고 작은 부품은 0.2 mm, 크고 두꺼운 어셈블리는 최대 0.4 mm / Forerunner 3D: 접착 조인트 갭 0.004~0.008 in (0.1~0.2 mm). 압입 정렬(0.1~0.2 mm)과 손조립 인터로킹(0.5 mm)은 목적이 달라 값이 갈리는 것으로 보이나, 어느 출처도 이를 명시적으로 구분해 설명하지 않음. (출처: https://www.hubs.com/knowledge-base/how-design-interlocking-joints-fastening-3d-printed-parts/ , https://formlabs.com/blog/how-to-3d-print-interlocking-joints/ , https://forerunner3d.com/fdm-part-design-guide/ )

**분할면의 기계적 인터로킹 — 강도에 도움이 되나**

> Khosravani et al. 2023 (PLA, 계단형 겹침): 평면 단일겹침 1986.2 N → 3단 등길이 계단형 2723.9 N 으로 향상 / Spaggiari & Favali 2022 (ABS): 인터로킹이 대칭 단일겹침을 1666~1758 N → 917~1441 N 으로, 이중겹침을 3186~3358 N → 1901~2718 N 으로 오히려 악화시켰고, 비대칭 조글겹침에서만 670~880 N → 1048~1180 N 으로 개선. 즉 인터로킹은 조인트 형상에 따라 효과가 반대로 나타남. (출처: https://www.open-access.bcu.ac.uk/14516/1/Effects%20of%20steps%20on%20the%20load%20bearing%20capacity%20of%203D-printed%20single%20lap%20joints.pdf , https://www.emerald.com/insight/content/doi/10.1108/RPJ-09-2021-0259/full/html )

**FDM 에서 워핑이 심각한 문제인가**

> Stratasys: "FDM 시스템은 가열 환경에서 소량의 용융 재료를 적층하므로 워핑은 흔한 문제가 아니다" — 얇은 벽 구간에만 리브 권장 / Protolabs: 소단면→대단면 급전환 부위의 차등 수축이 문제이며 배치 방향으로 대응해야 한다 / Protolabs Network: 빌드 플레이트 접촉 모서리에 45° 챔퍼 필요. 산업용 가열 챔버 장비(Stratasys) 와 오픈형 데스크톱 장비를 전제로 한 가이드 사이의 차이로 보임. (출처: https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf , https://www.protolabs.com/resources/blog/considerations-for-3d-printed-part-orientation/ , https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/ )

---

## 5. 조립 · 체결

수집 80건 (FDM 52 · 사출 28)

| 항목 | 값 | 조건 | 출처 | 등급 |
|---|---|---|---|---|
| 스냅핏 — FDM 권장 클리어런스 | 0.5 mm (FDM). 비교: SLA/SLS/MJF/머티리얼젯팅 0.3 mm | — | [Protolabs Network — How do you design snap-fi…](https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/) | 뷰로 |
| 스냅핏 — 캔틸레버 뿌리부 최소 두께 | 1 mm | — | [Protolabs Network — Snap-fit joints for 3D pr…](https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/) | 뷰로 |
| 스냅핏 — 캔틸레버 최소 폭 | 5 mm (minimum width of 5 mm) | — | [Protolabs Network — Snap-fit joints for 3D pr…](https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/) | 뷰로 |
| 스냅핏 — 뿌리부 필렛 반경 | 캔틸레버 뿌리 두께의 최소 0.5배 (fillet radius at least 0.5 times the cantilever base thickness) | — | [Protolabs Network — Snap-fit joints for 3D pr…](https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/) | 뷰로 |
| 스냅핏 — PLA 적합성 | PLA 는 스냅핏에 권장되지 않음. 권장 재료는 FDM 의 ABS·나일론·TPU, SLS PA12, MJF 나일론/PP. PLA 와 표준 SLA 레진은 'relatively brittle' 로 분류됨 | — | [Protolabs Network — Snap-fit joints for 3D pr…](https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/) | 뷰로 |
| 스냅핏 — 빌드 방향 | Z 방향(수직) 캔틸레버는 피할 것. 정성적 서술(수치 페널티는 이 문서에 없음) | — | [Protolabs Network — Snap-fit joints for 3D pr…](https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/) | 뷰로 |
| 스냅핏 — Z축 빌드 시 허용응력/변형률 감쇄 | Z축 캔틸레버는 허용 응력·변형률을 50% 감소시켜 설계 | — | [Fictiv — How to Design Snap Fit Components](https://www.fictiv.com/articles/how-to-design-snap-fit-components) | 뷰로 |
| 스냅핏 — FDM Z축 물성 페널티 | Z축(레이어 라인 방향 하중) 시 파단신율 약 50% 감소, 인장강도 약 20–30% 감소 | — | [Formlabs — How to Design and 3D Print Snap-Fi…](https://formlabs.com/blog/designing-3d-printed-snap-fit-enclosures/) | 제조사 |
| 스냅핏 — FDM 인클로저 내부 여유 (PCB↔벽) | FDM 은 warp 때문에 1.5–2.0 mm 의 보수적 여유 권장. 비교: Formlabs SLA/SLS 는 0.4 mm 로 충분. ※ 캔틸레버 두께가 아니라 PCB 외곽↔인클로저 벽 클리어런스임을 원문에서 확인함 | — | [Formlabs — Snap-Fit Enclosures](https://formlabs.com/blog/designing-3d-printed-snap-fit-enclosures/) | 제조사 |
| 스냅핏 — 암 테이퍼 비율 | 뿌리 100% 두께 → 선단 약 50% 두께 | — | [Printpool — How to Design Snap Fit Joints for…](https://www.printpool.co.uk/articles/how-to-design-snap-fit-joints-for-3d-printing) | 뷰로 |
| 리빙 힌지 — FDM 힌지 두께 | 0.4–0.6 mm, 최소 2 레이어 | — | [Protolabs Network — How to design living hing…](https://www.hubs.com/knowledge-base/how-design-living-hinges-3d-printing/) | 뷰로 |
| 리빙 힌지 — PLA 사용 가부 | 불가 권장. PLA 와 폴리프로필렌은 3D 프린팅 리빙 힌지에 권장되지 않음. 일반 강성 열가소성 수지는 필요한 신율이 부족함. FDM 권장 재료는 Nylon 12, 듀얼 압출 시 TPU/SemiFlex/NinjaFlex | — | [Protolabs Network — Living hinges for 3D prin…](https://www.hubs.com/knowledge-base/how-design-living-hinges-3d-printing/) | 뷰로 |
| 리빙 힌지 — FDM 수명 사이클 | 한 예시에서 25 사이클 만에 파손. 비교: SLS(PA12/PA11) 리빙 힌지는 통상 30–50 사이클 | — | [Protolabs Network — Living hinges for 3D prin…](https://www.hubs.com/knowledge-base/how-design-living-hinges-3d-printing/) | 뷰로 |
| 리빙 힌지 — FDM 일반 수명 평가 | 'Living hinges made from FDM materials can be used for a small number of cycles. If additional cycles are required, consider using a different hinge design.' — 정량 사이클 수 미제시 | — | [Stratasys Direct — FDM Design Guide (PDF, pdf…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 뷰로 |
| 열삽입 인서트 — 인서트 주변 최소 벽 두께 (FDM) | 인서트 외경 바깥으로 최소 0.080 in (2.03 mm). 이 두께 확보가 안 되면 Heli-Coil 을 대안으로 사용 | — | [Stratasys Direct — FDM Design Guide (Fastenin…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 뷰로 |
| 열삽입 인서트 — 홀 직경 (간섭량) | 홀 직경 = 인서트 외경 − 0.2~0.4 mm (간섭 0.2–0.4 mm). M3 예시는 인서트 외경 − 0.3 mm | — | [UW–Madison ME Design Lab — Heat Set Inserts](https://medesignlab.me.wisc.edu/3d-printing/heat-set-inserts/) | 대학 |
| 열삽입 인서트 — 인두 온도 / 냉각 시간 | 인두 온도 = 재료 프린팅 온도 + 약 20°C. PLA 는 200–220°C 프린팅 → 인두 240–260°C. 삽입 후 15–30초 냉각 | — | [UW–Madison ME Design Lab — Heat Set Inserts](https://medesignlab.me.wisc.edu/3d-printing/heat-set-inserts/) | 대학 |
| 열삽입 인서트 — 슬라이싱 설정 | 인필 25% 이상, 홀 주변 월 루프(perimeter) 수 증가. 홀 깊이는 인서트 길이보다 깊게 하여 체결볼트가 플라스틱 바닥에 닿지 않도록 | — | [UW–Madison ME Design Lab — Heat Set Inserts](https://medesignlab.me.wisc.edu/3d-printing/heat-set-inserts/) | 대학 |
| 매립 너트 — 캐비티 오프셋 | 너트 둘레 0.2 mm 오프셋(편측 0.1 mm)을 헐거운 끼워맞춤 시작점으로. M12 초과 너트는 증가 필요 | — | [Protolabs Network — How do you assemble 3D-pr…](https://www.hubs.com/knowledge-base/how-assemble-3d-printed-parts-threaded-fasteners/) | 뷰로 |
| 셀프태핑 나사 — 나사 주변 최소 벽 두께 | 나사 지름과 동일 (M5 체결구면 나사홀 주변 최소 5 mm 벽두께) | — | [Protolabs Network — Threads & screws for 3D p…](https://www.hubs.com/knowledge-base/how-assemble-3d-printed-parts-threaded-fasteners/) | 뷰로 |
| 셀프태핑 나사 — 나사 물림률 | 제조사 스펙이 없을 때 파일럿 홀은 나사 물림(thread engagement) 75%–80% 가 되도록 | — | [Protolabs Network — Threads & screws for 3D p…](https://www.hubs.com/knowledge-base/how-assemble-3d-printed-parts-threaded-fasteners/) | 뷰로 |
| 셀프태핑 나사 — 홀 직경 보정 | 나사가 케이스에 파고들게 하려면 홀 직경에서 0.25 mm 를 뺀다. 반대로 관통(클리어런스) 홀은 직경에 0.25 mm 를 더한다 | — | [Protolabs Network — How do you design enclosu…](https://www.hubs.com/knowledge-base/enclosure-design-3d-printing-step-step-guide/) | 뷰로 |
| 셀프태핑 나사 — 보스 벽 두께 | 홀 주변 벽 두께는 최소 홀 직경 1개분이 시작점 (M5 나사 → 홀 주변 5 mm) | — | [Protolabs Network — Enclosure design for 3D p…](https://www.hubs.com/knowledge-base/enclosure-design-3d-printing-step-step-guide/) | 뷰로 |
| 압입 — 크러시 리브 방식 (FDM 권장 대안) | 압입용 크러시 리브: 0.2 mm 수직 크러시 리브를 샤프트/홀 전장에 테이퍼 없이 배치 (1회 조립 전용). 천이끼워맞춤용은 0.2 mm 리브에 약 2° 경사 테이퍼 | — | [AON3D — Engineering Fits: How to Design for 3…](https://www.aon3d.com/applications/engineering-fits-how-to-design-for-3d-printed-assemblies/) | 제조사 |
| 압입 — FDM 으로 달성 가능한 최고 정밀 등급 | 천이끼워맞춤(transition fit)이 FDM 프린터로 달성 가능한 가장 타이트한 치수공차. 그 이상은 수치 공차에 의존하지 말고 설계로 우회할 것 (구체적 간섭 수치는 제시하지 않음) | — | [AON3D — Engineering Fits for 3D Printed Assem…](https://www.aon3d.com/applications/engineering-fits-how-to-design-for-3d-printed-assemblies/) | 제조사 |
| 압입 — 헐거운 끼워맞춤 클리어런스 | 압출폭(extrusion width)의 1–2배. 0.6 mm 노즐 예: 타이트한 슬라이딩 핏 약 0.75 mm, 자유 이동 러닝 핏 약 1.5 mm. 압출폭은 통상 노즐경의 1.0–1.25배 | — | [AON3D — Engineering Fits for 3D Printed Assem…](https://www.aon3d.com/applications/engineering-fits-how-to-design-for-3d-printed-assemblies/) | 제조사 |
| 압입 — Prusa MK4/XL 실측 기반 클리어런스 | 헐거움(커버·조절부품) 0.30–0.40 mm, 표준 슬라이딩(탭·레일·인클로저) 0.20–0.25 mm, 스너그/위치결정 0.15–0.20 mm (표면 품질 의존도 큼) | — | [University of Florida Marston Science Library…](https://makerspace.uflib.ufl.edu/3dprocess/recommended-software-for-3d-printing/designing-for-3d-printing-tolerances-on-the-mk4-and-xl) | 대학 |
| 압입 — 일반 끼워맞춤 여유 | 타이트 피트 약 0.127 mm (0.005 in), 표준 피트 약 0.254 mm (0.010 in), 헐거운 피트 약 0.5 mm 이상(특히 슬라이딩). FDM/FFF 공정공차는 ±0.3–±0.5 mm | — | [MakerVerse — How to Manage 3D Printing Tolera…](https://www.makerverse.com/resources/3d-printing/3d-printing-tolerances-guide/) | 뷰로 |
| 압입 — FFF 공정 공차 | ± 0.5%, 하한 ± 0.5 mm (FFF). 비교: SLA/DLP ±0.2%(최소 ±0.1 mm), SLS/MJF ±0.3%(최소 ±0.3 mm) | — | [Raise3D — 3D Printing Tolerances: Importance,…](https://www.raise3d.com/blog/3d-printing-tolerances/) | 제조사 |
| 압입/조립 — 동시 빌드 어셈블리 최소 클리어런스 (Stratasys Fortus) | ABS/PC-ABS T12(0.18 mm 레이어): Z 0.36 mm, X/Y 0.31 mm. T16(0.25 mm): Z 0.51 mm, X/Y 0.31 mm. T20(0.33 mm): Z 0.66 mm, X/Y 0.31 mm. 정확도 미공시 프린터(Dimension/uPrint/Mojo)는 X/Y 0.51 mm, Z 는 레이어 두께의 최소 2배 | — | [Stratasys — FDM Best Practice: Assemblies (pd…](https://www.stratasys.com/siteassets/3dlc/high-school/fdm_bestpractice_assemblies.pdf) | 제조사 |
| 압입/조립 — 완전조립 빌드 클리어런스 (Stratasys Direct) | X/Y 0.015 in (0.381 mm), Z 는 슬라이스 두께 기준 최소값 (0.005 in 레이어면 Z 0.005 in). 분리 제작 후 조립 시 필요 최소 클리어런스는 FDM 장비 자체 공차와 동일 | — | [Stratasys Direct — FDM Design Guide](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 뷰로 |
| 압입 — 홀 언더사이즈 경향 | FDM 은 수직축 홀을 작게 프린트함(노즐 압착으로 압출 프로파일이 변형). 정확한 양은 프린터·슬라이서·홀 크기·재료마다 다름. 임계 홀은 작게 프린트 후 드릴링 권장 | — | [Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| 압입 — 핀 직경 임계값 5 mm | 5 mm 초과 핀은 외곽선+인필로 프린트되어 강함. 5 mm 미만 핀은 외곽선만으로 구성되어 불연속이 생기고 결합이 약해 파손되기 쉬움. 핀 뿌리에 작은 필렛 추가, 임계 시 홀을 프린트하고 기성 핀 삽입 권장 | — | [Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| 압입 — 실측 기반 간섭량 (커뮤니티, 검증 안 됨) | PLA 베어링 포켓 편측 간섭 0.05–0.10 mm, PETG 는 0.10 mm 까지. PLA 5 mm 홀은 약 0.24 mm 언더사이즈, 샤프트는 약 0.1 mm 오버사이즈. 인용: Markforged 산업용 장비 편측 약 0.05 mm 간섭이 '적정', 데스크톱 FDM 커뮤니티 통상 −0.1~−0.2 mm. ※ 블로그 자체 측정치이며 제3자 검증 없음 | — | [Creative3DP Tools — Press-Fit Tolerances for …](https://tools.creative3dp.com/blog/press-fit-tolerances-3d-printing/) | ⚠️커뮤니티 |
| 접착 — FDM PLA 에폭시 풀오프 강도 (표면처리별) | 3M EC-9323 B/A 2액형 구조용 에폭시(2:1 중량비), ASTM D4541 풀오프: 무처리 약 5.6 MPa, 이소프로판올 세정 8.5 MPa 초과(최고), 기계적 연마 약 6 MPa, 아세톤 세정 약 3.5 MPa(최저). 시편 50×50×2 mm, 접착면 20×20 mm, 조건당 5개 | — | [Influence of Surface Treatments on the Pull-O…](https://pmc.ncbi.nlm.nih.gov/articles/PMC12429150/) | 논문 |
| 접착 — FDM PLA 프린팅 파라미터 (위 논문) | 노즐 220°C, 베드 60°C, 레이어 0.1 mm, 인필 100%, 속도 60 mm/s, 노즐 0.4 mm, 래스터 ±45° | — | [PMC12429150 — Pull-Off Performance of Bonded …](https://pmc.ncbi.nlm.nih.gov/articles/PMC12429150/) | 논문 |
| 접착 — PLA 단일겹침 조인트 에폭시 파단하중 | Araldite 2011 / 2015-1 / 2021-1 에폭시로 접합한 PLA 단일겹침 조인트 최대 인장력 2690.48–3374.77 N, 파단 신장 3.260–4.300 mm. 겹침부 12.5 mm × 25 mm, 판 두께 5 mm, 폭 25 mm. 접착제 자체 인장강도: Araldite 2011 24 MPa, 2015-1 31 MPa, 2021-1 42 MPa | — | [Investigation of the Effects of Different Cur…](https://pmc.ncbi.nlm.nih.gov/articles/PMC11946243/) | 논문 |
| 접착 — PLA 조인트 최적 경화 조건 | 접착제 종류와 무관하게 80 °C 에서 1시간 경화한 시편이 PLA 단일겹침 조인트 최고 인장강도를 보임 | — | [PMC11946243 — Curing Methods on Adhesion Stre…](https://pmc.ncbi.nlm.nih.gov/articles/PMC11946243/) | 논문 |
| 접착 — PLA 프린팅 파라미터 (위 논문) | Ultimaker PLA Pearl White 2.85 mm 필라멘트, 노즐 210°C, 베드 60°C, 인필 100%, 레이어 0.2 mm, 속도 60 mm/s | — | [PMC11946243](https://pmc.ncbi.nlm.nih.gov/articles/PMC11946243/) | 논문 |
| 접착 — 접착 조인트 설계 갭 | 접착제용으로 부품 사이에 0.004 in (0.1 mm) – 0.008 in (0.2 mm) 추가 공간을 남길 것. 권장 접착제 Loctite HY4070 | — | [Forerunner 3D — FDM Part Design Guide](https://forerunner3d.com/fdm-part-design-guide/) | 뷰로 |
| 볼트 체결부 — 나사 머리 형상 | 캡 스크류 또는 플랜지 캡 스크류를 사용할 것. 'The flat surface eliminates multidirectional stresses from cracking the part.' | — | [Stratasys Direct — FDM Design Guidelines 2017…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 볼트 체결부 — 와셔 필요성 | 'Washers can also be used to spread the load over the largest possible surface area.' 정량 좌면 치수는 미제시 | — | [Stratasys Direct — FDM Design Guidelines 2017](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 볼트 체결부 — 프린트 나사산 대비 우선순위 | 'Lock nuts, embedded nuts, or metal inserts are all stronger fastening options than adding threads to the FDM plastic.' 즉 로크너트·매립너트·금속 인서트 > FDM 플라스틱 직접 태핑 | — | [Stratasys Direct — FDM Design Guidelines 2017](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 보스 설계 — FDM 은 벽 두께를 줄일 필요 없음 (사출 규칙 반증) | 'It is not necessary to reduce wall thickness of a boss, rib, or gusset in FDM parts. Generally bosses can be the same size as the part thickness or up to 0.02 in. (0.5 mm) less.' → 사출성형의 '리브 두께 = 벽의 50~60%' 규칙은 FDM 에 적용되지 않음 | — | [Stratasys Direct — FDM Design Guidelines 2017…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |
| 보스 설계 — 거싯/리브 보강 | FDM 부품에서 보스를 거싯이나 리브로 지지하는 것이 중요하며, 이는 해당 형상이 견딜 수 있는 응력을 증가시킴. FDM 부품은 보스·리브로 지지된 중공 설계 대신 솔리드로 설계 가능(빌드 시간·비용 절감) | — | [Stratasys Direct — FDM Design Guide (Bosses a…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 뷰로 |
| 보스 설계 — 드래프트 불필요 | 'Draft is unnecessary in FDM parts' — 우레탄 캐스팅 마스터 패턴으로 쓸 때만 필요. 기존 설계에 드래프트가 있어도 무방 | — | [Stratasys Direct — FDM Design Guide (Draft an…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 뷰로 |
| 프린트 나사산 — 형상 설계 | 뿌리에 라운드를 넣고 날카로운 모서리를 피할 것. 루트와 크레스트를 라운드 처리한 ACME 나사 형상이 FDM 에 잘 맞음. 'dog point' 헤드는 0.040 in (1.0 mm) 길이 (2015년판은 최소 1/32 in = 0.8 mm) | — | [Stratasys Direct — FDM Design Guide (Threads)](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 뷰로 |
| 인클로저 — 최소 벽 두께 / 내부 부품 여유 | 모든 인클로저 벽 최소 2 mm. 내부 부품 주위 0.5 mm 여유. 포트/플러그는 2 mm 여유(편측 1 mm). 위치결정 러그(lug)는 최소 폭 5 mm | — | [Protolabs Network — How do you design enclosu…](https://www.hubs.com/knowledge-base/enclosure-design-3d-printing-step-step-guide/) | 뷰로 |
| 인클로저 — 리브/거싯 두께 | 리브와 거싯은 벽 두께의 75–80% 로 설계 가능. ※ Stratasys 의 'FDM 에서는 줄일 필요 없음'과 상충 (conflicts 참조) | — | [Protolabs Network — Enclosure design for 3D p…](https://www.hubs.com/knowledge-base/enclosure-design-3d-printing-step-step-guide/) | 뷰로 |
| 빌드플레이트 접촉면 챔퍼 | 빌드플레이트에 닿는 FDM 부품의 모든 엣지에 45° 챔퍼 또는 라운드를 넣을 것 | — | [Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/) | 뷰로 |
| FDM 최소 벽 두께 (보스 벽 산정 기준) | 권장 최소 벽 두께 ≈ 레이어(슬라이스) 두께의 4배. 예: 0.010 in 레이어 → 0.040 in (1.02 mm). 표: 0.127 mm→0.508 mm, 0.18 mm→0.72 mm, 0.25 mm→1.00 mm, 0.33 mm→1.32 mm, 0.508 mm→2.54 mm | — | [Stratasys Direct — FDM Design Guide (Wall thi…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) | 뷰로 |
| FDM 강도 이방성 (체결부 방향 설계 근거) | 압출된 플라스틱은 X-Y 평면 인장 모드에서 가장 강하고, Z 방향 인장·전단 모드에서 가장 약함 | — | [Stratasys Direct — FDM Design Guidelines 2017](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) | 제조사 |

<details><summary><strong>출처가 밝힌 물리적 이유</strong> (29건)</summary>

- **스냅핏 — FDM 권장 클리어런스** — 공정별 치수 정확도 차이를 흡수해 조립 일관성을 확보하기 위함  <sub>[Protolabs Network — How do you design snap-fi…](https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/)</sub>
- **스냅핏 — 뿌리부 필렛 반경** — 응력을 넓은 면적에 분산시켜 결합부를 강화  <sub>[Protolabs Network — Snap-fit joints for 3D pr…](https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/)</sub>
- **스냅핏 — PLA 적합성** — PLA 는 취성이 커서 캔틸레버 변형 시 파단 위험이 큼  <sub>[Protolabs Network — Snap-fit joints for 3D pr…](https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/)</sub>
- **스냅핏 — 빌드 방향** — 레이어 접합으로 인한 이방성이 강도를 낮춤  <sub>[Protolabs Network — Snap-fit joints for 3D pr…](https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/)</sub>
- **스냅핏 — Z축 빌드 시 허용응력/변형률 감쇄** — 3D 프린팅 부품은 축별로 응력이 달라지므로, 최적 강도를 위해 캔틸레버는 X-Y 평면에 놓아야 함  <sub>[Fictiv — How to Design Snap Fit Components](https://www.fictiv.com/articles/how-to-design-snap-fit-components)</sub>
- **스냅핏 — FDM Z축 물성 페널티** — 레이어 간 결합이 스트랜드 내부 결합보다 약하기 때문 (이방성)  <sub>[Formlabs — How to Design and 3D Print Snap-Fi…](https://formlabs.com/blog/designing-3d-printed-snap-fit-enclosures/)</sub>
- **스냅핏 — FDM 인클로저 내부 여유 (PCB↔벽)** — FDM 부품이 약간 휘고(warp) 레이어 라인이 끼워맞춤을 방해하기 때문  <sub>[Formlabs — Snap-Fit Enclosures](https://formlabs.com/blog/designing-3d-printed-snap-fit-enclosures/)</sub>
- **스냅핏 — 암 테이퍼 비율** — 캔틸레버 스냅핏이 받는 응력을 줄이기 위함  <sub>[Printpool — How to Design Snap Fit Joints for…](https://www.printpool.co.uk/articles/how-to-design-snap-fit-joints-for-3d-printing)</sub>
- **리빙 힌지 — PLA 사용 가부** — 리빙 힌지는 파단 전 높은 신율(high elongation before breaking)과 우수한 인열 저항이 필요하기 때문  <sub>[Protolabs Network — Living hinges for 3D prin…](https://www.hubs.com/knowledge-base/how-design-living-hinges-3d-printing/)</sub>
- **열삽입 인서트 — 홀 직경 (간섭량)** — 간섭이 클수록 일반적으로 결합이 좋아짐  <sub>[UW–Madison ME Design Lab — Heat Set Inserts](https://medesignlab.me.wisc.edu/3d-printing/heat-set-inserts/)</sub>
- **열삽입 인서트 — 슬라이싱 설정** — 인필이 높을수록 부품 강도가 올라감; 월 루프가 많을수록 플라스틱-인서트 결합이 좋아짐  <sub>[UW–Madison ME Design Lab — Heat Set Inserts](https://medesignlab.me.wisc.edu/3d-printing/heat-set-inserts/)</sub>
- **압입 — 크러시 리브 방식 (FDM 권장 대안)** — 반복 사용 시 간섭량이 줄어들기 때문에 1회 조립 전용. 크러시 리브가 국부 변형해 주변 형상의 응력을 최소화하면서 제어된 간섭 제공  <sub>[AON3D — Engineering Fits: How to Design for 3…](https://www.aon3d.com/applications/engineering-fits-how-to-design-for-3d-printed-assemblies/)</sub>
- **압입 — 일반 끼워맞춤 여유** — 홀은 통상 작게 프린트되므로 임계 끼워맞춤은 리밍·기계가공 전제  <sub>[MakerVerse — How to Manage 3D Printing Tolera…](https://www.makerverse.com/resources/3d-printing/3d-printing-tolerances-guide/)</sub>
- **압입/조립 — 동시 빌드 어셈블리 최소 클리어런스 (Stratasys Fortus)** — 메이팅 부품이 빌드 중 서로 융착되는 것을 막기 위함  <sub>[Stratasys — FDM Best Practice: Assemblies (pd…](https://www.stratasys.com/siteassets/3dlc/high-school/fdm_bestpractice_assemblies.pdf)</sub>
- **압입/조립 — 완전조립 빌드 클리어런스 (Stratasys Direct)** — 메이팅 부품이 빌드 중 융착되는 것을 방지  <sub>[Stratasys Direct — FDM Design Guide](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf)</sub>
- **압입 — 홀 언더사이즈 경향** — 노즐이 압출 프로파일을 눌러 변형시키기 때문  <sub>[Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/)</sub>
- **압입 — 핀 직경 임계값 5 mm** — 작은 핀은 인필 없이 외곽선만으로 구성돼 층간 불연속이 생기기 때문  <sub>[Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/)</sub>
- **압입 — 실측 기반 간섭량 (커뮤니티, 검증 안 됨)** — PLA 는 취성이 있어 간섭이 과하면 균열이 감  <sub>[Creative3DP Tools — Press-Fit Tolerances for …](https://tools.creative3dp.com/blog/press-fit-tolerances-3d-printing/)</sub>
- **접착 — FDM PLA 에폭시 풀오프 강도 (표면처리별)** — 표면 청결도가 형태학적 변형보다 PLA 3D 프린팅 접합부의 접착력 향상에 지배적 역할을 함  <sub>[Influence of Surface Treatments on the Pull-O…](https://pmc.ncbi.nlm.nih.gov/articles/PMC12429150/)</sub>
- **볼트 체결부 — 나사 머리 형상** — 평평한 좌면이 다방향 응력을 없애 부품 균열을 방지하기 때문  <sub>[Stratasys Direct — FDM Design Guidelines 2017…](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **볼트 체결부 — 와셔 필요성** — 하중을 가능한 가장 넓은 표면적에 분산시키기 위함  <sub>[Stratasys Direct — FDM Design Guidelines 2017](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>
- **보스 설계 — 거싯/리브 보강** — 거싯/리브가 형상이 견딜 수 있는 응력량을 증가시키기 때문  <sub>[Stratasys Direct — FDM Design Guide (Bosses a…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf)</sub>
- **보스 설계 — 드래프트 불필요** — FDM 은 적층 공정이라 금형 이형이 없기 때문  <sub>[Stratasys Direct — FDM Design Guide (Draft an…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf)</sub>
- **프린트 나사산 — 형상 설계** — 사출성형과 마찬가지로 날카로운 모서리가 플라스틱 부품의 응력 집중원이 되기 때문. dog point 는 나사가 빌드 챔버에서 아래를 향하고 서포트에 둘러싸일 때 나사산 생성을 쉽게 함  <sub>[Stratasys Direct — FDM Design Guide (Threads)](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf)</sub>
- **인클로저 — 최소 벽 두께 / 내부 부품 여유** — 왜곡, 수축, 프린터 공차를 보상하기 위함  <sub>[Protolabs Network — How do you design enclosu…](https://www.hubs.com/knowledge-base/enclosure-design-3d-printing-step-step-guide/)</sub>
- **인클로저 — 리브/거싯 두께** — 재료를 줄이면서 강성과 응력 분산을 유지  <sub>[Protolabs Network — Enclosure design for 3D p…](https://www.hubs.com/knowledge-base/enclosure-design-3d-printing-step-step-guide/)</sub>
- **빌드플레이트 접촉면 챔퍼** — elephant's foot 와 warping 이 끼워맞춤에 미치는 영향을 완화  <sub>[Protolabs Network — How to design parts for F…](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/)</sub>
- **FDM 최소 벽 두께 (보스 벽 산정 기준)** — 최소 컨투어 폭으로 여러 레이어를 쌓으면 형상이 취성화되기 때문  <sub>[Stratasys Direct — FDM Design Guide (Wall thi…](https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf)</sub>
- **FDM 강도 이방성 (체결부 방향 설계 근거)** — 레이어는 스트랜드를 가로지르는 'hot flow' 로 결합되며(한 스트랜드가 식는 동안 다른 스트랜드가 그 위에 놓임) 이 결합이 스트랜드 자체보다 약하기 때문  <sub>[Stratasys Direct — FDM Design Guidelines 2017](https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)</sub>

</details>

### ⚠️ 5-X. 사출성형 규칙 — FDM에 해당 없음

아래는 **사출성형 기준**입니다. FDM에는 적용되지 않거나 다르게 적용됩니다.
특히 **리브 두께 = 벽의 50–60 %** 규칙은 **싱크마크 방지**용이고, FDM은 층별 적층이라 싱크마크가 없습니다.

| 항목 | 값 | 조건 | 출처 | 등급 |
|---|---|---|---|---|
| 스냅핏 — 재료별 최대 허용 변형률 | PLA 4–8%, ABS 7%, Nylon 4–15%, ABS-Like 20–40%, VeroWhite 10–25%, Transparent 10–25% | — | [Fictiv — How to Design Snap Fit Components](https://www.fictiv.com/articles/how-to-design-snap-fit-components) | [사출] 뷰로 |
| 스냅핏 — 캔틸레버 변형률 공식 | εmax = 1.5 × (t × Y) / (L² × Q). t=빔 두께, Y=선단 처짐, L=빔 길이, Q=deflection-magnification factor (단순 케이싱은 Q=1, 변형률 최악조건) | — | [Fictiv — How to Design Snap Fit Components](https://www.fictiv.com/articles/how-to-design-snap-fit-components) | [사출] 뷰로 |
| 스냅핏 — 끼워맞춤 간극 (Fictiv/Core77 계열) | 타이트 피트 0.2 mm, 클로즈핏 스냅조인트 0.3 mm, 슬라이드핏·피벗 조인트 0.4 mm. 3D 프린팅은 프린터·공정에 따라 0.1–0.3 mm 추가 여유 | — | [Fictiv — How to Design Snap Fit Components](https://www.fictiv.com/articles/how-to-design-snap-fit-components) | [사출] 뷰로 |
| 스냅핏 — 뿌리부 필렛 (Fictiv) | 벽 두께의 약 절반 반경 (a radius about half the wall thickness at the root works well) | — | [Fictiv — How to Design Snap Fit Components](https://www.fictiv.com/articles/how-to-design-snap-fit-components) | [사출] 뷰로 |
| 스냅핏 — 드래프트 각 (사출 규칙, FDM 해당 없음) | 스냅 암 양면에 1–2° 드래프트. 단 이는 사출성형 규칙이며, Stratasys 는 'Draft is unnecessary in FDM parts' 라고 명시함 | — | [Fictiv — How to Design Snap Fit Components (사…](https://www.fictiv.com/articles/how-to-design-snap-fit-components) | [사출] 뷰로 |
| 스냅핏 — 포트 개구부 여유 | 포트 개구부 둘레 전체에 2.0 mm 추가 | — | [Formlabs — Snap-Fit Enclosures](https://formlabs.com/blog/designing-3d-printed-snap-fit-enclosures/) | [사출] 제조사 |
| 스냅핏 — 삽입력(mating force) 상한 | P ≤ 50 N ~ 100 N ('an ergonomic value for an estimated finger strength average') | — | [HP MJF Handbook — Snap-fits: Design for HP MJ…](https://endeavor3d.com/wp-content/uploads/2024/12/Snap-Fits-Design-for-HP-MJF-Union-Joints-Design.pdf) | [사출] 제조사 |
| 스냅핏 — 허용 변형률 산정 규칙 | 허용 변형률 ε < (1/3) × 재료의 항복시 신율(elongation at yield). ※ 원문이 '사출성형 등 다른 플라스틱 공정의 통상 권고를 참조하라'고 명시 → FDM 고유 규칙 아님 | — | [HP MJF Handbook — Snap-fits](https://endeavor3d.com/wp-content/uploads/2024/12/Snap-Fits-Design-for-HP-MJF-Union-Joints-Design.pdf) | [사출] 제조사 |
| 스냅핏 — 캔틸레버 처짐 공식 (단면형상별) | 등단면 직사각형: y = 0.67 × (ε/h) × L² / 두께를 h→h/2 로 테이퍼: y = 1.09 × (ε/h) × L² / 폭을 b→b/4 로 테이퍼: y = 0.86 × (ε/h) × L². 삽입력 P = (b·h²/6) × (E·ε/L) | — | [HP MJF Handbook — Snap-fits (Figure 13)](https://endeavor3d.com/wp-content/uploads/2024/12/Snap-Fits-Design-for-HP-MJF-Union-Joints-Design.pdf) | [사출] 제조사 |
| 스냅핏 — 언더컷(오버행) 깊이 | 최소 1 mm. 또한 필요 처짐 y ≥ 오버행 깊이 t 여야 조립·분해 가능 | — | [HP MJF Handbook — Snap-fits](https://endeavor3d.com/wp-content/uploads/2024/12/Snap-Fits-Design-for-HP-MJF-Union-Joints-Design.pdf) | [사출] 제조사 |
| 스냅핏 — 조립각 / 분해각 | 조립각(assembly angle) 권장 35°–40°. 분해각(disassembly angle) 90° 는 영구 결합(분해 불가). 분해각 = 조립각이면 조립·분해에 같은 힘 필요 | — | [HP MJF Handbook — Snap-fits](https://endeavor3d.com/wp-content/uploads/2024/12/Snap-Fits-Design-for-HP-MJF-Union-Joints-Design.pdf) | [사출] 제조사 |
| 스냅핏 — 테이퍼 빔 | 등단면 빔은 뿌리에 응력이 집중되고 변형률 분포가 불균일. 테이퍼 빔은 재료를 덜 쓰면서 변형률을 캔틸레버 전체에 고르게 분산시켜 응력 집중과 조립·분해력을 줄임 | — | [HP MJF Handbook — Snap-fits](https://endeavor3d.com/wp-content/uploads/2024/12/Snap-Fits-Design-for-HP-MJF-Union-Joints-Design.pdf) | [사출] 제조사 |
| 스냅핏 — 최소 두께 (MJF 뷰로 기준) | 스냅핏 요소(베이스와 잠금부 모두) 전체에 최소 1 mm (3/64") 두께. 설계 시작 공차는 공정공차 ±0.2 mm (ISO 286 IT Grade 13) | — | [Endeavor 3D — Designing 3D Printed Parts with…](https://endeavor3d.com/designing-mjf-parts-with-inserts-threads-and-snap-fits/) | [사출] 뷰로 |
| 리빙 힌지 — SLS 치수 (비교용) | 0.3–0.8 mm 두께, 최소 5 mm 길이, PA12 또는 PA11 | — | [Protolabs Network — Living hinges for 3D prin…](https://www.hubs.com/knowledge-base/how-design-living-hinges-3d-printing/) | [사출] 뷰로 |
| 리빙 힌지 — 단면 형상 | 바깥면은 길고 곡선, 안쪽면은 짧게 (a long, curved outer surface and a short inner surface) | — | [Protolabs Network — Living hinges for 3D prin…](https://www.hubs.com/knowledge-base/how-design-living-hinges-3d-printing/) | [사출] 뷰로 |
| 열삽입 인서트 — M4 실제 인서트 제원 (McMaster 94180A351) | 최대 홀 직경 0.226 in (5.74 mm), 드릴 No.2, 최소 재료 두께 7.50→5.47 mm, 인서트 길이 6.35 mm, 외경 4.70 mm / 5.84 mm (테이퍼) | — | [McMaster-Carr 94180A351 Tapered Heat-Set Inse…](https://medesignlab.me.wisc.edu/wp-content/uploads/sites/2200/2024/08/M4-Heat-Set-Insert-Part-Drawing.pdf) | [사출] 제조사 |
| 열삽입 인서트 — M5 실제 인서트 제원 (McMaster 94180A361) | 최대 홀 직경 0.303 in (7.70 mm), 드릴 사이즈 N, 최소 재료 두께 7.50 mm, 인서트 길이 8.33 mm, 외경 6.73 mm / 7.82 mm (테이퍼) | — | [McMaster-Carr 94180A361 Tapered Heat-Set Inse…](https://medesignlab.me.wisc.edu/wp-content/uploads/sites/2200/2024/08/M5-Heat-Set-Insert-Part-Drawing.pdf) | [사출] 제조사 |
| 열삽입 인서트 — 보스 외경 / 벽 두께 최적값 | 보스 두께(보스 외경) 최적값은 평균적으로 홀 직경의 2배 (Optimum thickness, on average, is two times the hole diameter) | — | [Tri-Star Industries — Threaded Inserts for Pl…](https://cdn.thomasnet.com/ccp/01002084/42443.pdf) | [사출] 제조사 |
| 열삽입 인서트 — 홀 깊이 | 최소 깊이 = 인서트 길이 + 0.030 in (0.76 mm). 스트레이트 홀은 최대 1° 테이퍼(편측 0.5°), 테이퍼 홀은 약 8° 포함각. 인서트는 플라스틱 표면과 같은 높이 또는 0.005 in (0.13 mm) 위로 안착 예상 | — | [Tri-Star Industries — Threaded Inserts for Pl…](https://cdn.thomasnet.com/ccp/01002084/42443.pdf) | [사출] 제조사 |
| 열삽입 인서트 — 홀 직경이 너무 클 때 | 홀 직경이 권장보다 크면 밀려나는 재료가 적어 인서트가 플라스틱에 완전히 캡슐화되지 않고 성능값이 낮아짐 | — | [Tri-Star Industries — Threaded Inserts for Pl…](https://cdn.thomasnet.com/ccp/01002084/42443.pdf) | [사출] 제조사 |
| 열삽입 인서트 — 주변 여유 공간(이상값) | 'In a perfect world, there would be 0.25 in. (6.35mm) of space around an insert if it is surrounded by features on all sides.' | — | [Protolabs — Threading in 3D Printing: Heat Se…](https://www.protolabs.com/resources/blog/threading-and-inserts-for-3d-printing/) | [사출] 뷰로 |
| 열삽입 인서트 — 모서리로부터 거리 | 인서트 직경의 최소 절반 이상 모서리에서 떨어뜨릴 것 | — | [Fictiv — 3D Printing Inserts: Types, Installa…](https://www.fictiv.com/articles/solving-common-problems-with-3d-printed-inserts) | [사출] 뷰로 |
| 열삽입 인서트 — 인서트 주변 재료량 (MJF 뷰로) | 인서트 내경의 2배 이상을 주변 재료로 확보. 1/8" 나사면 홀 주변 최소 1/4" 재료, 공차 ±1/64" | — | [Endeavor 3D — Designing Parts with Inserts, T…](https://endeavor3d.com/designing-mjf-parts-with-inserts-threads-and-snap-fits/) | [사출] 뷰로 |
| 매립 너트 — 캐비티 클리어런스 (Fictiv) | 표준 육각너트 캐비티는 0.05 mm 클리어런스가 대체로 적절 | — | [Fictiv — 3D Printing Inserts](https://www.fictiv.com/articles/solving-common-problems-with-3d-printed-inserts) | [사출] 뷰로 |
| 셀프태핑 나사 — 파일럿 홀 직경 (사출 열가소성 수지 규칙) | Di = 0.86 × D (Bayblend 저PC), 0.89 × D (Bayblend 고PC), 0.90 × D (Makrolon 비강화 / Apec), 0.92 × D (Makrolon 유리섬유강화). 유효 범위 D = 2.9–5.1 mm. ※ 사출성형 PC/ABS 계열 대상이며 FDM·PLA 대상 아님 | — | [Covestro — Self-tapping screws for thermoplas…](https://solutions.covestro.com/-/media/covestro/solution-center/whitepapers/self-tapping-screws-for-thermoplastics.pdf) | [사출] 제조사 |
| 셀프태핑 나사 — 삽입 속도와 마찰열 | 적정 삽입 속도에서 발생한 마찰열이 나사산 플랭크 부위 플라스틱을 살짝 녹여 접선응력을 낮추고 스트리핑 토크를 높임. 과도한 마찰열(고속 너트러너)은 용융 영역을 키워 스트리핑 토크를 낮춤. 저마찰열(저속·수동 체결)은 높은 접선응력을 유발 | — | [Covestro — Self-tapping screws for thermoplas…](https://solutions.covestro.com/-/media/covestro/solution-center/whitepapers/self-tapping-screws-for-thermoplastics.pdf) | [사출] 제조사 |
| 셀프태핑 나사 — 보스 직경·물림 길이 (논문, 원문 미열람) | 보스 직경 = 나사 지름의 2.5배가 가장 실용적, 스트리핑 토크는 물림 길이가 나사 유효경의 약 2.5배에서 포화. ※ ScienceDirect 403 으로 원문 페이지를 열지 못했고 검색 요약만 확인함 — 수치 재검증 필요 | — | [Journal of Manufacturing Processes — Investig…](https://www.sciencedirect.com/science/article/abs/pii/S1526612522005370) | [사출] ⚠️커뮤니티 |
| 볼트 체결부 — 상대부품 관통홀 직경 (jack-out 방지) | 상대부품의 클리어런스 홀은 나사 외경보다 크고 인서트 직경보다 작아야 함. 홀이 인서트 직경보다 크면 인서트가 빠져나오는 jack-out 조건이 됨 | — | [Tri-Star Industries — Threaded Inserts for Pl…](https://cdn.thomasnet.com/ccp/01002084/42443.pdf) | [사출] 제조사 |

### 5-C. 출처 간 충돌 (9건)

**FDM 에서 프린트 가능한 최소 나사산 크기**

> Stratasys Direct 2015년판: 홀·포스트 직경 1/16 in (1.6 mm) 미만은 불가 (https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf) / Stratasys Direct 2019년판: 나사홀 0.15 in (3.81 mm) 미만, 포스트 0.08 in (2.03 mm) 미만 회피 (https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) / Protolabs Network: FDM 프린트 나사산은 M5 미만 회피 (https://www.hubs.com/knowledge-base/how-assemble-3d-printed-parts-threaded-fasteners/) / Formlabs: 최소 1/4"-20 또는 M6 이상 (https://formlabs.com/blog/adding-screw-threads-3d-printed-parts/) / Forerunner 3D: 1/2 in 직경 미만 홀·포스트는 불가능 (https://forerunner3d.com/fdm-part-design-guide/) — 1.6 mm 부터 12.7 mm 까지 8배 차이

**보스·리브·거싯 두께 (사출 규칙 vs FDM)**

> 사출성형 통설: 리브 두께 = 벽의 50~60% (싱크마크 방지 목적, FDM 무관) / Protolabs Network 인클로저 가이드: 리브·거싯은 벽 두께의 75–80% (https://www.hubs.com/knowledge-base/enclosure-design-3d-printing-step-step-guide/) / Stratasys Direct: FDM 에서는 보스·리브·거싯 벽 두께를 줄일 필요가 전혀 없고, 보스는 부품 두께와 같거나 최대 0.02 in (0.5 mm) 얇게 (https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf)

**스냅핏 FDM 클리어런스**

> Protolabs Network: FDM 0.5 mm (https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/) / Fictiv·Core77: 타이트 0.2 mm, 클로즈핏 스냅 0.3 mm, 슬라이드/피벗 0.4 mm (https://www.fictiv.com/articles/how-to-design-snap-fit-components , https://www.core77.com/posts/65318/how-to-design-snap-fit-components) / Endeavor 3D: 공정공차 ±0.2 mm 에서 출발 (https://endeavor3d.com/designing-mjf-parts-with-inserts-threads-and-snap-fits/)

**열삽입 인서트 주변 보스 벽 두께**

> Stratasys Direct: 인서트 외경 바깥으로 최소 0.080 in (2.03 mm) (https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf) / Tri-Star Industries(인서트 제조사): 보스 두께 최적값 = 홀 직경의 2배 (https://cdn.thomasnet.com/ccp/01002084/42443.pdf) / Endeavor 3D: 인서트 내경의 2배 이상 주변 재료 (https://endeavor3d.com/designing-mjf-parts-with-inserts-threads-and-snap-fits/) / Protolabs: 이상적으로는 인서트 주위 0.25 in (6.35 mm) (https://www.protolabs.com/resources/blog/threading-and-inserts-for-3d-printing/)

**열삽입 인서트 홀 직경 (간섭량)**

> UW–Madison ME Design Lab: 인서트 외경 − 0.2~0.4 mm (https://medesignlab.me.wisc.edu/3d-printing/heat-set-inserts/) / McMaster-Carr M4 도면(94180A351): 최대 홀 직경 0.226 in = 5.74 mm, 인서트 대경 5.84 mm → 간섭 0.10 mm 가 상한 (https://medesignlab.me.wisc.edu/wp-content/uploads/sites/2200/2024/08/M4-Heat-Set-Insert-Part-Drawing.pdf) / McMaster-Carr M5 도면(94180A361): 최대 홀 직경 0.303 in = 7.70 mm, 인서트 대경 7.82 mm → 간섭 0.12 mm 상한 (https://medesignlab.me.wisc.edu/wp-content/uploads/sites/2200/2024/08/M5-Heat-Set-Insert-Part-Drawing.pdf) — 대학 가이드의 권장 간섭이 제조사 도면상 최대 간섭보다 2~4배 큼

**PLA 스냅핏 사용 가부**

> Protolabs Network: PLA 는 취성 때문에 스냅핏에 권장하지 않음, ABS·나일론·TPU 를 사용하라 (https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/) / Formlabs: FDM 열가소성 수지로 ABS 와 PLA 를 스냅핏 인클로저 재료로 나열 (https://formlabs.com/blog/designing-3d-printed-snap-fit-enclosures/) / Fictiv: PLA 최대 허용 변형률 4–8% 로 ABS(7%)와 동등 이상 수치를 제시 (https://www.fictiv.com/articles/how-to-design-snap-fit-components)

**압입(interference) 간섭량 [mm]**

> AON3D(제조사): 수치 간섭 대신 0.2 mm 크러시 리브 권장, 천이끼워맞춤이 FDM 한계라며 간섭 수치 자체를 제시하지 않음 (https://www.aon3d.com/applications/engineering-fits-how-to-design-for-3d-printed-assemblies/) / MakerVerse: 타이트 피트 0.127 mm 클리어런스(=음의 간섭 아님) (https://www.makerverse.com/resources/3d-printing/3d-printing-tolerances-guide/) / UF Makerspace(Prusa MK4/XL): 최소값이 스너그 0.15–0.20 mm 클리어런스로, 음의 간섭 항목 자체가 없음 (https://makerspace.uflib.ufl.edu/3dprocess/recommended-software-for-3d-printing/designing-for-3d-printing-tolerances-on-the-mk4-and-xl) / Creative3DP(커뮤니티): PLA 편측 0.05–0.10 mm, PETG 0.10 mm, Markforged 산업기 편측 0.05 mm 인용 (https://tools.creative3dp.com/blog/press-fit-tolerances-3d-printing/) — 1·2순위 출처는 FDM 압입에 수치 간섭을 아예 권하지 않고 크러시 리브로 우회하는 반면, 커뮤니티 출처만 구체 수치를 제시

**스냅핏 캔틸레버 허용 변형률 산정법**

> HP MJF Handbook: 허용 변형률 < (1/3) × 항복시 신율, 단 원문이 이를 '사출성형 등 다른 공정의 통상 권고'로 명시 (https://endeavor3d.com/wp-content/uploads/2024/12/Snap-Fits-Design-for-HP-MJF-Union-Joints-Design.pdf) / Fictiv: 재료별 최대 허용 변형률 표를 직접 제시 (PLA 4–8%, ABS 7%) 하고 Z축은 50% 감쇄 (https://www.fictiv.com/articles/how-to-design-snap-fit-components) — 전자는 파단신율의 1/3, 후자는 절대값 표로 접근법이 다름

**접착 — CA(순간접착제) vs 에폭시 우열**

> 검색 스니펫 수준에서 'cyanoacrylate 가 낮은 점도 덕에 에폭시보다 전단강도가 높다'는 주장이 반복되나(출처: Int. J. Adhesion & Adhesives, S0143749620300646 — ScienceDirect 403 으로 원문 열람 실패, 또한 시험 재료가 ASA·나일론이며 PLA 아님) / 실제로 원문을 열람한 PLA 대상 연구는 모두 에폭시만 시험함 (3M EC-9323 풀오프 5.6–8.5 MPa, PMC12429150 / Araldite 계열 단일겹침 2690–3375 N, PMC11946243) — PLA 에 대한 CA vs 에폭시 직접 비교 정량 데이터는 확인하지 못함

---

## 6. 후처리 · 표면 · 기타

수집 49건 (FDM 44 · 사출 5)

| 항목 | 값 | 조건 | 출처 | 등급 |
|---|---|---|---|---|
| 표면 조도 Ra — FDM 무처리(as-printed) | 250–900 μin Ra (≈6.4–22.9 µm). 원문: "Surface roughness is ~250-900 μin Ra as-printed (geometry and orientation dependent)" | 데스크톱 FDM/FFF(Prusa MK3S/MK4, Bambu Lab X1C) 레이어 0.008 in(0.203 mm) / Fortus 450 0.010 in / Fortus 900 0.013 i… | [Xometry — Manufacturing Standards (FDM 섹션)](https://www.xometry.com/manufacturing-standards/) | 뷰로 |
| 표면 조도 Ra — 레이어 높이별 (PLA, 곡면 외부) | 레이어 0.1 mm → Ra 7.58–9.26 µm / 레이어 0.3 mm → Ra 21.20–23.37 µm. 최적조건 ANFIS 예측 Raext = 8.14 µm, Rz < 38 µm. 시험범위: 레이어 0.1/0.2/0.3 mm, 속도 30–50 mm/s, 노즐온도 195–205 °C | PLA, FFF, 반구형 곡면 측정(평평한 수직벽 아님) | [Analysis of AM Parameters on Surface Roughnes…](https://pmc.ncbi.nlm.nih.gov/articles/PMC8309545/) | 논문 |
| 표면 조도 Ra — 레이어 높이별 (PLA, 0° 적층각) | 레이어 0.15 mm → Ra 9.11 µm (출력 158분) / 레이어 0.20 mm → Ra 10.48 µm (출력 120분). 시험범위 0.05–0.25 mm(0.05 간격), 최소 조도는 0.05 mm에서 발생. 주의: 원문 페이지에서 전 구간(0.10/0.25 mm) 수치표는 열람되지 않아 위 2점만 확정 | Creality Ender 3, PLA, 적층각 0°, Mitutoyo Surftest SJ-301로 측정 | [The effect of layer height on the surface rou…](https://iopscience.iop.org/article/10.1088/1757-899X/1034/1/012096) | 논문 |
| 표면 조도 Ra — 출력 배향(경사각)별 | 레이어 0.25 mm 고정, 배향 5°–85° 시험. 80°에서 실측 Ra 약 40–50 µm(컷오프 8 mm), 85°에서 약 20–30 µm로 유의하게 감소. 각도가 커질수록 80°까지는 Ra 증가, 85°에서 감소 | PLA, BCN3D Sigma 듀얼 압출기, 레이어 0.25 mm | [Influence of Print Orientation on Surface Rou…](https://pmc.ncbi.nlm.nih.gov/articles/PMC6926983/) | 논문 |
| 표면 마감 — 배향 설계 원칙 | 정성적. 원문: "A vertical build orientation can often improve overall surface finish, minimizing the appearance of uneven layer lines." 속도 최적 배향은 표면품질·강도를 희생하며, 표면품질 최적 배향은 출력은 오래 걸리지만 후처리 수작업이 크게 줄어 총 소요시간이 오히려 짧아질 수 있음(예: 곡면 코너 패널을 수평 대신 수직 출… | 산업용 FDM (ULTEM 9085 등). 가용성 서포트를 못 쓰는 소재는 자립각(self-supporting angle) 활용으로 브레이크어웨이 서포트 접촉 감소 | [Stratasys — Application Brief: Designing for …](https://www.stratasys.com/siteassets/industries-and-applications/3d-printing-applications/production-parts/ab_fdm_surfacefinish_0819a.pdf) | 제조사 |
| 샌딩 — 시작 그릿(레이어 높이 기준) | 레이어 200 µm 이하 또는 결함이 없는 프린트 → 150 grit부터 시작. 뚜렷한 결함이 있거나 레이어 300 µm 이상 → 100 grit부터 시작. 이후 220 → 400 → 600 → 1000 → 2000 grit 순서. FDM 파트는 5000 grit까지 샌딩 가능 | FDM 전반(PLA/ABS) | [Protolabs Network (구 Hubs) — Post processing …](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/) | 뷰로 |
| 샌딩 — 그릿 단계별 역할 | 100–220 grit: 레이어 라인 제거 / 320–400 grit: 스크래치 평활 / 600–1000 grit: 표면 준비 / 1500–2000+ grit: 미러(고광택) 마감. 서포트 제거 편의를 위한 슬라이서 Z-gap 0.1–0.25 mm 권장 | PLA 포함 FDM 전반. 구체적 Ra 수치·제거량은 이 문서에 없음 | [Protolabs Network — Sanding 3D prints: Techni…](https://www.hubs.com/knowledge-base/how-to-get-smooth-3d-prints/) | 뷰로 |
| 폴리싱(연마광택) | 2000 grit까지 샌딩 후 택클로스·온수 세척 → 버핑휠 또는 극세사포 + 플라스틱 연마제(Blue Rouge 등). 장점으로 "용제를 쓰지 않아 파트를 뒤틀거나 공차를 바꾸지 않음"을 명시. 단, 미러 마감을 원하면 사전 샌딩이 철저해야 하고 그 샌딩 자체가 공차에 영향 | ABS, PLA 등 표준 열가소성 수지 | [Protolabs Network — Post processing for FDM p…](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/) | 뷰로 |
| 아세톤 대체품 — PLA용 용제 | 정성적. 아세톤은 ABS 평활용. PLA는 THF 또는 MEK로 평활 가능하나 "ABS에 비해 매끄러운 표면을 얻기가 일반적으로 더 어렵다". 딥핑(침지)은 수 초 이내 완전 침지 후 즉시 인출. 아세톤은 ABS 접합(콜드 웰딩)에도 사용 | PLA(THF/MEK), ABS·HIPS(아세톤). 다수 용제 증기는 인화·폭발성 | [Protolabs Network — Post processing for FDM p…](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/) | 뷰로 |
| 화학(용제) 평활 — PLA 조도 감소 정량 | 침지 30 s 및 60 s. Ra 개선율: 클로로포름 97%, 디클로로메탄 94%, THF 약 80%, 에틸아세테이트 35%. 침지시간은 유의 인자가 아니었음. 처리 후 질량 증가 ΔW: 에틸아세테이트 3.7%, THF 7.1%, DCM 10.4%, 클로로포름 16.0%. 결정화도 유도: 미처리 ≈0% → 12.15 / 24.60 / 38.5 / 41.70%. 클로로포름 처리재는 내열이 약 50 °C 상승 | PLA, FDM. 용제 침지(액상) 방식 | [Impact of Chemical Post-Processing in FDM on …](https://pmc.ncbi.nlm.nih.gov/articles/PMC6473746) | 논문 |
| 프라이머 — 도포 조건 | 에어로졸 프라이머 2코트. 1차 코트는 짧고 빠른 스트로크로 파트에서 약 15–20 cm 거리에서 분사(고임 방지). 건조 후 600 grit로 결함 제거, 최종 코트는 가볍고 빠르게. 모형용 프라이머 사용(철물점용 두꺼운 프라이머는 뭉쳐서 대량 샌딩 유발) | 도장 목적이면 샌딩은 600 grit까지만 하면 충분 | [Protolabs Network — Post processing for FDM p…](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/) | 뷰로 |
| 도장 — 코트 수 및 공차 영향 | 페인트는 매우 얇게 여러 번. 보통 2–4 레이어에서 불투명해짐 → 30분 정착 → 코트마다 폴리싱. 탑코트 1–2 레이어. 단점으로 "페인트와 프라이머가 모델에 부피를 더해 공차를 바꾸며, 조립품의 일부일 때 문제가 될 수 있다"고 명시(수치는 없음) | FDM 전반 | [Protolabs Network — Post processing for FDM p…](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/) | 뷰로 |
| 에폭시·필러 갭 메움 | 작은 공극·보이드는 에폭시(XTC-3D 등)로 충전, 추가 가공 불필요할 수 있음. 큰 갭·다중 프린트 접합부는 오토바디 필러(경화 후 샌딩 필요). ABS 프린트는 ABS 필라멘트 : 아세톤 = 1 : 2 슬러리로 충전. 에폭시 작업시간 10–15분. 마감 시 1000 grit 이상으로 경화 후 경량 샌딩 → 2차 코트 | 에폭시는 소형 보이드 전용, ABS 슬러리는 ABS 프린트 전용 | [Protolabs Network — Post processing for FDM p…](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/) | 뷰로 |
| 에폭시 코팅 — 공차 영향(제조사 주장) | 장점으로 "매우 얇은 에폭시 층은 프린트 공차에 그리 큰 영향을 주지 않는다(단, 사전 샌딩을 했다면 예외)"고 서술. 단점: 레이어 라인은 매끄러운 셸 아래에 그대로 남아 보임; 과다 도포 시 디테일·모서리에 고여 '흘러내린' 외관 | 2액형 에폭시(XTC-3D 등) | [Protolabs Network — Post processing for FDM p…](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/) | 뷰로 |
| 금속 도금(전기도금) | 정류기 1–3 V로 도금, 최대 5 V. 도전화 처리: 고품질 도전성 페인트(모든 소재) 또는 흑연 : 아세톤 1 : 1 용액(ABS 전용). 베이스 플레이트는 구리 또는 니켈. 장점으로 "외곽 금속층이 매우 얇아 도금이 제대로 되면 공차를 타이트하게 유지할 수 있다" | FDM 파트 내마모·의장 표면용 | [Protolabs Network — Post processing for FDM p…](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/) | 뷰로 |
| 어닐링 — PLA 권장 조건 (제조사 공식표) | PLA: 50–60 °C, 6–12 h. PLA-CF/GF: 55–60 °C, 6–12 h. (참고: PETG 60–70 °C 4–8 h이나 표에 "annealing not recommended" 병기, PETG-CF/GF 65–70 °C, ABS/ASA 80–90 °C, PC/PC-CF 85–100 °C, TPU '일반적으로 어닐링하지 않음', PA 80–100 °C, PA-CF/GF~PET-CF/GF 90–130 °C, … | 온도 균일하고 용량이 큰 오븐(강제대류) 필요. 전자레인지·주방 오븐 금지. 프린트를 가열부에 가까이 두지 말 것 | [Bambu Lab Wiki — Work After Printing Finished…](https://wiki.bambulab.com/en/filament-acc/acc/print-finish-adv) | 제조사 |
| 어닐링 — 부작용 및 완화(제조사 공식) | 정성적. 리스크: "프린트가 변형·휨 발생, 특히 크거나 얇은 것일수록 심함"; PLA·PETG·결정성 소재군은 추가로 "인성(toughness)이 저하될 수 있음". 완화책: 단계적(stepped/gradual) 어닐링 — 낮은 온도에서 일정 시간 → 중간 온도 → 높은 온도 순으로 승온 | PLA, PETG 등 전 소재 | [Bambu Lab Wiki — Annealing the Print](https://wiki.bambulab.com/en/filament-acc/acc/print-finish-adv) | 제조사 |
| 어닐링 — 치수변화 방향성(제조사 실험) | 80 × 10 × 4 mm 프리즘 560개(재료 4종 × 온도 7수준 × 20개), 100% 인필, 전기오븐 30분. 온도수준: 상온, 70, 90, 110, 130, 150, 170 °C. 결과: 모든 시편이 X축(최장 치수)에서 가장 크게 수축, Y축은 훨씬 적게 수축, Z축은 오히려 신장. PLA는 70 °C에서 이미 상당한 치수변화, 고온에서 휨, 170 °C에서 완전 붕괴(용융). (축별 % 수치는 원문 그래프 이미… | PLA, PETG, ASA, ABS. 시편은 100% 인필 | [Prusa Research — How to improve your 3D print…](https://blog.prusa3d.com/how-to-improve-your-3d-prints-with-annealing_31088/) | 제조사 |
| 어닐링 — PLA 강도·내열 vs 형상 트레이드오프 | PLA는 90 °C 이상 어닐링에서 인장강도 최고이고 내열(HDT, 25 g/100 g 하중에서 2 mm 처짐 기준)도 90 °C 이상에서 극적으로 향상. 그러나 70 °C 초과에서 심하게 휘어, PLA 90 °C / PETG 110 °C에서 45분 어닐링한 MK3S 익스트루더 부품은 "복잡한 형상과 비교적 정밀한 치수를 요구하는 부품에는 두 소재 모두 완전히 사용 불가"로 판정. Charpy 충격시험에서 PLA는 모든 온도… | 어닐링 시간 30분(대형 부품은 45분). 크기·형상·재료에 따라 조정 | [Prusa Research — How to improve your 3D print…](https://blog.prusa3d.com/how-to-improve-your-3d-prints-with-annealing_31088/) | 제조사 |
| 어닐링 — 치수 보정 절차(제조사 권장) | 정성적 절차. "정밀한 치수가 필요하면 1차 배치를 어닐링해 수축량을 측정한 뒤, 그만큼 확대 스케일링해 2차 배치를 출력하라." 30분이 경험칙이나 크기·형상·재료에 맞게 조정 | 모든 FDM 소재 | [Prusa Research — How to improve your 3D print…](https://blog.prusa3d.com/how-to-improve-your-3d-prints-with-annealing_31088/) | 제조사 |
| 어닐링 — 강도 및 치수변화 정량(논문) | PLA 인장강도 최대 +6.28% (0.2 mm / 90분 / 100 °C: 30.07 → 31.96 MPa), 탄성계수 +12.73% (1392.99 → 1570.38 MPa). PLA 치수변화(절대값): 폭 ΔW 평균 0.22 mm(최대 0.7), 두께 ΔT 평균 0.1 mm(최대 0.25), 길이 ΔL 평균 3.55 mm(최대 5.8). 비교: PETG 인장 +8.08%, PETGCF +14.89%(탄성계수 +21.13… | PLA / PETG / PETGCF, 인장시편(길이 165 mm 기준) | [An Experimental Study on the Impact of Layer …](https://pmc.ncbi.nlm.nih.gov/articles/PMC10342851/) | 논문 |
| 어닐링 — 치수 붕괴 사례(경고) | PETG를 레이어 0.1 mm / 90분 / 90 °C로 어닐링했을 때 길이 변화 22 mm 발생 — 165 mm 시편의 약 13.3%. 반면 탄소섬유 강화 PETGCF는 길이변화 평균 0.28 mm(최대 1 mm)로 훨씬 안정 | PETG / PETGCF. PLA는 같은 조건에서 최대 5.8 mm | [An Experimental Study on the Impact of Layer …](https://pmc.ncbi.nlm.nih.gov/articles/PMC10342851/) | 논문 |
| 도장 전처리 — 탈지 및 그릿 시퀀스 | 220 grit 알루미나 → 320 → 400 → 600 grit(프라이머 밀착용 최종 컨디셔닝). 탈지는 99% 이소프로필알코올. "화학 세정은 기계 마감 후 30분 이내에 수행"(대기 오염 방지). 밀착 기준 ASTM D3359 4B 이상, UV 안정성 1000시간 후 ΔE 2.0 미만, 열사이클 −40 °C~+80 °C | FDM 파트 전용 문서 | [Forge Labs — How to Get a Perfect Paint Finis…](https://forgelabs.com/blog/perfect-paint-finish-fdm-3d-printed-parts) | 뷰로 |
| 도장 전처리 — 프라이머 도막 두께(치수 영향) | 1K 프라이머: 코트당 도막 25–50 µm, 20 °C에서 건조 15–30분, 리코트 4–24시간, 갭 충전 능력 0.15 mm까지, 사용온도 −20~+80 °C. 2K 프라이머: 코트당 도막 75–150 µm, 레이어 라인 0.3 mm까지 완전 제거. 스프레이: 유체 노즐 1.4–1.8 mm, 공기압 15–25 PSI, 거리 6–8 in, 패턴 폭 8–10 in | FDM. 편측 도막이므로 대칭 조립부는 이 값의 2배가 간극에 반영됨 | [Forge Labs — How to Get a Perfect Paint Finis…](https://forgelabs.com/blog/perfect-paint-finish-fdm-3d-printed-parts) | 뷰로 |
| 도장 전처리 — 절차(제조사, FDM) | 120–220 grit(주요 결함) → 400–600 grit(정밀) → 1000 grit(고광택 시). 세정: 중성세제 수용액 + 이소프로필알코올(농도 미명시). 중성 회색 프라이머 2–3회 얇은 코트, 분사거리 10–12 in, 코트 간 건조 30–40분, 프라이머 코트 사이 1000 grit 경량 샌딩. 페인트 분사거리 10–12 in, 코트 간 5–10분. 클리어코트 층간 10–15분, 취급 전 하룻밤 경화 | FDM 프린트 도장 | [Raise3D — How to Paint 3D Prints: Materials, …](https://www.raise3d.com/blog/painting-3d-printed-parts/) | 제조사 |
| 도장 전처리 — 샌딩·퍼티·스프레이(제조사) | P100 grit로 거친 샌딩 및 날카로운 모서리 정리 → 베이스 도장 전 P400 grit로 최종 평활(건식 또는 습식). 퍼티/필러는 얇게 여러 번 반복 도포해 갭이 사라질 때까지, 그 후 모델 전면 도포. 스프레이: 약 20 cm(8–10 in), 약 15° 각도, 길고 부드러운 스트로크로 한쪽 끝에서 반대쪽까지 멈추지 않고 이동 | PLA 모델(헬멧·프롭 등). 모델당 재료비 약 16 USD, 숙련자 기준 8시간 이상 소요 | [Prusa Research — Postprocessing of 3D prints …](https://blog.prusa3d.com/postprocessing-of-3d-prints-step-by-step_29270/) | 제조사 |
| 도장 전처리 — 설계 단계 대책 | 정성적. 연마(abrasion: 샌딩, 미디어 블라스팅, 매스 피니싱, 베이퍼 스무딩)는 평활화와 동시에 도장용 표면을 준비함. 설계 시 이미지 텍스처링을 적용하면 빌드 라인·결함이 가려져 전면 샌딩 없이 가벼운 '러핑'만으로 도장 가능(비텍스처 파트는 전면 샌딩+도장 필요) | 산업용 FDM(ULTEM 9085 CG 등) | [Stratasys — Designing for Optimal FDM Surface…](https://www.stratasys.com/siteassets/industries-and-applications/3d-printing-applications/production-parts/ab_fdm_surfacefinish_0819a.pdf) | 제조사 |
| 방수 — 벽두께 / 페리미터 | "벽을 충분히 두껍게: 2–3 mm 또는 그 이상"(약 6 페리미터). 얇은 벽 모델은 최소 2–4 페리미터 / 0.9–1.8 mm | 개방형 용기(화병·컵) 기준 | [Prusa Research — Watertight 3D printing PT1: …](https://blog.prusa3d.com/watertight-3d-printing-pt1-vases-cups-and-other-open-models_48949/) | 제조사 |
| 방수 — 재료별 최소 페리미터 수 | ABS / ASA / CPE / PC / PP: 2 페리미터. TPEE: 3. PETG / PLA / PA: 4. HIPS / PVB: 5. 박벽 내수성 순위: 우수 = PP, CPE, PC, ASA, ABS / 불량 = HIPS, Nylon, PETG, PLA, PVB(유의하게 더 많이 누수) | 얇은 벽 모델 기준 실측 시험 | [Prusa Research — Watertight 3D printing PT1](https://blog.prusa3d.com/watertight-3d-printing-pt1-vases-cups-and-other-open-models_48949/) | 제조사 |
| 방수 — 슬라이서 설정 | 레이어 높이 0.15 mm에서 "상당히 좋은 방수성". 시험범위에서 최저 0.05 mm가 최상, 최고 0.3 mm가 최악. 유량(flow) 105–110%로 증가(정밀도·표면품질과 트레이드오프). 노즐 온도 표준 대비 5–10 °C 상향. 바닥 솔리드 레이어는 8 페리미터 조건에서 2–7층 모두 방수 달성. 참고 인필 15% 자이로이드 | Prusa 프린터 / PrusaSlicer | [Prusa Research — Watertight 3D printing PT1](https://blog.prusa3d.com/watertight-3d-printing-pt1-vases-cups-and-other-open-models_48949/) | 제조사 |
| 기밀 — 압력 조건 및 소재별 실측 | 수심 10 m(32 ft)마다 1 kg/cm²(14 psi) 증가 → 수심 20 m(65 ft)에서 벽이 2 kg/cm²(28 psi)를 견뎌야 함. 고압 용도는 4 페리미터 + 60% 인필부터 시작(100% 인필이 이상적이나 비용상 비현실적). 실측: PLA, PCCF, SLA는 후처리 없이 수심 20 m(66 ft)에서도 양호. 나사식 잠금 손전등 하우징은 수심 30 m에서 완벽. PETG는 이음부·접촉부로 빠르게 누수했… | 수중 실사용(다이빙) 조건 | [Prusa Research — Watertight 3D printing part …](https://blog.prusa3d.com/watertight-3d-printing-part-2_53638/) | 제조사 |
| 기밀 — 개스킷·실링 방식 | "3D 프린팅 개스킷은 작동하지 않는다 — 프린트한 어떤 개스킷도 물을 막지 못했다." 유연 필라멘트(Flexfill 98A/92A, FilaFlex 40)는 수심 10 m(33 ft)에서 압축되어 "사실상 무용". 성공: 실리콘 개스킷, O링, 실리콘 코킹을 몰드에 채운 것 — 하룻밤 내부 건조 유지. 최고 신뢰도는 O링(설계만 제대로 하면). 자석 스위치는 거의 100% 작동 | 밀폐 개폐형 방수 케이스 설계 | [Prusa Research — Watertight 3D printing part 2](https://blog.prusa3d.com/watertight-3d-printing-part-2_53638/) | 제조사 |
| 방수 — 코팅 옵션 | 정성적. 아크릴 래커: 여러 번 분사, 사용 편의성 좋으나 식품 안전 아님. 에폭시 수지: 식품등급 옵션 존재, 장갑·호흡보호 필요. 네일 폴리시: 구하기 쉬우나 도포가 비실용적 | 개방형 용기 내부 코팅 | [Prusa Research — Watertight 3D printing PT1](https://blog.prusa3d.com/watertight-3d-printing-pt1-vases-cups-and-other-open-models_48949/) | 제조사 |
| 방수 — 벽두께·설정(서비스뷰로 기준) | 벽두께 최소 1.2–1.6 mm, 페리미터 셸 3–5개. 압력용기·컨테이너는 100% 인필(그리드 또는 큐빅 패턴). 레이어 높이 0.1–0.2 mm. 유량 102–105%로 약간 과압출. 노즐온도: PETG 240–250 ℃, ABS 230–250 ℃, Nylon 250–260 ℃. ABS 아세톤 증기 평활 10–15분. 시험: 물 채워 하룻밤 방치, 침수·염료 시험 | FDM 전반 | [JLC3DP — Watertight 3D Printing: Tips for Lea…](https://jlc3dp.com/blog/make-watertight-prints) | 뷰로 |
| 방수 코팅 — 압력 시험 비교 | 1 bar(103 kPa, 수심 약 10 m 상당) 가압 수조 시험(Vevor 진공챔버 개조). 결과: 내부 에폭시 코팅과 2종의 내부 PU 코팅이 승자이며, 반복 가혹시험 후에는 에폭시가 가장 우수. PU 러버는 압력저항이 덜 필요하고 물리적 충격 저항이 중요할 때 유효. 개별 코팅 목록·벽두께·누수율 수치는 기사에 없음 | FDM 파트 내부 코팅. 개인 실험, 피어리뷰 아님 | [Hackaday — Testing Various Ways To Waterproof…](https://hackaday.com/2026/05/30/testing-various-ways-to-waterproof-fdm-printed-parts/) | ⚠️커뮤니티 |
| 내마모 — 출력 파라미터 최적화 | PLA: 마찰계수와 선형마모 최소화를 위한 최적 조합은 인필 50% + 레이어 0.15 mm. ABS: 인필 50% + 레이어 0.1 mm. 시험범위: 레이어 0.10 / 0.15 / 0.20 mm, 인필 50 / 75 / 100%. ABS 시편의 표면조도가 PLA 대비 최대 3배 높음(구체 Ra 수치는 원문 본문에 표기 없음) | PLA, ABS / FDM | [Optimization of 3D Printing Parameters for En…](https://pmc.ncbi.nlm.nih.gov/articles/PMC10459717/) | 논문 |
| 내마모 — PLA 마찰·마모 기준값 | PLA(Ingeo 4043D, 노즐 230 °C, 베드 60 °C, 레이어 0.2 mm, 인필 100%, 래스터 ±45°): 왕복마찰 0.5 Hz / 40 N / 100 m에서 마찰계수 0.65–0.70, 마모흔 폭 ≈1670 µm, 깊이 ≈125 µm. 1 Hz 조건에서는 폭 ≈1789 µm, 깊이 ≈165 µm. 유리섬유 10 wt% 첨가 시 미시효 기준 깊이 ≈85 µm(0.5 Hz)로 최저, 15 wt%는 ≈96 µm | FDM PLA / PLA+GF, 23±2 °C 시험 | [Effects of Pressurized Water Aging on Recipro…](https://pmc.ncbi.nlm.nih.gov/articles/PMC12899287/) | 논문 |
| 내마모 — 어닐링에 의한 표면 특성 향상 | 정성적(제조사 공식). 결정성 소재(PA, PET-CF, PPS 등) 어닐링의 이점으로 "결정화도 증가, 열응력 부분 완화, 강도·강성·내열성·내수성·내유(grease)성·내용제성 향상"을 명시. PLA·PLA-CF 계열은 "결정화도 증가, 열응력 부분 완화, 강도·강성·내열성 향상" | PLA는 내수·내유·내용제 향상 항목에 포함되지 않음(결정성 엔지니어링 소재군 전용) | [Bambu Lab Wiki — Annealing the Print (Benefit…](https://wiki.bambulab.com/en/filament-acc/acc/print-finish-adv) | 제조사 |
| 치수 안정성 — 흡습에 의한 팽창(축별) | 52% RH에서 44시간 조습(ASTM D638) 후 팽창률: 길이 L ≈ +0.5%, 폭 W ≈ +0.5%, 높이 H ≈ +1.5%(최대), 빔 두께 t ≈ +1.0%. 정상상태 흡습 질량 증가 2.37% | Markforged Onyx(단섬유 탄소강화 나일론), Onyx ESD/FR, Nylon White. PLA가 아님 — PLA에 그대로 적용 불가 | [Effects of Coefficient of Thermal Expansion a…](https://pmc.ncbi.nlm.nih.gov/articles/PMC8587952/) | 논문 |
| 치수 안정성 — 열팽창계수(CTE) 이방성 | Onyx (25–150 °C): XY 배향 0° 인필(유동방향) 2.2 × 10⁻⁵ /°C, ±45° 인필 3.6 × 10⁻⁵, 90° 인필(횡방향) 9.5 × 10⁻⁵, ZX 배향 0° 인필 24.8 × 10⁻⁵. Nylon White(무보강) 11.4–17.5 × 10⁻⁵(등방적). Onyx FR 2.4–17.2 × 10⁻⁵, Onyx ESD 4.6–18.5 × 10⁻⁵. 이론 수축: 50 mm 큐브가 챔버 약 35 °C… | 섬유강화 FDM. 무보강 나일론은 등방에 가까움. 대형 평판(227 × 128 × 11 mm)은 최대 약 1 mm 휨, 연속 탄소섬유 보강 시 코너 편차 약 3배 감소 | [Effects of CTE and Moisture Absorption on the…](https://pmc.ncbi.nlm.nih.gov/articles/PMC8587952/) | 논문 |
| 치수 안정성 — 가압수 흡수 거동(PLA) | 10 bar 정수압, 0 / 7 / 14 / 21 / 28일 침지. 포화질량 M∞: 순수 PLA 0.0845 g, PLA+10 wt% GF 0.1625 g, PLA+15 wt% GF 0.2950 g. 확산계수 D: 4.31 × 10⁻¹², 4.38 × 10⁻¹², 4.52 × 10⁻¹² m²/s. DSC상 Tg와 Tm은 시효로 유의하게 변하지 않고, 냉결정화온도 Tcc만 소폭 상승. 마모흔 폭 변동의 76.02%가 침지시간으… | FDM PLA, 레이어 0.2 mm, 100% 인필, 래스터 ±45° | [Effects of Pressurized Water Aging on Recipro…](https://pmc.ncbi.nlm.nih.gov/articles/PMC12899287/) | 논문 |
| 치수 안정성 — 물리적 시효(상온 경시변화) | 출력 직후부터 상온에서 물리적 시효 진행. 시효시간 1.25 / 2.5 / 5 / 10 / 20시간에서 3점 굽힘 크리프 측정 결과, 지연시간 τ가 1.09 × 10⁵ → 1.40 → 2.38 → 4.19 → 7.58 × 10⁵ s로 증가하고, 시효 시프트율 μ = 0.72(Kohlrausch 지수 m = 0.35). 즉 시간이 갈수록 강성이 증가하고 크리프가 느려짐. 시험조건 20 °C, 30–50% RH, 하중 10 N,… | BASF Ultrafuse PLA(Tg = 61 °C), 노즐 215 °C, 베드 30 °C, 레이어 0.2 mm, 속도 60 mm/s, 셸 1, 인필 100%, 압출배수 102%, ISO 178… | [Fischbach & Weinberg — Effect of physical agi…](https://arxiv.org/pdf/2302.11240) | 논문 |
| 치수 안정성 — 사용온도 한계(제조사) | "일반적인 3D 프린팅 소재는 비교적 낮은 온도(70 °C, 158 °F)에서 형상·치수 변화를 보인다. 작동온도가 80 °C(176 °F)에 이를 수 있는 기계에 프린트 부품을 쓰면 시간이 지나며 일부 변형이 발생한다." 미처리 PLA는 60 °C(140 °F)에서 이미 연화 | PLA / PETG / ASA / ABS. PLA의 유리전이–용융 구간은 65–170 °C | [Prusa Research — How to improve your 3D print…](https://blog.prusa3d.com/how-to-improve-your-3d-prints-with-annealing_31088/) | 제조사 |
| PLA 소재 기본값(후처리 관련) | 노즐 첫 레이어 215 °C, 이후 210 °C, 베드 60 °C. 용융점 약 175 °C. 60 °C 초과에서 물러지고 변형. 용해 가능한 용제로 클로로포름, 뜨거운 벤젠, 테트라하이드로퓨란(THF) 명시. 아세톤은 일부 PLA 필라멘트를 부분적으로 녹여 접착에 사용 가능 | Prusament PLA 기준 | [Prusa Knowledge Base — PLA](https://help.prusa3d.com/article/pla_2062) | 제조사 |

<details><summary><strong>출처가 밝힌 물리적 이유</strong> (37건)</summary>

- **표면 조도 Ra — FDM 무처리(as-printed)** — 출처는 형상(geometry)과 배향(orientation)에 의존한다고만 밝힘. 물리적 기구 설명 없음  <sub>[Xometry — Manufacturing Standards (FDM 섹션)](https://www.xometry.com/manufacturing-standards/)</sub>
- **표면 조도 Ra — 레이어 높이별 (PLA, 곡면 외부)** — 출처 서술: 레이어 높이가 조도에 가장 영향력 큰 인자이며, 최소 조도는 '낮은 레이어 높이 + 작은 노즐경 + 낮은 온도' 조합에서 나온다  <sub>[Analysis of AM Parameters on Surface Roughnes…](https://pmc.ncbi.nlm.nih.gov/articles/PMC8309545/)</sub>
- **표면 조도 Ra — 레이어 높이별 (PLA, 0° 적층각)** — 출처 서술: "The greater of layer height has the rougher of the surface" — 레이어가 클수록 표면이 거칠고, 출력시간은 조도와 반비례  <sub>[The effect of layer height on the surface rou…](https://iopscience.iop.org/article/10.1088/1757-899X/1034/1/012096)</sub>
- **표면 조도 Ra — 출력 배향(경사각)별** — 출처 서술: 배향이 커질수록 계단효과(stair-stepping)가 뚜렷해지고, 85°에서는 인접 피크 사이에 넓은 평탄부(plateau)와 간극이 생겨 오히려 조도값이 낮아진다  <sub>[Influence of Print Orientation on Surface Rou…](https://pmc.ncbi.nlm.nih.gov/articles/PMC6926983/)</sub>
- **표면 마감 — 배향 설계 원칙** — 출처 서술: 수평(플랫) 배향은 곡률이 있는 형상에서 극단적인 계단형 레이어 라인을 만든다  <sub>[Stratasys — Application Brief: Designing for …](https://www.stratasys.com/siteassets/industries-and-applications/3d-printing-applications/production-parts/ab_fdm_surfacefinish_0819a.pdf)</sub>
- **샌딩 — 시작 그릿(레이어 높이 기준)** — 출처 서술: 처음부터 끝까지 습식 샌딩을 권장 — 마찰과 열 축적이 파트를 손상시키는 것을 막고 사포를 깨끗하게 유지하기 위함. 그릿 단계 사이에는 칫솔+비눗물, 택클로스로 분진 '케이킹' 방지  <sub>[Protolabs Network (구 Hubs) — Post processing …](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/)</sub>
- **샌딩 — 그릿 단계별 역할** — 출처 서술: PLA는 유리전이온도가 낮아 열에 취약("notoriously susceptible to heat")  <sub>[Protolabs Network — Sanding 3D prints: Techni…](https://www.hubs.com/knowledge-base/how-to-get-smooth-3d-prints/)</sub>
- **폴리싱(연마광택)** — 출처 서술: 용제를 쓰지 않으므로 뒤틀림·공차 변화가 없다  <sub>[Protolabs Network — Post processing for FDM p…](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/)</sub>
- **아세톤 대체품 — PLA용 용제** — 출처 서술: 평활 공정이 프린트 외곽 셸을 '녹여 없애기' 때문에 공차에 큰 영향을 준다(베이퍼), 딥핑은 매우 공격적이라 공차 유지 불가  <sub>[Protolabs Network — Post processing for FDM p…](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/)</sub>
- **화학(용제) 평활 — PLA 조도 감소 정량** — 출처 서술: 용제 흡수로 표면 재료가 점성/반유동 상태가 되고, 표면장력과 중력의 작용으로 표면 요철이 줄어든다  <sub>[Impact of Chemical Post-Processing in FDM on …](https://pmc.ncbi.nlm.nih.gov/articles/PMC6473746)</sub>
- **프라이머 — 도포 조건** — 출처 서술: 모형용 에어로졸 프라이머는 균일 도포되고 충분히 얇아 프린트 디테일을 가리지 않는다  <sub>[Protolabs Network — Post processing for FDM p…](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/)</sub>
- **도장 — 코트 수 및 공차 영향** — 출처 서술: 페인트·프라이머가 부피를 추가함  <sub>[Protolabs Network — Post processing for FDM p…](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/)</sub>
- **에폭시·필러 갭 메움** — 출처 서술: 오토바디 필러는 주변 플라스틱을 약화시키지 않으며, 필러로 접합·충전한 부위가 원래 플라스틱보다 오히려 강해지는 경향이 있다. 샌딩 전에 갭을 먼저 메우면 총 평활 시간이 크게 줄어든다  <sub>[Protolabs Network — Post processing for FDM p…](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/)</sub>
- **에폭시 코팅 — 공차 영향(제조사 주장)** — 출처 서술: 코팅층이 매우 얇기 때문  <sub>[Protolabs Network — Post processing for FDM p…](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/)</sub>
- **금속 도금(전기도금)** — 출처 서술: 도금 전 표면이 최대한 매끄러워야 함 — 불규칙성과 레이어 라인이 도금 후 오히려 강조되기 때문. 도금 직전 피부 유분 접촉 최소화(장갑) 필요  <sub>[Protolabs Network — Post processing for FDM p…](https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/)</sub>
- **어닐링 — PLA 권장 조건 (제조사 공식표)** — 출처 서술: 어닐링은 열응력을 일부 완화하고 결정성 소재의 결정화도를 올려 강도·내열·내수성 등을 향상시킴. 다만 최적 온도는 브랜드·프린트마다 다름  <sub>[Bambu Lab Wiki — Work After Printing Finished…](https://wiki.bambulab.com/en/filament-acc/acc/print-finish-adv)</sub>
- **어닐링 — 부작용 및 완화(제조사 공식)** — 출처 서술: 변형·휨을 줄이면서 어닐링 효과를 확보하기 위해 단계적 승온을 권장  <sub>[Bambu Lab Wiki — Annealing the Print](https://wiki.bambulab.com/en/filament-acc/acc/print-finish-adv)</sub>
- **어닐링 — 치수변화 방향성(제조사 실험)** — 출처 서술: 온도가 높을수록 개별 레이어가 더 융합되어 강도가 올라가지만, 동시에 재료가 수축·휘고 어느 지점에서는 물러져 붕괴한다. 치수 안정성 유지를 위해 100% 인필이 중요하다고 명시  <sub>[Prusa Research — How to improve your 3D print…](https://blog.prusa3d.com/how-to-improve-your-3d-prints-with-annealing_31088/)</sub>
- **어닐링 — PLA 강도·내열 vs 형상 트레이드오프** — 출처 서술: 어닐링은 단순 형상에서 기계적 내구성·인장강도를 올리는 데 유효하며, 복잡하고 디테일한 프린트에는 부적합  <sub>[Prusa Research — How to improve your 3D print…](https://blog.prusa3d.com/how-to-improve-your-3d-prints-with-annealing_31088/)</sub>
- **어닐링 — 치수 보정 절차(제조사 권장)** — 출처 서술: 베드온도·주변온도·팬속도·어닐링 배향까지 수축률에 영향을 주므로 PLA에 대한 단일 보정값은 존재하지 않는다  <sub>[Prusa Research — How to improve your 3D print…](https://blog.prusa3d.com/how-to-improve-your-3d-prints-with-annealing_31088/)</sub>
- **어닐링 — 강도 및 치수변화 정량(논문)** — 출처 서술: 레이어 높이가 인장강도에 가장 큰 영향을 주며, 낮은 레이어 높이 + 높은 어닐링 온도가 분자결합 개선에 기여  <sub>[An Experimental Study on the Impact of Layer …](https://pmc.ncbi.nlm.nih.gov/articles/PMC10342851/)</sub>
- **도장 전처리 — 탈지 및 그릿 시퀀스** — 출처 서술: 화학 표면처리는 제조 잔류물·지문 유분·폴리머 가공조제를 제거해 밀착 성능 저하를 막는다  <sub>[Forge Labs — How to Get a Perfect Paint Finis…](https://forgelabs.com/blog/perfect-paint-finish-fdm-3d-printed-parts)</sub>
- **도장 전처리 — 프라이머 도막 두께(치수 영향)** — 출처 서술: 필러(하이빌드) 프라이머는 두꺼운 샌딩 가능 도막으로 샌딩 후 남은 미세 골을 메운다  <sub>[Forge Labs — How to Get a Perfect Paint Finis…](https://forgelabs.com/blog/perfect-paint-finish-fdm-3d-printed-parts)</sub>
- **도장 전처리 — 샌딩·퍼티·스프레이(제조사)** — 출처 서술: 한 지점에 오래 머물면 페인트 방울이 축적되므로 이를 피하기 위함. PLA는 빨리 뜨거워져 표면 품질이 쉽게 나빠지므로 습식 샌딩 권장  <sub>[Prusa Research — Postprocessing of 3D prints …](https://blog.prusa3d.com/postprocessing-of-3d-prints-step-by-step_29270/)</sub>
- **도장 전처리 — 설계 단계 대책** — 출처 서술: 이미지 텍스처링이 빌드 라인과 불완전성을 가려 전체적으로 더 균일한 외관을 만든다. 6 ft² 이상 대형 파트에서 특히 결정적  <sub>[Stratasys — Designing for Optimal FDM Surface…](https://www.stratasys.com/siteassets/industries-and-applications/3d-printing-applications/production-parts/ab_fdm_surfacefinish_0819a.pdf)</sub>
- **방수 — 벽두께 / 페리미터** — 출처 서술: 가능한 한 치밀한(dense) 모델을 만들기 위함  <sub>[Prusa Research — Watertight 3D printing PT1: …](https://blog.prusa3d.com/watertight-3d-printing-pt1-vases-cups-and-other-open-models_48949/)</sub>
- **방수 — 슬라이서 설정** — 출처 서술: 유량 증가는 박벽 모델에서 재료를 더 조밀하게 퇴적시켜 보상하기 위함. 온도 상향은 층간 결합(layer-to-layer connection)을 개선해 가능한 한 치밀한 모델을 만들기 위함  <sub>[Prusa Research — Watertight 3D printing PT1](https://blog.prusa3d.com/watertight-3d-printing-pt1-vases-cups-and-other-open-models_48949/)</sub>
- **기밀 — 압력 조건 및 소재별 실측** — 출처 서술: 최적의 방수 모델은 속이 빈 둥근 용기 형태  <sub>[Prusa Research — Watertight 3D printing part …](https://blog.prusa3d.com/watertight-3d-printing-part-2_53638/)</sub>
- **기밀 — 개스킷·실링 방식** — 출처 서술: 유연 소재는 수압으로 압축되기 때문  <sub>[Prusa Research — Watertight 3D printing part 2](https://blog.prusa3d.com/watertight-3d-printing-part-2_53638/)</sub>
- **방수 — 벽두께·설정(서비스뷰로 기준)** — 출처 서술: 낮은 인필은 내부 공극이 누수 경로가 됨; 낮은 레이어 높이는 층 융합을 촉진해 미세 간극을 닫음; 높은 온도는 층간 용융 접착을 강화; 아세톤 증기는 표면을 약간 녹여 미세 간극을 메움  <sub>[JLC3DP — Watertight 3D Printing: Tips for Lea…](https://jlc3dp.com/blog/make-watertight-prints)</sub>
- **내마모 — 출력 파라미터 최적화** — 출처 서술: 낮은 인필로도 허용 가능한 트라이볼로지 성능을 유지하면서 재료 소비를 줄일 수 있다  <sub>[Optimization of 3D Printing Parameters for En…](https://pmc.ncbi.nlm.nih.gov/articles/PMC10459717/)</sub>
- **내마모 — PLA 마찰·마모 기준값** — 출처 서술: 시효에 따라 손상이 체적 지배에서 계면 지배로 전이한다(fiber–matrix 계면 열화로 보강 효율 저하)  <sub>[Effects of Pressurized Water Aging on Recipro…](https://pmc.ncbi.nlm.nih.gov/articles/PMC12899287/)</sub>
- **내마모 — 어닐링에 의한 표면 특성 향상** — 출처 서술: 결정화도 증가와 결정구조 개선  <sub>[Bambu Lab Wiki — Annealing the Print (Benefit…](https://wiki.bambulab.com/en/filament-acc/acc/print-finish-adv)</sub>
- **치수 안정성 — 흡습에 의한 팽창(축별)** — 출처 서술: 불연속 탄소섬유가 모든 프린트 셸에서 W·L 방향으로 정렬되어 있어 높이(H) 방향은 보강이 거의 없고, 따라서 높이 방향 팽창이 가장 크다  <sub>[Effects of Coefficient of Thermal Expansion a…](https://pmc.ncbi.nlm.nih.gov/articles/PMC8587952/)</sub>
- **치수 안정성 — 열팽창계수(CTE) 이방성** — 출처 서술: 탄소섬유의 종방향 CTE는 0에 가깝거나 음수이고 횡방향은 양수이며, 압출 중 섬유가 프린트 경로를 따라 우선 정렬되기 때문에 CTE 이방성이 발생  <sub>[Effects of CTE and Moisture Absorption on the…](https://pmc.ncbi.nlm.nih.gov/articles/PMC8587952/)</sub>
- **치수 안정성 — 가압수 흡수 거동(PLA)** — 출처 서술: 유리섬유의 실란올기(Si-OH)와 극성 산화물이 극성 사이트를 늘려 물 보유 능력을 높인다. 매트릭스는 가수분해 열화로 사슬 말단이 증가해 분자량이 감소한다  <sub>[Effects of Pressurized Water Aging on Recipro…](https://pmc.ncbi.nlm.nih.gov/articles/PMC12899287/)</sub>
- **치수 안정성 — 물리적 시효(상온 경시변화)** — 출처 서술: Tg 이하로 급냉된 폴리머는 실제 자유체적이 평형 자유체적보다 크며, 남은 분자 이동도로 서서히 평형에 접근한다. 그 결과 밀도와 항복응력은 증가하고 충격강도는 감소한다. FDM에서는 압출 중 급냉 열이력 때문에 이 현상이 발생  <sub>[Fischbach & Weinberg — Effect of physical agi…](https://arxiv.org/pdf/2302.11240)</sub>

</details>

### ⚠️ 6-X. 사출성형 규칙 — FDM에 해당 없음

아래는 **사출성형 기준**입니다. FDM에는 적용되지 않거나 다르게 적용됩니다.
특히 **리브 두께 = 벽의 50–60 %** 규칙은 **싱크마크 방지**용이고, FDM은 층별 적층이라 싱크마크가 없습니다.

| 항목 | 값 | 조건 | 출처 | 등급 |
|---|---|---|---|---|
| 에폭시 코팅 — XTC-3D 사양 | 혼합비 부피 2A:1B / 중량 100A:42B. 포트라이프(질량) 10분, 평판 트레이(질량 저감) 15분, 박막 작업시간 20분, tacky recoat 90분, tack free 2시간, 박층 완전경화 3.5시간, 100 g 질량 경화 2시간. 혼합점도 350 cps, 비중 1.09 g/cc, Shore D 80(7일 후). 도포량: 혼합물 1 oz… | PLA, ABS, PetG, 분말 프린트 등 경질 매체. 다공성 파트는 아세톤/변성알코올로 희석 가능(200A+100B+25 용제 → 12시간 경화, +50 용… | [Smooth-On — XTC-3D Technical Bulletin (091724…](https://www.smooth-on.com/tb/files/XTC3D_TB.pdf) | [사출] 제조사 |
| 베이퍼 스무딩 — 조도·물성 변화 (주의: FDM 아님) | Ra 250+ μin → 64–100 μin. 물성(PA11 Black, XY): 파단신율 30±7% → 120±80%(약 3배 증가), 인장강도 52±4 MPa → 51±4 MPa(사실상 불변), 탄성률 1800±200 MPa → 1700±200 MPa. "PM-T2/SPI-D2 사출성형 부품에 근접한 표면조도"라고 비교 | 대상 소재는 PA11 Black / PA850 (분말베드융착 계열). FDM 소재가 아니므로 FDM 규칙으로 전용하지 말 것. SPI 등급은 사출 금형 연마 규격 | [Protolabs — Improve Printed Part Surface Fini…](https://www.protolabs.com/resources/design-tips/why-you-should-use-vapor-smoothing-on-3d-printed-parts/) | [사출] 뷰로 |
| 베이퍼 스무딩 — 조도 사양 (주의: FDM 아님) | 250 μin Ra 초과 → 125 μin Ra 미만, 최저 40 μin Ra(개선률 800–1000%로 표기). 처리 챔버 600 × 400 × 400 mm. 최소 벽/피처 두께 0.040 in(1 mm) 이상. MRSA 99.88%, E. coli 99.78% 감소. 리드타임 +1–5 영업일 | 적용 소재: SLS/HP MJF의 Nylon 12, Nylon 11, TPU 88A, PP 등. FDM 소재 목록 없음 | [Xometry — Vapor Smoothing (3D Printing Finish…](https://www.xometry.com/capabilities/vapor-smoothing/) | [사출] 뷰로 |
| 도장 전처리 — 샌딩·프라이머·도장 절차(제조사) | 220 또는 320 grit로 전면 샌딩 → 400 또는 600 grit. 프라이머 스프레이 거리 6–8 in, 2코트(1차는 검사용 얇은 베이스, 2차가 최종). 리워크는 600 grit 초과 사포. 언더코트 2–4층으로 균일 도막, 코트 간 20–30분 건조. 톱코트 1–2 라이트 코트, 클리어코트 1–2 얇은 층(약 6 in 거리). 취급 전 최소 … | 주로 SLA 대상 문서이나 FDM(PLA/ABS) 항목을 별도 언급 | [Formlabs — How to Prime and Paint 3D Printed …](https://formlabs.com/blog/how-to-prime-and-paint-3d-prints/) | [사출] 제조사 |
| 표면 마감 등급 SPI 비교 (사출 규격 주의) | Protolabs는 베이퍼 스무딩 결과를 "PM-T2/SPI-D2 사출성형 부품에 근접한 표면조도"로 비교 서술. SPI(구 SPE/SPI) 마감 등급 자체는 사출 금형 연마 표준이며 FDM 설계 규칙이 아니다. 또한 해당 데이터는 PA11(분말베드) 대상 | FDM 도면·검사 기준에 SPI 등급을 그대로 지정하지 말 것 | [Protolabs — Improve Printed Part Surface Fini…](https://www.protolabs.com/resources/design-tips/why-you-should-use-vapor-smoothing-on-3d-printed-parts/) | [사출] 뷰로 |

### 6-C. 출처 간 충돌 (13건)

**PLA 어닐링 온도**

> Bambu Lab 공식표: 50–60 °C / 6–12 h (https://wiki.bambulab.com/en/filament-acc/acc/print-finish-adv) ↔ Prusa 실험: PLA는 90 °C 이상에서 인장강도·HDT가 최고이나 70 °C 초과에서 심한 휨, 70 °C에서 이미 유의한 치수변화 (https://blog.prusa3d.com/how-to-improve-your-3d-prints-with-annealing_31088/) ↔ PMC10342851: 60–100 °C / 30–90분 시험, PLA 최대 강도는 100 °C / 90분 (https://pmc.ncbi.nlm.nih.gov/articles/PMC10342851/). Bambu는 형상 유지 우선, Prusa·논문은 물성 향상 우선으로 온도대가 30–50 °C 어긋난다

**어닐링 유지 시간**

> Bambu Lab 공식: PLA 6–12시간 ↔ Prusa: 시험·실사용 모두 30분(대형 부품 45분)을 기준으로 사용 ↔ PMC10342851: 30 / 60 / 90분. 한 자릿수 배 차이

**방수 벽두께 / 페리미터**

> Prusa: 2–3 mm 이상(약 6 페리미터), 박벽 최소 2–4 페리미터 / 0.9–1.8 mm, PLA는 최소 4 페리미터 (https://blog.prusa3d.com/watertight-3d-printing-pt1-vases-cups-and-other-open-models_48949/) ↔ JLC3DP: 최소 1.2–1.6 mm, 3–5 페리미터 (https://jlc3dp.com/blog/make-watertight-prints)

**방수용 유량(flow) 설정**

> Prusa: 105–110% (https://blog.prusa3d.com/watertight-3d-printing-pt1-vases-cups-and-other-open-models_48949/) ↔ JLC3DP: 102–105% (https://jlc3dp.com/blog/make-watertight-prints)

**방수용 레이어 높이**

> Prusa: 0.15 mm에서 양호, 시험범위 중 0.05 mm 최상 / 0.3 mm 최악 (https://blog.prusa3d.com/watertight-3d-printing-pt1-vases-cups-and-other-open-models_48949/) ↔ JLC3DP: 0.1–0.2 mm 권장 (https://jlc3dp.com/blog/make-watertight-prints)

**방수용 인필**

> Prusa part 2: 고압용 4 페리미터 + 60% 인필부터 시작(100%는 비용상 비현실적) (https://blog.prusa3d.com/watertight-3d-printing-part-2_53638/) ↔ JLC3DP: 압력용기·컨테이너는 100% 인필 (https://jlc3dp.com/blog/make-watertight-prints)

**에폭시 코팅의 치수/공차 영향**

> Protolabs Network: "매우 얇은 에폭시 층은 프린트 공차에 그리 큰 영향을 주지 않는다"(수치 없음) (https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/) ↔ Smooth-On XTC-3D TB: 층당 권장 두께가 1/64 in(0.039 cm ≈ 0.39 mm) 미만이며 도포량 계산 기준도 1/64 in — 편측 최대 약 0.4 mm면 공차 영향이 결코 작지 않음 (https://www.smooth-on.com/tb/files/XTC3D_TB.pdf)

**샌딩 시작 그릿**

> Protolabs Network(FDM 후처리): 레이어 ≤200 µm → 150 grit, ≥300 µm → 100 grit 시작 (https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/) ↔ Protolabs Network(샌딩 전용 문서): 100–220 grit (https://www.hubs.com/knowledge-base/how-to-get-smooth-3d-prints/) ↔ Formlabs: 220 또는 320 (https://formlabs.com/blog/how-to-prime-and-paint-3d-prints/) ↔ Forge Labs: 220 (https://forgelabs.com/blog/perfect-paint-finish-fdm-3d-printed-parts) ↔ Prusa: P100 (https://blog.prusa3d.com/postprocessing-of-3d-prints-step-by-step_29270/) ↔ Raise3D: 120–220 (https://www.raise3d.com/blog/painting-3d-printed-parts/)

**프라이머 분사 거리**

> Protolabs Network: 15–20 cm ↔ Formlabs / Forge Labs: 6–8 in(≈15–20 cm) ↔ Prusa: 약 20 cm(8–10 in), 약 15° 각도 ↔ Raise3D: 10–12 in(≈25–30 cm)

**프라이머 코트 수**

> Protolabs Network: 2코트 ↔ Formlabs: 2코트 ↔ Raise3D: 2–3코트 얇게 ↔ Forge Labs: 코트 수 대신 도막 두께로 규정(1K 25–50 µm/코트, 2K 75–150 µm/코트)

**PLA 화학평활 — 에틸아세테이트의 조도 감소율**

> PMC6473746(원문 확인): 에틸아세테이트 침지 30/60 s에서 Ra 개선 35%, 클로로포름 97% / DCM 94% / THF 80% (https://pmc.ncbi.nlm.nih.gov/articles/PMC6473746) ↔ Springer Prog. Addit. Manuf. 10.1007/s40964-021-00213-2: 에틸아세테이트 '증기' 처리로 약 90% 조도 감소 주장 — 다만 원문이 페이월로 열리지 않아 검색 스니펫 수준에서만 확인됨, 값 미확정 (https://link.springer.com/article/10.1007/s40964-021-00213-2). 침지 vs 증기라는 방식 차이일 가능성이 있으나 출처로 확정 불가

**베이퍼 스무딩 후 도달 조도 (둘 다 FDM 아님)**

> Protolabs: 250+ μin Ra → 64–100 μin Ra (PA11 Black) (https://www.protolabs.com/resources/design-tips/why-you-should-use-vapor-smoothing-on-3d-printed-parts/) ↔ Xometry: >250 μin Ra → 125 μin 미만, 최저 40 μin (SLS/MJF 나일론 계열) (https://www.xometry.com/capabilities/vapor-smoothing/)

**FDM as-printed 표면조도 Ra**

> Xometry US 제조표준(원문 확인): 250–900 μin Ra (≈6.4–22.9 µm) (https://www.xometry.com/manufacturing-standards/) ↔ Xometry Europe 제조표준: 150–400 μin RA 주장이 검색결과에 나오나 페이지가 HTTP 403으로 열리지 않아 확인 실패 — 값 미확정 (https://xometry.eu/en/manufacturing-standards/)

---

## 7. 확보 실패 · 공백

조사 에이전트가 **찾지 못했다고 명시한** 항목입니다. 이게 가장 중요한 정보일 수 있습니다 —
**흔히 인용되는 규칙 중 상당수가 FDM 1차 출처가 없습니다.**

### 치수 · 공차 · 끼워맞춤

- 구멍 지름별 보정량 테이블을 제시한 제조사 공식 출처를 찾지 못함. 확인된 정량값은 Oakland University(대학)의 일괄 +0.2 mm 뿐이고, 제조사들은 '미세하게 작게 나온다(fractionally undersized)' 는 정성적 서술 + 후가공 드릴/리밍 권고에 그침. 구멍 지름이 커질수록 보정량이 어떻게 변하는지 정량화한 1차 출처 없음
> ✅ **이후 1차 출처 확보·채택**(2026-08): Zhu 2017 레이어높이 회귀 Δ = 0.1067 + 1.2·h (R² 0.9908) 가 `calc.hole_size()` 에 들어갔다 — 레이어 0.2 에서 Δ 0.347 mm 로 '일괄 +0.2' 보다 73 % 크다. 일괄값을 쓰면 구멍이 계통적으로 작게 나온다.
- Bambu Lab 공식 위키(XY hole/contour compensation, wall generator) 원문을 열지 못함 — WebFetch 가 HTTP 402 Payment Required 를 반복 반환. Bambu Lab 관련 수치는 모두 검색 스니펫 수준이라 확정 불가
- UltiMaker 공식 'Design for FFF 3D printing' 페이지가 HTTP 403 Forbidden 으로 접근 불가. UltiMaker 의 최소 벽두께·클리어런스 공식 수치를 1차 확인하지 못함
- Prusa 는 DFM/설계 규칙 문서(공차·클리어런스·최소 피처 표)를 공식 발행하지 않는 것으로 보임. help.prusa3d.com 에서 확인 가능한 것은 슬라이서 파라미터 문서(elephant foot compensation 등)뿐이며, 흔히 인용되는 Prusa 클리어런스 수치(0.1/0.2/0.3 mm)는 모두 Prusa 포럼 사용자 게시물 출처라 제조사 공식이 아님
- 직접 태핑 시 '최소 나사 피치' 를 규정한 출처가 없음. 제조사들은 피치 대신 최소 나사 직경(1.6 mm / 3.81 mm / M5)으로 규정한다. '레이어 높이 대비 피치 몇 배 이상' 같은 물리 근거를 밝힌 1차 출처를 찾지 못함
- 열삽입 인서트의 나사 규격별(M2/M3/M4/M5/M6) 구체적 홀 지름 표를 제조사 공식 출처에서 확보하지 못함. 확인된 것은 비율 규칙(Hydra Research: 인서트 OD 의 98%)과 보스 벽 두께(Stratasys Direct: 인서트 OD 로부터 최소 2.03 mm)뿐이며, 규격별 mm 표는 인서트 판매처·블로그 등 검증 안 된 출처에만 존재
- ISO/ASTM 계열 규격에서 FDM 부품의 일반 치수공차 등급표를 찾지 못함. ISO/ASTM 52902 는 '시험편(test artefact)을 이용한 기하 성능 평가' 규격이지 공차 등급표가 아님. ISO 2768 에 상당하는 AM 전용 일반공차 규격은 확인되지 않았고, AON3D 는 오히려 ISO 286 이 FDM 에 무의미하다고 명시
- 피어리뷰 논문 원문 확보 실패 — MDPI 'Accuracy of FDM PLA Polymer 3D Printing Technology Based on Tolerance Fields'(ISO 286 IT 등급 기반 PLA 정확도 연구)가 HTTP 403 으로 차단되어 IT 등급 수치를 1차 확인하지 못함. 따라서 논문 근거 수치는 이번 결과에 포함하지 않음
- '헐거운/중간/억지' 3단계 끼워맞춤을 명시적 등급으로 정의한 제조사 공식 출처는 Markforged 1곳뿐. 나머지는 2단계(타이트/헐거움)이거나 용도별(정적/운동) 구분이라 3등급 체계로 정렬되지 않음
- 지지벽 vs 비지지벽을 서로 다른 수치로 구분한 1차 출처를 찾지 못함. 이 구분을 명시한 3개 출처(Protolabs Network, Formlabs, Forge Labs)는 모두 두 값을 동일하게 제시한다. 널리 인용되는 '비지지벽 = 노즐 3배' 규칙의 1차 근거 미확인
- 재료별(PLA/PETG/ABS/TPU) 공차 차이를 정량화한 자료가 부족. Forge Labs 의 TPU 92A(±0.3%, 최소 ±0.15 mm) 한 건만 확보했고, Stratasys 의 재료별 공차 PDF 는 showpad 링크 뒤에 있어 접근하지 못함
- 최소 슬롯 폭에 대해 '융착 방지' 기준과 '서포트 제거' 기준이 혼재하는데, 두 기준을 함께 정리해 제시한 출처가 없어 설계자가 어느 쪽을 적용해야 하는지 판단 근거가 부족
- PLA 특화 수치가 없음. 확보한 제조사 공식 가이드는 대부분 ABS/ASA/PC/ULTEM(Stratasys), Onyx/복합재(Markforged), 고온 소재(AON3D) 기준이다. PLA 의 낮은 수축률을 반영한 공차·클리어런스 권장값을 1차 출처에서 찾지 못했으므로, 위 수치를 PLA 에 그대로 적용할 때는 별도 검증이 필요

### 형상 설계

- 규격(ISO/ASTM 52910:2018 Additive manufacturing — Design)은 AM 설계 요구사항·지침을 다루지만 오버행 각도·벽두께·반경 같은 공정/재료별 정량값은 명시적으로 다루지 않는다. iso.org 페이지(https://www.iso.org/standard/67289.html)가 HTTP 403 으로 차단되어 원문 스코프 문장을 직접 확인하지 못했다. 형상 설계 수치의 규격 근거는 사실상 없음.
- '냉각 강화 시 몇 도까지'에 대한 피어리뷰 실측값을 원문으로 확인하지 못했다. Macromolecular Symposia 2026 (doi:10.1002/masy.70376) 은 HTTP 402 페이월, Nature Sci Rep s41598-024-67200-9 은 인증 리다이렉트로 차단. 현재 냉각 조건별 오버행 각도의 정량 근거는 제조사 주장(Prusa 75°, Hydra 70°, Snapmaker 60°+)뿐이며 시험 조건·판정 기준이 공개되지 않았다.
- 티어드롭 꼭지각을 '45°' 로 정량 정의한 제조사·서비스뷰로 공식 문서를 찾지 못했다. 45° 라는 값은 오버행 45° 규칙에서 유도된 관행으로 보이며, 원문에서 명시적으로 '티어드롭 꼭지각 = 45°' 라고 쓴 1·2순위 출처가 없다.
- 브리징 최대 스팬을 '재료별·냉각 팬 속도별'로 정량 제시한 출처가 없다. 5/10/20 mm 값 모두 조건 명시가 없으며, 유일한 조건부 수치(UltiMaker Tough PLA 25 mm)는 원문 403 으로 미검증이다.
- 워핑 방지 모서리 라운딩 반경의 정량값은 Hydra Research 의 R > 4 mm 단 1건뿐이다. 파트 크기·재료(ABS/ASA vs PLA)별 반경 스케일링 규칙을 제시한 출처를 찾지 못했다.
- R ≥ 0.5 × 두께 최소 필렛 규칙은 FDM 출처를 전혀 찾지 못했다. 확인된 출처는 Protolabs 사출성형 페이지이며 근거가 용융 수지 유동·잔류응력이라 FDM 에 물리적으로 해당하지 않는다. 반대로 '이 규칙이 FDM 에 해당 없다'고 명시적으로 부정한 출처도 없었고, Fictiv 가 '적층 공정에서는 응력 완화 외 필렛 필요성이 적다'고 간접적으로 언급한 것이 가장 근접했다.
- YHT 규칙의 H(브리징) 에 해당하는 정량 스팬 값을 규칙 원출처(3D Printing Professor, 2014)가 제시하지 않는다. 검색 결과에 보이는 'H 는 5 mm 이내', '36 mm 미만 처짐 0~0.5 mm' 같은 수치는 후대 2차 출처의 것으로 원출처에 없다. YHT 는 정성적 니모닉으로만 검증됨.
- Xometry Pro(xometry.pro), UltiMaker(ultimaker.com), Markforged(markforged.com), Proto3000, BigRep, Bambu Lab Wiki 는 모두 WebFetch 가 403/402 로 차단되어 원문 확인 실패. 특히 Bambu Lab 은 국내 사용 빈도가 높은데 공식 문서 기반 형상 설계 수치를 하나도 확보하지 못했다.
- 엘리펀트풋의 '전형적 크기(mm)' 를 제시한 출처가 없다. Prusa 는 보정값 0.2 mm 만 제시하고 실제 퍼짐량은 명시하지 않아, 바닥 챔퍼 크기를 물리적으로 역산할 근거가 없다.
- 필렛/챔퍼가 FDM 파트 강도에 미치는 영향을 정량화한(응력집중계수 Kt, 파단하중 비교) FDM 전용 실험 데이터를 찾지 못했다. 확인된 Kt 논의는 모두 사출성형 문헌이다.
> ✅ **이후 해석 Kt 자체 구축**(D-26/D-31): `calc.kt_fillet`(Noda–Takase) · 구멍 첨두 사슬(개방구멍 Heywood + 핀 Kt × 끼워맞춤 1.21, 파단 기준 26 MPa) 이 전 부품에 강제된다. FDM 전용 **실험** 데이터 부재는 여전하나, '적용할 방법이 없다'는 아니게 됐다 — 자체 평면응력 FEA 가 매 실행 포락을 확인한다.

### 리브 · 거싯 · 보스

- FDM 전용 리브 높이 한계의 정량 수치를 제시하는 제조사·서비스뷰로·대학 출처를 찾지 못했다. 확인된 '3배' 규칙은 모두 사출성형 문서(Fictiv, SWCPU)이거나 출처 미인용 블로그(PartWork.ai)다.
- FDM 전용 리브 간격의 정량 수치가 없다. Protolabs Network 는 '스팬을 지지하도록'이라는 정성적 서술만, SWCPU 의 '리브 높이 이상 + 벽두께 2배 이상'은 사출성형 냉각 근거다.
- 거싯의 높이 대비 길이 비(height-to-length ratio)를 명시한 원문을 확보하지 못했다. 검색 요약에는 '길이 = 높이의 0.3~1배', '거싯 높이는 보스 높이의 95%까지', '거싯 높이 ≤ 보스 외경 2배' 같은 수치가 나왔으나, 이를 담은 원문 페이지를 열어 확인하지 못해 수록하지 않았다.
- FDM 에서 보스에 거싯이 필요해지는 정량 임계값(외경 대비 높이 배수)을 어떤 출처도 제시하지 않는다. Stratasys 는 '거싯·리브로 보스를 지지하는 것이 중요하다'고만 하고 임계값이 없다. '높이 ≤ 지름의 3배' 는 사출성형의 냉각·사이클타임 근거 규칙이다.
- 최우선 항목이었던 '리브로 강성이 얼마나 오르는가'의 직접적 정량 데이터(동일 FDM 평판에 리브 유무를 비교한 강성/처짐 측정)를 찾지 못했다. 확보한 논문(RPJ, 날개 리브 5종 토폴로지)은 리브 내부 형상 간 비교이며, 검색에서 나온 '리브가 평판 대비 2~5배 강성', '굽힘강성 126% 증가' 등은 각각 출처 원문에서 확인되지 않거나(전자) 연속섬유 코러게이티드 샌드위치 구조에 대한 것(후자)이라 리브 설계 규칙으로 쓸 수 없다.
- ISO/ASTM 52910(AM 설계 요구사항·지침) 은 유료 규격이라 본문을 열지 못했다. 공개 요약에 따르면 '구체적 설계 해법과 공정별·재료별 데이터는 다루지 않는다'고 명시되어 있어, 리브·거싯·보스 치수 규칙은 이 규격에 없을 가능성이 높다.
- Xometry Pro 의 FDM Design Tips 페이지(xometry.pro/en/articles/fdm-design-tips/)와 BigRep 의 벽두께 가이드(bigrep.com/posts/designing-wall-thickness-for-3d-printing/)는 HTTP 403 으로 원문을 열지 못해 수록하지 않았다.
- Prusa 공식 문서(Modeling with 3D printing in mind)를 원문 확인한 결과 리브·거싯·보스에 대한 언급이 전혀 없었다. 검색 스니펫은 이 페이지에 '리브 두께 = 벽의 50~75%' 규칙이 있는 것처럼 요약했으나 사실이 아니다 — 스니펫만 믿으면 안 되는 사례. Bambu Lab 공식 위키에서도 리브·거싯·보스 설계 지침을 찾지 못했다.
- Ultimaker/MakerBot, Formlabs, Markforged 의 공식 문서에서 FDM 리브·거싯·보스의 정량 설계 규칙을 찾지 못했다. Formlabs 는 SLA 중심, Markforged 자료는 파트 강도 일반론에 그친다.
- 리브 밑단 필렛 반경의 FDM 전용 권장값이 없다. Stratasys 는 '필렛은 필수 아님, 외측 반경 = 내측 반경 + 벽두께'만 제시하고, Protolabs Network 는 내부 코너 최소 0.5 mm, PartWork.ai(미검증)는 0.3~0.5 mm 를 든다.

### 빌드 방향 · 강도

- 분할면의 최소 접합 면적(bonding area)에 대한 정량 기준을 어떤 제조사·서비스뷰로 가이드에서도 찾지 못했다. Prusa 접착 가이드는 "맞닿는 면이 깨끗하고 평평해야 한다"는 정성 서술만 제공하고, 최소 면적·중첩 길이·접착제 두께 수치가 없다. 논문(Khosravani 2023) 만이 ASTM D3163-01 의 "겹침부 = 시편 길이의 약 1/4" 을 사용했으나 이는 시험 규격이지 설계 권장값이 아니다.
> ✅ **이후 자체 정량 모델이 결론까지 뒤집음**(D-50): 접지패치+전단랙 면적의 정직한 계면 검사에서 **접착 단독은 제동 전단 SF 0.90 으로 불합격**(옛 전체-둘레 모델은 36배 과소평가). 트레드-밴드는 **축방향 스플라인 인터로킹**(형상, SF 7.6)으로 대체됐다 — 접착 정성 지침대로 가면 현재 설계와 정반대가 된다.
- "워핑 때문에 몇 mm 이상이면 분할하라" 는 정량 임계값을 확인하지 못했다. Xometry 자료가 "평평하거나 넓은 부품 >7 in" 을 언급한다는 검색 스니펫이 있었으나 xometry.pro 와 xometry.com 설계가이드 페이지가 HTTP 403 을 반환해 원문 확인 실패. Xometry FDM 설계가이드 본문은 다운로드형 eBook 에만 들어 있고 웹페이지에는 수치가 없다.
- 래스터각(raster angle)을 레이어 단위로 지정하는 설계 권장값을 제조사 공식 가이드에서 전혀 찾지 못했다. 소비자용 슬라이서에서는 인필 방향(fill angle) 으로만 간접 제어되며, 항목 3 의 모든 정량치는 논문 출처뿐이다. 제조사 문서가 다루는 것은 외벽 수·상하면 레이어 수·인필 밀도이지 래스터각이 아니다.
- "배치 방향을 바꾸면 인장강도가 30~50% 향상된다" 는 문구가 여러 검색 요약에 반복 등장했으나, 1차 출처(제조사·뷰로·논문) 어디에서도 원문 확인에 실패했다. SEO 블로그에서 재생산된 수치로 보이며 채택하지 않았다.
- Bambu Lab Wiki 전 페이지(layer-height, adaptive-layer-height, 3d-print-large-files, beam-interlocking)가 HTTP 402 Payment Required 를 반환해 원문을 열지 못했다. Bambu 관련 항목은 검색 스니펫 기반이라 grade 를 커뮤니티-검증안됨 으로 낮췄다. Bambu Studio 의 Beam Interlocking(다중재료 계면 인터로킹) 기능의 정량 파라미터도 확인 불가.
- Markforged 공식 웹 문서(markforged.com/resources/learn/...)가 HTTP 403 을 반환했다. 대신 동일 내용의 공식 PDF(Composites Design Guide V1) 를 awp1.com 미러에서 확보해 텍스트를 추출했으므로 내용 자체는 1차 출처이나, markforged.com 도메인 원본은 미확인.
- PrusaSlicer Cut tool 및 Bambu Studio 의 커넥터(플러그/다월/스냅/도브테일) 기본 공차 수치가 공식 문서에 명시되어 있지 않다. Prusa 지식베이스는 "tolerance 는 핀·도브테일의 더 나은 맞춤을 위한 것" 이라고만 설명하고 mm 값이나 % 를 제시하지 않는다.
- ISO/ASTM 52921:2013 은 방향 표기법(XYZ/XZY/ZXY 3문자 규칙)만 정의하고 방향별 강도값이나 설계 권장 방향은 규정하지 않는다. ISO/ASTM 52900 계열에서도 빌드 방향 설계 규칙은 발견되지 않았다. 규격은 용어·좌표계 표준화 목적이며 설계 가이드가 아니다.
- 계단형 접합(stepped joint)의 단(step) 개수·각 단의 길이·두께에 대한 설계 권장 비율을 찾지 못했다. Khosravani 2023 은 "3단 등길이가 최적" 이라는 상대 비교만 제공하고 절대 치수 권장값을 제시하지 않는다. 스카프 접합도 Spaggiari 2022 가 5°/10°/20° 를 비교해 5° 가 최고(2849 N)임을 보였을 뿐 설계 권장 각도로 규정하지 않는다.
- on-edge 방향의 정량 인장값을 제시하는 2차 검증 논문(원문 PDF)을 확보하지 못했다. Springer(s00170-020-06138-4) 는 인증 리다이렉트로, ScienceDirect 는 403 으로 차단되어 검색 요약에 나온 "on-edge 55 MPa / 3.5 GPa, upright 5 MPa / 2 GPa" 수치는 원문 미확인이라 채택하지 않았다.
- 레이어 높이가 층간 결합 강도에 미치는 영향을 제조사 공식 문서가 정량화하지 않는다. Raise3D 는 "두꺼운 레이어가 결합 강도를 떨어뜨릴 수 있다" 는 정성 서술에 그치고, 오히려 "레이어 높이 단독은 강도의 주요 인자가 아니다" 라고 명시한다. 정량 데이터는 논문(Araque 2025) 뿐이다.

### 조립 · 체결

- PLA 를 대상으로 한 접착제 '종류별' 직접 비교 정량 데이터(시아노아크릴레이트 vs 2액형 에폭시 vs PLA 전용 용제/디클로로메탄 vs 핫멜트)를 원문 확인 가능한 형태로 찾지 못했다. 원문 열람에 성공한 PLA 연구 2편은 모두 에폭시 단일 계열만 시험했고, CA 우위를 주장하는 Int. J. Adhesion & Adhesives 논문(S0143749620300646)은 ScienceDirect 403 으로 원문을 열지 못한 데다 시험 재료가 ASA·나일론이라 PLA 에 전이할 수 없다.
- FDM 압입(press-fit)의 '과대치수량[mm]'을 1·2순위 출처(프린터 제조사·서비스 뷰로)에서 정량으로 제시한 문헌을 찾지 못했다. AON3D 는 수치 간섭 대신 0.2 mm 크러시 리브로 우회할 것을 권하고 '천이끼워맞춤이 FDM 한계'라고만 서술하며, Protolabs·Stratasys·Raise3D·MakerVerse 는 모두 양(+)의 클리어런스 표만 제공한다. 구체적 음의 간섭 수치(PLA 편측 0.05–0.10 mm)는 커뮤니티 블로그에만 존재한다.
- 셀프태핑 나사를 FDM PLA 보스에 체결했을 때의 파일럿 홀 직경·보스 외경·물림 길이에 대한 정량 시험 데이터를 찾지 못했다. Covestro 자료는 사출성형 PC/ABS 계열(Di = 0.86–0.92 × D) 대상이고, 보스 직경 2.5×나사경·물림길이 2.5×유효경을 제시한 Journal of Manufacturing Processes 논문(S1526612522005370)은 403 으로 원문을 열지 못했다.
- 볼트 체결부의 좌면(bearing face) 정량 설계값 — 와셔 최소 외경, 좌면 최소 면적, PLA 허용 면압[MPa], 권장 체결 토크[N·m] — 을 어느 출처에서도 찾지 못했다. Stratasys 는 '캡스크류/플랜지 캡스크류를 쓰고 와셔로 하중을 최대한 넓게 분산하라'는 정성 지침만 제공한다.
> ✅ **이후 자체 구축**(2026-08): `calc.py` 볼트 절 — 좌면 허용 10 MPa(크리프 한계) · `torque_limit()` K 하한 처방(D-51) · `washer_bearing()` VDI 2230. 문헌 공백을 계산으로 메운 경우다.
- FDM PLA 볼트 체결부의 장기 축력 이완(preload relaxation)·크리프 정량 데이터를 찾지 못했다. 검색된 크리프·이완 논문들은 금속 볼트나 복합재 조인트 대상이며 FDM PLA 피체결재를 다루지 않는다.
> ✅ **이후 자체 구축**: `calc.preload_relaxation()` — F(t) = F0·J₀/J(t), 24 h 유지율 49.6 %. 600 s 압축 실측(ISO 3384-1, n=270) 대비 **3.05배 보수** 방향으로 검증됐고, 재조임 주기를 정량 처방한다(ASSEMBLY ⑨).
- PLA 리빙 힌지의 정량적 사이클 수명 시험 데이터가 없다. Protolabs Network 는 PLA 를 부적합으로 분류하고 나일론12 기준 25 사이클 예시만 제시하며, PLA 힌지 자체의 두께별 수명 곡선을 제공하는 출처를 찾지 못했다.
- Prusa 와 Bambu Lab 의 공식 '제품설계 가이드'는 존재하지 않는 것으로 보인다. 두 회사의 지식베이스/위키는 자사 프린터 조립·정비 매뉴얼과 나사 규격 안내 위주이며, 스냅핏·인서트·압입에 대한 공식 설계 규칙을 제공하지 않는다.
- ISO/ASTM 52900 계열 규격에서 조립·체결 설계 규칙(스냅핏 치수, 인서트 홀, 압입 공차)을 다루는 조항을 찾지 못했다. 52900 계열은 용어·시험법 중심이며 체결부 설계 규칙은 범위 밖으로 보인다.
- Markforged 공식 heat-set insert 가이드(markforged.com/resources/blog/heat-set-inserts)와 Xometry Pro FDM 설계 가이드(xometry.pro/en/articles/fdm-design-tips/), Accu 인서트 홀 차트는 모두 HTTP 403 으로 원문을 열지 못해 수집에서 제외했다.
- Tri-Star Industries 카탈로그의 나사 사이즈별 상세 홀 직경 차트는 PDF 표 구조가 pdftotext 추출 시 열 정렬이 깨져 개별 수치를 신뢰할 수 없어 인용하지 않았다. 산문으로 서술된 규칙(보스=홀직경 2배, 깊이=인서트길이+0.030 in)만 채택했다.

### 후처리 · 표면 · 기타

- 제조사·서비스뷰로 어느 곳에서도 'FDM 레이어 높이별 Ra 표'를 공식 문서로 제시한 사례를 찾지 못했다. Xometry가 단일 범위(250–900 μin)만 제시하고, 레이어별 수치는 전부 학술 논문(PMC8309545, IOP 1034 012096)에서만 확인된다.
- Xometry Europe 제조표준 페이지(https://xometry.eu/en/manufacturing-standards/)와 Xometry Pro 표면조도 문서(https://xometry.pro/en-eu/articles/3d-printing-surface-roughness/)는 HTTP 403으로 원문 열람 실패. 검색결과에 나온 '150–400 μin RA'는 확정하지 못했다.
- Stratasys 공식 문서 두 건 모두 Ra 수치를 담고 있지 않다. 'Designing for Optimal FDM Surface Finish' PDF는 전문 확인했으나 전량 정성 서술이고, 'FDM Finishing Guide'는 본문이 Showpad 다운로드 뒤에 있어 접근 불가(https://www.stratasys.com/en/stratasysdirect/resources/resource-guides/fdm-finishing-guide/).
- IOPscience 논문(10.1088/1757-899X/1034/1/012096)의 레이어 0.05 / 0.10 / 0.25 mm 구간 Ra 수치표를 확보하지 못했다. 초록 수준에서 0.15 mm(9.11 µm)와 0.20 mm(10.48 µm)만 확인 가능했고 PDF는 봇 차단.
- MATEC Web of Conferences 'Surface polish of PLA parts in FDM using dichloromethane vapour'(DCM 증기 88% 감소, Ra 20.6 → 5.1 µm 주장)는 403으로 원문 확인 실패. Springer 'Chemical vapor treatment...ethyl acetate'도 페이월. PLA 증기 평활의 정량 수치는 침지 데이터(PMC6473746)만 확정했다.
- 아세톤 대체 용제(THF, MEK)를 PLA에 적용했을 때의 정량적 조도 감소·치수 감소량을 제조사·서비스뷰로 공식 문서에서 찾지 못했다. Protolabs Network는 '가능하지만 ABS보다 어렵다'는 정성 서술만 제공.
- 도장·프라이머로 인한 최종 치수 증가를 명시한 값은 Forge Labs의 도막 두께(1K 25–50 µm/코트, 2K 75–150 µm/코트) 하나뿐이다. Protolabs·Formlabs·Prusa·Raise3D 모두 '공차가 바뀐다'고만 서술하고 수치를 제시하지 않는다. 조립 간극 설계용 공식 보정값은 확보하지 못했다.
- FDM 전용 내마모 표면처리(무전해 니켈, Ni-PTFE 복합, DLC, 하드 애노다이징 대체 등)의 경도·마모율 개선 정량 데이터를 제조사·서비스뷰로 공식 문서에서 찾지 못했다. Protolabs Network의 전기도금 절차(1–3 V, 최대 5 V)만 확인. 검색에 나온 '50 Rc', '전기아크 316L 100 µm 코팅 COF 0.11' 등은 FDM 파트 대상이 아니거나 원문 미확인이라 수록하지 않았다.
- 흡습에 의한 PLA 자체의 치수 변화율(%)을 직접 측정한 논문 원문을 확보하지 못했다. 수록한 축별 팽창률(L/W ~0.5%, H ~1.5%)은 Markforged 나일론·Onyx 기준(PMC8587952)이라 PLA에 그대로 적용할 수 없다.
- Kakanuru & Pochiraju, 'Moisture Ingress and Degradation of Additively Manufactured PLA, ABS and PLA/SiC Composite Parts'(Additive Manufacturing 2020)는 ScienceDirect 403으로 원문 확인 실패. 검색에 나온 'FFF 파트 흡수율 5.9–7.88% vs 사출 0.34%'는 다른 논문(PLA/wood, RPJ 2019)의 수치일 가능성이 있어 수록하지 않았다.
- 어닐링 후 축별 수축·신장률(%)의 구체적 수치를 확보하지 못했다. Prusa는 560개 시편으로 측정했으나 결과가 본문 그래프 이미지로만 제시되고 텍스트에 수치가 없다. 'X 5% 수축, Z 2% 성장' 같은 흔한 수치는 원 출처가 Prusa 원문에 없으며 2차 인용이라 배제했다.
- ETASR 'Improving the Impact Resistance through Annealing in PLA 3D Printed Parts'는 초록의 '충격에너지 최대 3배 증가'만 확인 가능. Shore D +28%, 인장 +48%, 탄성률 +78%, 굽힘 +41% 등 검색에 나온 수치는 PDF 원문 미확인이라 수록하지 않았다.
- SD3D의 어닐링 PLA 페이지(https://www.sd3d.com/annealed-pla-parts/)는 DNS 타임아웃으로 접근 불가.
- ISO/ASTM 52900 계열 규격에서 FDM 표면조도 등급이나 후처리 요구사항을 규정한 조항을 확인하지 못했다(유료 규격, 본문 미공개). 규격 근거의 후처리 항목은 이번 조사에 없다.
- 기밀(공기) 누설률을 정량화한 FDM 설계 기준(예: 특정 압력에서 허용 누설 sccm)을 제조사·뷰로 문서에서 찾지 못했다. Prusa는 수심(20 m / 28 psi) 기준 통과/실패로만 보고한다.

---

## 8. 출처 목록

고유 출처 **115개**

| 출처 | 등급 | URL |
|---|---|---|
| ISO/ASTM 52921:2013 — Coordinate systems and test methodologies (공식 샘플 PDF 원문 추출) | 규격 | https://cdn.standards.iteh.ai/samples/62794/f6b6cf67bd804bea9c27f9ae8641fd2f/ISO-ASTM-52921-2013.pdf |
| An Experimental Study on the Impact of Layer Height and Annealing Parameters on the Tensi… | 논문 | https://pmc.ncbi.nlm.nih.gov/articles/PMC10342851/ |
| Analysis of AM Parameters on Surface Roughness Obtained in PLA Parts Printed with FFF Tec… | 논문 | https://pmc.ncbi.nlm.nih.gov/articles/PMC8309545/ |
| Araque, O., Sánchez-Echeverri, L.A., Cerón, I.X. (2025) "Impact of Printing Angle and Lay… | 논문 | https://pmc.ncbi.nlm.nih.gov/articles/PMC12656341/ |
| Cole, D.P. et al. (2020) "Improved Test Methods for Polymer Additive Manufacturing" (Toro… | 논문 | https://www.torontomu.ca/content/dam/frames/publications/Cole_et_al_2020.pdf |
| Effects of Coefficient of Thermal Expansion and Moisture Absorption on the Dimensional Ac… | 논문 | https://pmc.ncbi.nlm.nih.gov/articles/PMC8587952/ |
| Effects of Pressurized Water Aging on Reciprocating Friction and Wear of FDM 3D-Printed P… | 논문 | https://pmc.ncbi.nlm.nih.gov/articles/PMC12899287/ |
| Eryildiz, M. (2021) "Effect of Build Orientation on Mechanical Behaviour and Build Time o… | 논문 | https://dergipark.org.tr/en/download/article-file/1580962 |
| Fischbach & Weinberg — Effect of physical aging on the flexural creep in 3D printed therm… | 논문 | https://arxiv.org/pdf/2302.11240 |
| He, Zhu, Zhang, Yang — Investigation on Bridging Defects in 3D-Printed Polylactic Acid Be… | 논문 | https://pmc.ncbi.nlm.nih.gov/articles/PMC12845589 |
| Impact of Chemical Post-Processing in FDM on PLA Surface Quality and Structure (Materials… | 논문 | https://pmc.ncbi.nlm.nih.gov/articles/PMC6473746 |
| Influence of Print Orientation on Surface Roughness in Fused Deposition Modeling (FDM) Pr… | 논문 | https://pmc.ncbi.nlm.nih.gov/articles/PMC6926983/ |
| Influence of Surface Treatments on the Pull-Off Performance of Adhesively Bonded PLA Spec… | 논문 | https://pmc.ncbi.nlm.nih.gov/articles/PMC12429150/ |
| Investigation of the Effects of Different Curing Methods on the Adhesion Strength of Sing… | 논문 | https://pmc.ncbi.nlm.nih.gov/articles/PMC11946243/ |
| Katiyar, P.C. et al. (2022) "Effect of Build Orientation on Load Capacity of 3D Printed P… | 논문 | https://zenodo.org/records/8010233 |
| Khosravani, M.R., Soltani, P., Reinicke, T. (2023) "Effects of steps on the load bearing … | 논문 | https://www.open-access.bcu.ac.uk/14516/1/Effects%20of%20steps%20on%20the%20load%20bearing%20capacity%20of%203D-printed%20single%20lap%20joints.pdf |
| Optimization of 3D Printing Parameters for Enhanced Surface Quality and Wear Resistance (… | 논문 | https://pmc.ncbi.nlm.nih.gov/articles/PMC10459717/ |
| Ramírez-Prieto, J.S., Martínez-Yáñez, J.S., González-Hernández, A.G. (2025) "Effect of ra… | 논문 | https://www.aimspress.com/aimspress-data/aimsmates/2025/2/PDF/matersci-12-02-019.pdf |
| Rapid Prototyping Journal — Structural analysis of wing ribs obtained by additive manufac… | 논문 | https://www.emerald.com/insight/content/doi/10.1108/rpj-02-2018-0044/full/html |
| Spaggiari, A., Favali, F. (2022) "Evaluation of polymeric 3D printed adhesively bonded jo… | 논문 | https://www.emerald.com/insight/content/doi/10.1108/RPJ-09-2021-0259/full/html |
| The effect of layer height on the surface roughness in 3D Printed PLA using FDM 3D printi… | 논문 | https://iopscience.iop.org/article/10.1088/1757-899X/1034/1/012096 |
| Oakland University SECS Senior Design — 3D Printing/FDM Guidelines | 대학 | https://www.secs.oakland.edu/~latcha/ME4999/3Dprinting.html |
| Stanford Lab64 — FDM Rules of Thumb | 대학 | https://lab64.stanford.edu/hiddenoutdated-items/fdm-rules-of-thumb |
| UW–Madison ME Design Lab — Heat Set Inserts | 대학 | https://medesignlab.me.wisc.edu/3d-printing/heat-set-inserts/ |
| University of Florida Marston Science Library Makerspace — Designing for 3D printing tole… | 대학 | https://makerspace.uflib.ufl.edu/3dprocess/recommended-software-for-3d-printing/designing-for-3d-printing-tolerances-on-the-mk4-and-xl |
| Endeavor 3D — Designing 3D Printed Parts with Inserts, Threads, and Snap Fits | 뷰로 | https://endeavor3d.com/designing-mjf-parts-with-inserts-threads-and-snap-fits/ |
| Fictiv — 3D Printing Inserts: Types, Installation & Best Practices | 뷰로 | https://www.fictiv.com/articles/solving-common-problems-with-3d-printed-inserts |
| Fictiv — Best Practices for Adding Ribs & Gussets to 3D Printed Parts | 뷰로 | https://www.fictiv.com/articles/best-practices-for-adding-ribs-and-gussets-to-3d-printed-parts-for-structural-integrity |
| Fictiv — Fillets: When to Use 'Em, When to Lose 'Em | 뷰로 | https://www.fictiv.com/articles/fillets-when-to-use-em-when-to-lose-em |
| Fictiv — How to Design Snap Fit Components | 뷰로 | https://www.fictiv.com/articles/how-to-design-snap-fit-components |
| Forerunner3D — FDM Part Design Guide | 뷰로 | https://forerunner3d.com/fdm-part-design-guide/ |
| Forge Labs — FDM Design Guidelines | 뷰로 | https://forgelabs.com/design-guides/fdm |
| Forge Labs — FDM Design Guidelines | 뷰로 | https://forgelabs.com/fdm-design-guide |
| Forge Labs — How to Get a Perfect Paint Finish on FDM 3D Printed Parts | 뷰로 | https://forgelabs.com/blog/perfect-paint-finish-fdm-3d-printed-parts |
| GoProto (현 Uptive) — FDM Best Practices & Things to Keep in Mind | 뷰로 | https://uptivemfg.com/wp-content/uploads/2023/05/GoProtoFDM-Guide.pdf |
| JLC3DP — Watertight 3D Printing: Tips for Leak-Proof Results | 뷰로 | https://jlc3dp.com/blog/make-watertight-prints |
| MakerVerse — How to Manage 3D Printing Tolerances | 뷰로 | https://www.makerverse.com/resources/3d-printing/3d-printing-tolerances-guide/ |
| MatterHackers — Design for Manufacturing: Injection Molding versus 3D Printing | 뷰로 | https://www.matterhackers.com/news/design-for-manufacturing-injection-molding-versus-3d-printing |
| Printpool — How to Design Snap Fit Joints for 3D Printing | 뷰로 | https://www.printpool.co.uk/articles/how-to-design-snap-fit-joints-for-3d-printing |
| Protolabs Network (구 Hubs) Manufacturing Standards | 뷰로 | https://www.hubs.com/manufacturing-standards/ |
| Protolabs Network (구 Hubs) — How do you design enclosures for 3D printing? | 뷰로 | https://www.hubs.com/knowledge-base/enclosure-design-3d-printing-step-step-guide/ |
| Protolabs Network (구 Hubs) — How does part orientation affect a 3D print? | 뷰로 | https://www.hubs.com/knowledge-base/how-does-part-orientation-affect-3d-print/ |
| Protolabs Network (구 Hubs) — Post processing for FDM printed parts | 뷰로 | https://www.hubs.com/knowledge-base/post-processing-fdm-printed-parts/ |
| Protolabs Network — DFM tips for 3D printed parts with thin walls | 뷰로 | https://www.hubs.com/knowledge-base/dfm-tips-for-3d-printed-parts-with-thin-walls/ |
| Protolabs Network — How do you assemble 3D-printed parts? Threads & screws | 뷰로 | https://www.hubs.com/knowledge-base/how-assemble-3d-printed-parts-threaded-fasteners/ |
| Protolabs Network — How do you design snap-fit joints for 3D printing? | 뷰로 | https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/ |
| Protolabs Network — How to design interlocking joints for fastening 3D printed parts | 뷰로 | https://www.hubs.com/knowledge-base/how-design-interlocking-joints-fastening-3d-printed-parts/ |
| Protolabs Network — How to design living hinges for 3D printing | 뷰로 | https://www.hubs.com/knowledge-base/how-design-living-hinges-3d-printing/ |
| Protolabs Network — How to design parts for FDM 3D printing | 뷰로 | https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/ |
| Protolabs Network — Sanding 3D prints: Techniques for a smooth 3D print | 뷰로 | https://www.hubs.com/knowledge-base/how-to-get-smooth-3d-prints/ |
| Protolabs Network — What are the key design elements for 3D printing? | 뷰로 | https://www.hubs.com/knowledge-base/key-design-considerations-3d-printing/ |
| Protolabs Network — What is FDM 3D printing? | 뷰로 | https://www.hubs.com/knowledge-base/what-is-fdm-3d-printing/ |
| Protolabs — 3D Printing Part Orientation: Why it Matters | 뷰로 | https://www.protolabs.com/resources/blog/considerations-for-3d-printed-part-orientation/ |
| Protolabs — Design Stronger Molded Parts: Ribs, Gussets, and Materials | 뷰로 | https://www.protolabs.com/resources/design-tips/design-stronger-molded-parts/ |
| Protolabs — How to Design Corners in Injection-Molded Parts | 뷰로 | https://www.protolabs.com/resources/design-tips/cutting-corners-on-injection-molded-parts/ |
| Protolabs — Improve Printed Part Surface Finish with Vapor Smoothing | 뷰로 | https://www.protolabs.com/resources/design-tips/why-you-should-use-vapor-smoothing-on-3d-printed-parts/ |
| Protolabs — Plastic Boss Design on Molded Parts | 뷰로 | https://www.protolabs.com/resources/design-tips/plastic-boss-design-on-molded-parts/ |
| Protolabs — Threading in 3D Printing: Heat Set and Press Fit Inserts, Tapping | 뷰로 | https://www.protolabs.com/resources/blog/threading-and-inserts-for-3d-printing/ |
| SWCPU (Jiangzhi) — Bosses in Plastic Design: 10 Essential Boss Design Guidelines | 뷰로 | https://www.swcpu.com/blog/bosses-in-plastic-design/ |
| SWCPU (Jiangzhi) — Injection Molding: Ribs and Gussets Design Guidelines | 뷰로 | https://www.swcpu.com/blog/ribs-and-gussets/ |
| Stratasys Direct Manufacturing — FDM Design Guide (2019) | 뷰로 | https://info.stratasysdirect.com/rs/626-SBR-192/images/FDM_Design_Guide_Stratasys_Direct.pdf |
| Xometry Manufacturing Standards — FDM | 뷰로 | https://www.xometry.com/manufacturing-standards/ |
| Xometry — Fused Deposition Modeling (FDM) Mini-Guide | 뷰로 | https://www.xometry.com/resources/3d-printing/mini-guide-fdm-3d-printing/ |
| Xometry — Vapor Smoothing (3D Printing Finishes) | 뷰로 | https://www.xometry.com/capabilities/vapor-smoothing/ |
| AON3D — Design for Additive Manufacturing Guide | 제조사 | https://www.aon3d.com/hardware/dfam-guide/ |
| AON3D — Engineering Fits: How to Design for 3D Printed Assemblies | 제조사 | https://www.aon3d.com/applications/engineering-fits-how-to-design-for-3d-printed-assemblies/ |
| AON3D — How to Design & 3D Print Stronger Parts | 제조사 | https://www.aon3d.com/material-science/how-to-design-3d-print-stronger-parts/ |
| Bambu Lab Wiki — Work After Printing Finished (Annealing the Print) | 제조사 | https://wiki.bambulab.com/en/filament-acc/acc/print-finish-adv |
| Covestro — Self-tapping screws for thermoplastics (PCS-1114, pdftotext 로 원문 확인) | 제조사 | https://solutions.covestro.com/-/media/covestro/solution-center/whitepapers/self-tapping-screws-for-thermoplastics.pdf |
| Formlabs — How to 3D Print Interlocking Parts and Assemblies | 제조사 | https://formlabs.com/blog/how-to-3d-print-interlocking-joints/ |
| Formlabs — How to Design and 3D Print Snap-Fit Joints for Enclosures | 제조사 | https://formlabs.com/blog/designing-3d-printed-snap-fit-enclosures/ |
| Formlabs — How to Prime and Paint 3D Printed Parts | 제조사 | https://formlabs.com/blog/how-to-prime-and-paint-3d-prints/ |
| Formlabs — Minimum Wall Thickness for 3D Printing | 제조사 | https://formlabs.com/blog/minimum-wall-thickness-3d-printing/ |
| HP MJF Handbook — Snap-fits: Design for HP MJF (Endeavor3D 호스팅 PDF, 원문 열람 완료) | 제조사 | https://endeavor3d.com/wp-content/uploads/2024/12/Snap-Fits-Design-for-HP-MJF-Union-Joints-Design.pdf |
| Hydra Research (Nautilus FFF 프린터 제조사) — Design Rules & Best Practices for FFF 3D Printing | 제조사 | https://www.hydraresearch3d.com/design-rules |
| Markforged Composites Design Guide V1 (리셀러 AWP 호스팅 PDF, PyMuPDF로 원문 텍스트 추출 확인) | 제조사 | https://www.awp1.com/wp-content/uploads/2018/10/CompositesDesignGuide_V1.pdf |
| Markforged — Design Guide for 3D Printing with Composites v1.4 | 제조사 | https://static.markforged.com/downloads/CompositesDesignGuide.pdf |
| McMaster-Carr 94180A351 Tapered Heat-Set Insert 도면 (UW–Madison 호스팅, pdftotext 로 원문 확인) | 제조사 | https://medesignlab.me.wisc.edu/wp-content/uploads/sites/2200/2024/08/M4-Heat-Set-Insert-Part-Drawing.pdf |
| McMaster-Carr 94180A361 Tapered Heat-Set Insert 도면 (UW–Madison 호스팅, pdftotext 로 원문 확인) | 제조사 | https://medesignlab.me.wisc.edu/wp-content/uploads/sites/2200/2024/08/M5-Heat-Set-Insert-Part-Drawing.pdf |
| Pollen AM — Integration of holes in the 3D printed part | 제조사 | https://www.pollen.am/design_guidelines_holes/ |
| Prusa Knowledge Base — Cut tool | 제조사 | https://help.prusa3d.com/article/cut-tool_1779 |
| Prusa Knowledge Base — Elephant foot compensation | 제조사 | https://help.prusa3d.com/article/elephant-foot-compensation_114487 |
| Prusa Knowledge Base — Layers and perimeters | 제조사 | https://help.prusa3d.com/article/layers-and-perimeters_1748 |
| Prusa Knowledge Base — Modeling with 3D printing in mind | 제조사 | https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135 |
| Prusa Knowledge Base — PLA | 제조사 | https://help.prusa3d.com/article/pla_2062 |
| Prusa Research — How to improve your 3D prints with annealing | 제조사 | https://blog.prusa3d.com/how-to-improve-your-3d-prints-with-annealing_31088/ |
| Prusa Research — Postprocessing of 3D prints step-by-step | 제조사 | https://blog.prusa3d.com/postprocessing-of-3d-prints-step-by-step_29270/ |
| Prusa Research — Watertight 3D printing PT1: Vases, cups and other open models | 제조사 | https://blog.prusa3d.com/watertight-3d-printing-pt1-vases-cups-and-other-open-models_48949/ |
| Prusa Research — Watertight 3D printing part 2: Airtight closable models | 제조사 | https://blog.prusa3d.com/watertight-3d-printing-part-2_53638/ |
| Prusa — Everything about nozzles with a different diameter | 제조사 | https://blog.prusa3d.com/everything-about-nozzles-with-a-different-diameter_8344/ |
| Prusa — The Great Guide to Gluing and Assembling 3D Prints | 제조사 | https://blog.prusa3d.com/the-great-guide-to-gluing-and-assembling-3d-prints_44908/ |
| QIDI Tech — 3D Printed Shelf Brackets: Design for Maximum Load Capacity | 제조사 | https://qidi3d.com/blogs/print-lab/3d-printed-shelf-brackets-load-capacity-design |
| Raise3D — 3D Printing Layer Height: Definition, Importance and Relationship with Nozzle S… | 제조사 | https://www.raise3d.com/blog/3d-printing-layer-height/ |
| Raise3D — 3D Printing Tolerances | 제조사 | https://www.raise3d.com/blog/3d-printing-tolerances/ |
| Raise3D — How to Paint 3D Prints: Materials, Steps and Methods | 제조사 | https://www.raise3d.com/blog/painting-3d-printed-parts/ |
| Raise3D — Wall Thickness in 3D Printing: Recommendations, Minimum and Maximum Values | 제조사 | https://www.raise3d.com/blog/3d-printing-wall-thickness/ |
| Smooth-On — XTC-3D Technical Bulletin (091724PA) | 제조사 | https://www.smooth-on.com/tb/files/XTC3D_TB.pdf |
| Snapmaker — The Ultimate Guide to the 45-Degree Rule in 3D Printing | 제조사 | https://www.snapmaker.com/blog/45-degree-rule-3d-printing/ |
| Sovol — Print-in-Place 3D Printing: How to Design Hinges, Joints, and Moving Parts | 제조사 | https://www.sovol3d.com/blogs/news/print-in-place-3d-printing-how-to-design-hinges-joints-and-moving-parts-that-actually-work |
| Stratasys — Application Brief: Designing for Optimal FDM Surface Finish (AB_FDM_SurfaceFi… | 제조사 | https://www.stratasys.com/siteassets/industries-and-applications/3d-printing-applications/production-parts/ab_fdm_surfacefinish_0819a.pdf |
| Stratasys — Designing for FDM Production Parts (FDM Best Practice), 리셀러 AdvancedTek 호스팅 P… | 제조사 | https://advancedtek.com/wp-content/uploads/2018/12/Designing-for-FDM-Production-Parts-EN-Best-Practice.pdf |
| Stratasys — FDM Best Practice: Assemblies (pdftotext 로 원문 확인) | 제조사 | https://www.stratasys.com/siteassets/3dlc/high-school/fdm_bestpractice_assemblies.pdf |
| Stratasys — FDM Design Guidelines (Part Design for FDM) | 제조사 | https://www.stratasys.com/siteassets/sdm/resources/design-guidelines/fdm/fdm_design_guidelines_2017-1.pdf |
| Tri-Star Industries — Threaded Inserts for Plastics 카탈로그 (pdftotext 로 원문 확인) | 제조사 | https://cdn.thomasnet.com/ccp/01002084/42443.pdf |
| Zortrax Support — Tips for Modeling Custom 3D Parts | 제조사 | https://support.zortrax.com/tips-for-modeling-3d-parts/ |
| 3D Printing Professor — Designing with supports in mind and the YHT rule (2014) | ⚠️커뮤니티 | https://www.3dpprofessor.com/2014/05/15/3d-printing-tip-designing-with-supports-in-mind-and-the-yht-rule/ |
| Bambu Lab Wiki — Layer height (원문 접근 실패) | ⚠️커뮤니티 | https://wiki.bambulab.com/en/software/bambu-studio/layer-height |
| Bambu Lab Wiki — XY hole/contour compensation (원문 접근 실패) | ⚠️커뮤니티 | https://wiki.bambulab.com/en/software/bambu-studio/xy-hole-contour-compensation |
| Creative3DP Tools — Press-Fit Tolerances for 3D Printing | ⚠️커뮤니티 | https://tools.creative3dp.com/blog/press-fit-tolerances-3d-printing/ |
| Hackaday — Testing Various Ways To Waterproof FDM Printed Parts (원 시험자: Half-Baked-Resear… | ⚠️커뮤니티 | https://hackaday.com/2026/05/30/testing-various-ways-to-waterproof-fdm-printed-parts/ |
| HydraRaptor (nophead) — Horiholes | ⚠️커뮤니티 | https://hydraraptor.blogspot.com/2020/07/horiholes_36.html |
| Journal of Manufacturing Processes — Investigation of the fastening behavior of self-tapp… | ⚠️커뮤니티 | https://www.sciencedirect.com/science/article/abs/pii/S1526612522005370 |
| Mititelu 외, Investigation of the Critical Overhang Angle in Fused Filament Fabrication Te… | ⚠️커뮤니티 | https://onlinelibrary.wiley.com/doi/full/10.1002/masy.70376 |
| PartWork.ai Blog — Ribs and Gussets for Stiffness | ⚠️커뮤니티 | https://www.partwork.ai/blog/ribs-and-gussets-for-stiffness/ |
| UltiMaker — Design for FFF 3D printing: Maximize your success | ⚠️커뮤니티 | https://ultimaker.com/learn/design-for-fff-3d-printing-maximize-your-success/ |


---

## 9. ⚠️ 이 조사가 뒤집은 것 — 앞서 드린 조언 정정

이번 조사에서 **제가 이전에 근거로 제시했던 규칙 몇 개가 FDM 출처가 없다는 것**이 드러났습니다.

### 9-1. `R ≥ 0.5 × 두께` 최소 필렛 규칙 — **FDM 출처 없음**

> **R ≥ 0.5 × 두께 최소 필렛 규칙은 FDM 출처를 전혀 찾지 못했다.**
> 확인된 출처는 **Protolabs 사출성형 페이지**이며, 근거가 **용융 수지 유동·잔류응력**이라
> **FDM에 물리적으로 해당하지 않는다.**
> — 조사 결과 `geometry` 갈래 gaps

제가 앞서 "플라스틱 설계 가이드에서 R/T ≥ 0.5를 권장한다"고 말씀드렸는데,
**그 "플라스틱"은 사출성형을 뜻했습니다.** FDM에 그대로 적용할 근거가 없습니다.

**다만 응력집중 자체는 여전히 유효합니다** — `Kt`는 [기하학만으로 결정](07-dataset.md)되고 재질·공정과 무관하기 때문입니다.
워크벤치의 Noda 공식 계산은 그대로 쓸 수 있습니다. **바뀌는 것은 "0.5라는 숫자의 권위"뿐입니다.**

### 9-2. 필렛·챔퍼의 FDM 강도 영향 — **실험 데이터 없음**

> **필렛/챔퍼가 FDM 파트 강도에 미치는 영향을 정량화한(응력집중계수 Kt, 파단하중 비교)
> FDM 전용 실험 데이터를 찾지 못했다. 확인된 Kt 논의는 모두 사출성형 문헌이다.**

워크벤치의 Kt 계산은 **Noda의 탄성론 해**이고, FDM 부품에서 실측 검증된 바가 없습니다.
[07-dataset.md](07-dataset.md)에 기록한 대로, FDM 노치 피로 실측([PMC12787623](https://pmc.ncbi.nlm.nih.gov/articles/PMC12787623/))에서는
**Kf가 1.124–1.155로 이론 Kt보다 훨씬 낮게** 나왔습니다 — 저자는 "미세 기공이 기하학적 응력집중을 압도"한다고 설명합니다.
**즉 FDM에서는 이론 Kt를 그대로 쓰면 과도하게 보수적일 수 있습니다.**

### 9-3. "배치 방향 바꾸면 인장강도 30–50 % 향상" — **1차 출처 확인 실패**

> 이 문구가 여러 검색 요약에 반복 등장했으나, **1차 출처(제조사·뷰로·논문) 어디에서도 원문 확인에 실패**했다.
> **SEO 블로그에서 재생산된 수치**로 보인다.

방향이 강도를 크게 바꾼다는 것 자체는 [우리 실측 데이터](07-dataset.md)로 확인됩니다
(비강도 XY 31,785 vs XZ 13,284 N·m/kg = **2.39배**). 다만 **"30–50 %"라는 특정 숫자는 근거가 없습니다.**

### 9-4. 리브 두께 `벽의 50–60 %` — 사출 규칙 (기존 판단 유지)

이건 제가 이미 맞게 말씀드렸고, 이번 조사가 **재확인**했습니다.
싱크마크 방지용 사출 규칙이며 FDM엔 해당 없습니다 → §3-X 참조.

---

## 10. 이 프로젝트(PLA 비공기압 휠, 휠당 50 kg, 실내)에 바로 쓸 것

| 항목 | 적용 | 절 |
|---|---|---|
| **최소 벽 두께** | 압출선 **2줄 이상**, 0.4 mm 노즐이면 **0.8–0.9 mm**. 벽 두께를 **선폭 정수배**로 | §1 |
| **빌드 방향** | 스포크 굽힘 주응력이 **XY 층 평면**에 오도록. upright/flat 인장비는 문헌 3편이 **4.16× / 1.56× / 1.08× 로 갈린다** — 설계는 최악값(11.5/47.8 = 0.241)을 쓴다 | §4-C · [07 §9-D](07-dataset.md) |
| **부품 분할** | 320 mm 톱니 부품처럼 긴 것은 분할 검토. **단 "몇 mm 이상이면 분할" 정량 임계값은 확보 실패** | §4, §7 |
| **바닥 챔퍼** | 엘리펀트풋·워핑 대응. **단 값이 출처마다 충돌** → §2-C | §2 |
| **거싯** | FDM은 **벽 두께와 같게 또는 더 두껍게**. 사출 규칙(50–60 %) 쓰지 말 것 | §3, §3-X |
| **열삽입 인서트** | 홀 지름 = 인서트 OD의 **98 %** (Hydra Research). **나사 규격별 표는 확보 실패** | §5, §7 |
| 접착 | ~~자체 시험 필요~~ → **접착 단독은 불합격이 확정됐다**(D-50, SF 0.90). 트레드는 생성기의 스플라인 인터로킹이 받는다 — 접착은 보조로만. 다른 분할면 접착의 종류별 비교 데이터 부재는 여전 |
| **어닐링** | 온도·시간이 출처마다 충돌하고 **부작용이 더 재현성 있게 확인**됨 → [06](06-analogous-data.md) §6 | §6-C |

### 이 프로젝트에 **쓸 수 없는** 것 (공백)

> ⚠️ **2026-08-14 정정 — 아래 볼트 항목은 낡았습니다.**
> 이 문서(2026-08-10) 이후 **별도 볼트 조사(14에이전트, 반대심문 포함)를 돌려
> FDM PLA 볼트 체결부 데이터를 실제로 확보**했습니다. 결과는 `web/calc.py` 볼트 절과
> `docs/07` 에 있습니다. 요지:
> - 지압 시험규격 **ASTM D5961** 을 FDM PLA 에 적용한 논문 2편 확보
>   (Khosravani doi:10.3390/polym15071660, Hertel doi:10.3390/ma17225394)
> - 좌면 압축식은 **VDI 2230**, 토크-축력은 Bickford 계열
> - **단 그 논문들의 지압강도 60–184 MPa 는 반대심문에서 전부 기각**됐습니다 —
>   극한값·무클램프 핀·이중전단·정적 단조라 설계 허용치가 아닙니다.
>   그래서 허용은 여전히 **크리프 한계 10 MPa** 를 씁니다.
> - 즉 "데이터가 없다"가 아니라 **"데이터는 있는데 설계에 쓸 수 없는 종류였다"** 가 정확합니다.

- **PLA 특화 수치가 거의 없습니다.** 확보한 제조사 가이드는 대부분 ABS/ASA/PC/ULTEM(Stratasys), Onyx/복합재(Markforged) 기준입니다.
- ~~**FDM 볼트 체결부**의 허용 면압·권장 토크·좌면 설계값을 **어느 출처에서도 찾지 못했습니다.**~~
  → **2026-08-14 해소.** 위 정정 참조
- **FDM PLA 셀프태핑·압입**의 정량 시험 데이터가 없습니다.
- **리브로 강성이 얼마나 오르는가** — 최우선 항목이었으나 동일 평판 리브 유무 비교 데이터를 못 찾았습니다.
- ~~반대심문 재실행~~ ✅ **완료** — 2026-08-15 표적 반대심문 + 2026-08-16 D-54/D-55 전수 교차심문 2회로 대체됐다.
