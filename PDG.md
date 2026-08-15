# 설계 파라미터 의존그래프 (PDG) — 게이트 보고서

> 이 문서와 `outputs/pdg_report.json` 은 **캐시다**. 매 실행 `web/*.py` 를 AST 로
> 다시 읽어 전량 재유도하며, 사람이 손으로 관리하는 입력은
> `web/pdg/registry.json`(무엇이 같은 물리량인가) 하나뿐이다.
> 생성: `python web/pdg/gate.py`

## 그래프 규모

| 노드 | 수 | 엣지 | 수 |
|---|---|---|---|
| const (모듈수준 UPPER 대입) | 114 | defines (module→const) | 114 |
| module (web/*.py, 테스트 제외) | 12 | member_of (const→quantity) | 15 |
| req (requirements.json) | 36 | retires (quantity→폐기값) | 4 |
| check (checks + result_probe) | 73 | verifies (req→check) | 49 |
| quantity (registry 등가클래스) | 12 | evidences (req→const\|module\|artifact) | 91 |
| doc (스캔한 .md) | 20 | ran (check→validation_runs) | 72 |
| fact (문서 앵커 유도값) | 12 | artifact (매니페스트 / 실재) | 12 / 7 |

정적평가 커버리지 **95.6%** (109/114) — `ast.literal_eval` 단독 90.4% 대비 +5.3%p. 그중 수치 스칼라 63개.

실행 4.109s (파싱 0.559s + 평가 0.002s). 무거운 패키지 임포트: **numpy** — fastapi·numpy·scipy 가 깨져도 이 게이트는 돈다.

`content_sha256` = `11b1bc4d57ea1aea4cc5119232c70140d5c0a90a0eec39837ef04991a3e66e88`

이 문서에서 **벽시계(위 실행시간 줄)를 뺀 전량**이 저 해시로 잠겨 있다. 캐시를
지우고 다시 돌리면 해시가 같아야 한다 — 그것이 '이 문서는 진실원천이 아니라
유도 결과'라는 주장의 증명이다. `gate.py --verify-determinism` 이 매번 확인한다.

## 게이트 판정 (래칫: 위반 <= 기준선이면 WARN, 초과하면 FAIL)

| # | 무엇을 세는가 | 위반 | 기준선 | 판정 |
|---|---|---|---|---|
| G1 | 물리량 1개 = 선언 1곳 (초과 선언 사이트 수) | 0 | 0 | PASS |
| G2 | 같은 물리량 = 같은 값 (canonical 과 갈린 멤버 수) | 0 | 0 | PASS |
| G3 | 폐기값이 코드에 남아 있지 않다 | 0 | 0 | PASS |
| G4 | verified REQ 는 검사를 가진다 | 0 | 0 | PASS |
| G5 | 검사 1종에 REQ 가 몰리지 않는다 (<=8) | 0 | 0 | PASS |
| G6 | verified REQ 의 검사는 이번 런에서 실행됐다 | 0 | 0 | PASS |
| G7 | .py 산문이 인용한 값 = 실제 값 | 0 | 0 | PASS |
| G8 | .md 문서가 인용한 값 = 실제 값 (심볼·폐기값·fact앵커) | 0 | 0 | PASS |
| G9 | 같은 규칙이 여러 함수에 반복되지 않는다 (미수용 반복 수) | 0 | 0 | PASS |

총 위반 **0건**. `--strict` 는 전 게이트 0 을 요구한다.

## 유도값 앵커 (fact)

문서에 박힌 숫자는 반드시 스테일해진다. `<!-- pdg:fact NAME -->값<!-- /pdg -->`
앵커로 두면 이 게이트가 매 실행 대조한다(G8-c). **검증 건수가 코드와 문서 4곳에서
갈렸던 결함**(2026-08-13)이 정확히 이 메커니즘의 부재로 생겼다.

| fact | 유도값 | 출처 |
|---|---|---|
| bom.total_g | 6080 | `run:gate:bom.total_g` |
| bom.total_h | 82.1 | `run:gate:bom.total_h` |
| design.load_n | 490.5 | `const:calc.DESIGN_LOAD_N` |
| design.mass_kg | 50 | `const:calc.DESIGN_MASS_KG` |
| pla.E_compressive | 1370.2 | `const:data.E_COMPRESSIVE` |
| pla.E_tensile | 2388.8 | `const:data.E_TENSILE` |
| pla.creep_limit | 10 | `const:data.CREEP#limit` |
| tests.calc | 299 | `run:suite:test_calc.passed` |
| tests.fea | 69 | `run:suite:test_fea.passed` |
| tests.parts | 222 | `run:suite:test_parts.passed` |
| tests.total | 900 | `sum:tests.calc+tests.wheel+tests.parts+tests.fea` |
| tests.wheel | 310 | `run:suite:test_wheel.passed` |

## 위반 상세 (파일::라인)

없음.
## 등가클래스 (registry.json)

| 물리량 | 단위 | canonical | 선언 | 별칭 | 정적값 | 폐기값 |
|---|---|---|---|---|---|---|
| design_mass_kg | kg | `calc.DESIGN_MASS_KG` | 1 | 0 | 50 | - |
| design_load_n | N | `calc.DESIGN_LOAD_N` | 1 | 0 | 490.5 | 245.25 |
| creep_valid_hours | h | `data.CREEP_J` | 1 | 1 | 24 | - |
| pla_E_tensile | MPa | `data.E_TENSILE` | 1 | 0 | 2388.8 | 2515, 2000 |
| pla_E_compressive | MPa | `data.E_COMPRESSIVE` | 1 | 0 | 1370.2 | 1445 |
| creep_design_limit | MPa | `data.CREEP` | 1 | 0 | 10 | - |
| dyn_factor | - | `calc.DYN_FACTOR` | 1 | 0 | 2 | - |
| pla_tg_c | °C | `tpu.PLA_TG_C` | 1 | 0 | 60 | - |
| pla_density | g/cm³ | `data.RHO_PLA` | 1 | 0 | 1.24 | - |
| tpu_density | g/cm³ | `data.RHO_TPU` | 1 | 0 | 1.21 | - |
| yield_min | MPa | `data.YIELD_RANGE` | 1 | 1 | 26 | - |
| edge_distance_min | 배 | `calc.LAYOUT_MIN` | 1 | 1 | 3 | - |

`선언` 은 값을 스스로 정하는 곳, `별칭` 은 canonical 을 (전이적으로) 참조만 하는
곳이다. 중복을 `import`/유도로 바꾸면 선언이 별칭으로 내려가고 G1 이 그만큼 준다.

폐기값 감시는 **청산 증명**이기도 하다: 히트 0 이면 그 값이 코드·문서에서
사라졌다는 것을 매 실행 재확인한 것이다.

## 레지스트리 후보 (사람이 채울 큐 — 자동 등재하지 않는다)

`detect.comment_pointing()`: 수치 리터럴 상수인데 주석이 **다른 모듈**을 지목하는 곳 **8건 / 2모듈**. 전부가 중복은 아니다(`0.6 × 640` 같은 유도 근거도 여기 걸린다) — 물리를 아는 사람이 골라 `registry.json` 으로 옮겨라.

| 위치 | 심볼 | 값 | 지목 모듈 | 주석 |
|---|---|---|---|---|
| `web/calc.py:1001` | `CREEP_SIGMA_TEST` | 4.8 | data | 외삽 상한은 문헌(Fischbach & Weinberg 2023)에서 나온 값이라 data 가 진실원천이다. / 2026-08-15 이전 |
| `web/calc.py:1000` | `CREEP_VALID_H` | 24 | data | 외삽 상한은 문헌(Fischbach & Weinberg 2023)에서 나온 값이라 data 가 진실원천이다. / 2026-08-15 이전 |
| `web/calc.py:1430` | `KT_FIT_MARGIN` | 1.06 | fea | ② CST 메시 수렴 부족   ≈ −1.6 %  (nr 16→20→28 에서 Kt_br 1.1610→1.1683→1.1739, / 차분비 |
| `web/calc.py:1417` | `KT_PIN_C0` | 0.89492 | fea | 핀 하중 Kt(지압응력 기준)의 d/W 2차 적합계수. / `web/fea.py` 평면응력 CST 스윕(d/W 0.08–0.40, e/D |
| `web/calc.py:1417` | `KT_PIN_C1` | 0.47334 | fea | 핀 하중 Kt(지압응력 기준)의 d/W 2차 적합계수. / `web/fea.py` 평면응력 CST 스윕(d/W 0.08–0.40, e/D |
| `web/calc.py:1417` | `KT_PIN_C2` | 4.38396 | fea | 핀 하중 Kt(지압응력 기준)의 d/W 2차 적합계수. / `web/fea.py` 평면응력 CST 스윕(d/W 0.08–0.40, e/D |
| `web/calc.py:1442` | `YIELD_MIN` | 26 | data | 허용치 10 MPa(크리프 한계)를 첨두에 대는 것은 이중계상이다: 크리프는 첨두를 / **완화시키는** 기구이고, 하중에는 이미 동하중 |
| `web/parts.py:49` | `E_D_MIN` | 3 | calc | 하중방향 끝면거리 e/D 의 **하한**. `calc.LAYOUT_MIN` 이 ASTM D5961-13 §2.1 을 / 출처로 이미 선언 |

## 증거 포인터 파손

파손 0건 — 모든 REQ 증거 포인터가 실재하는 파일을 가리킨다.

