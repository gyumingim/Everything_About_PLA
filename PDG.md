# 설계 파라미터 의존그래프 (PDG) — 게이트 보고서

> 이 문서와 `outputs/pdg_report.json` 은 **캐시다**. 매 실행 `web/*.py` 를 AST 로
> 다시 읽어 전량 재유도하며, 사람이 손으로 관리하는 입력은
> `web/pdg/registry.json`(무엇이 같은 물리량인가) 하나뿐이다.
> 생성: `python web/pdg/gate.py`

## 그래프 규모

| 노드 | 수 | 엣지 | 수 |
|---|---|---|---|
| const (모듈수준 UPPER 대입) | 121 | defines (module→const) | 121 |
| module (web/*.py, 테스트 제외) | 12 | member_of (const→quantity) | 15 |
| req (requirements.json) | 36 | retires (quantity→폐기값) | 4 |
| check (checks + result_probe) | 73 | verifies (req→check) | 49 |
| quantity (registry 등가클래스) | 12 | evidences (req→const\|module\|artifact) | 91 |
| doc (스캔한 .md) | 20 | ran (check→validation_runs) | 72 |
| fact (문서 앵커 유도값) | 12 | artifact (매니페스트 / 실재) | 12 / 7 |

정적평가 커버리지 **95.9%** (116/121) — `ast.literal_eval` 단독 90.9% 대비 +5.0%p. 그중 수치 스칼라 65개.

실행 4.405s (파싱 0.584s + 평가 0.002s). 무거운 패키지 임포트: **numpy** — fastapi·numpy·scipy 가 깨져도 이 게이트는 돈다.

`content_sha256` = `642037d3b57ed21d8b581ee7229644544fa14d07b20450c6c6030499b8249343`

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
| G6 | verified REQ 의 검사는 이번 런에서 실행됐다 | 19 | 0 | **FAIL** |
| G7 | .py 산문이 인용한 값 = 실제 값 | 0 | 0 | PASS |
| G8 | .md 문서가 인용한 값 = 실제 값 (심볼·폐기값·fact앵커) | 5 | 0 | **FAIL** |
| G9 | 같은 규칙이 여러 함수에 반복되지 않는다 (미수용 반복 수) | 0 | 0 | PASS |

총 위반 **24건**. `--strict` 는 전 게이트 0 을 요구한다.

## 유도값 앵커 (fact)

문서에 박힌 숫자는 반드시 스테일해진다. `<!-- pdg:fact NAME -->값<!-- /pdg -->`
앵커로 두면 이 게이트가 매 실행 대조한다(G8-c). **검증 건수가 코드와 문서 4곳에서
갈렸던 결함**(2026-08-13)이 정확히 이 메커니즘의 부재로 생겼다.

| fact | 유도값 | 출처 |
|---|---|---|
| bom.total_g | 6085 | `run:gate:bom.total_g` |
| bom.total_h | 82.2 | `run:gate:bom.total_h` |
| design.load_n | 490.5 | `const:calc.DESIGN_LOAD_N` |
| design.mass_kg | 50 | `const:calc.DESIGN_MASS_KG` |
| pla.E_compressive | 1370.2 | `const:data.E_COMPRESSIVE` |
| pla.E_tensile | 2388.8 | `const:data.E_TENSILE` |
| pla.creep_limit | 10 | `const:data.CREEP#limit` |
| tests.calc | 294 | `run:suite:test_calc.passed` |
| tests.fea | - | `run:suite:test_fea.passed` |
| tests.parts | 228 | `run:suite:test_parts.passed` |
| tests.total | - | `sum:tests.calc+tests.wheel+tests.parts+tests.fea` |
| tests.wheel | 310 | `run:suite:test_wheel.passed` |

## 위반 상세 (파일::라인)

### G6 — verified REQ 의 검사는 이번 런에서 실행됐다 (19건)

| 위치 | 심볼 | 실측 | 요구 | 사유 |
|---|---|---|---|---|
| `outputs/validation_runs.json` | `req~design-load~1` | gate:pdg: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~constitution-load~1` | gate:pdg: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~creep-stress-limit~1` | suite:test_calc: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~buckling-compressive-E~1` | suite:test_calc: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~buckling-compressive-E~1` | gate:pdg: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~creep-deflection~1` | suite:test_calc: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~creep-deflection~1` | gate:pdg: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~bolt-bearing-only~1` | suite:test_calc: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~bearing-allow-10~1` | suite:test_calc: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~hole-compensation~1` | suite:test_calc: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~single-source-of-truth~1` | gate:pdg: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~prose-matches-code~1` | gate:pdg: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~prose-matches-code~1` | gate:regen: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~derived-cache-deterministic~1` | gate:pdg: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~fea-cross-check~1` | suite:test_fea: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~fea-load-sharing~1` | suite:test_fea: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~interlaminar~1` | suite:test_calc: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~plane-stress-fea~1` | suite:test_fea: FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |
| `outputs/validation_runs.json` | `req~hole-kt~1` | suite:test_calc§구멍 응력집중 — 부품이 한 번도 안 곱하던 계수 (2026-08-15 신설, D-26): FAIL | PASS/PASS* | verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다 |

### G8 — .md 문서가 인용한 값 = 실제 값 (심볼·폐기값·fact앵커) (5건)

| 위치 | 심볼 | 실측 | 요구 | 사유 |
|---|---|---|---|---|
| `HANDOFF.md:4` | `tests.total` | 906 | - | [fact] 앵커값 '906' vs 유도값 'None' |
| `HANDOFF.md:455` | `tests.total` | 906 | - | [fact] 앵커값 '906' vs 유도값 'None' |
| `HANDOFF.md:455` | `tests.fea` | 69 | - | [fact] 앵커값 '69' vs 유도값 'None' |
| `STATUS.md:17` | `tests.fea` | 69 | - | [fact] 앵커값 '69' vs 유도값 'None' |
| `STATUS.md:18` | `tests.total` | 906 | - | [fact] 앵커값 '906' vs 유도값 'None' |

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

`detect.comment_pointing()`: 수치 리터럴 상수인데 주석이 **다른 모듈**을 지목하는 곳 **5건 / 2모듈**. 전부가 중복은 아니다(`0.6 × 640` 같은 유도 근거도 여기 걸린다) — 물리를 아는 사람이 골라 `registry.json` 으로 옮겨라.

| 위치 | 심볼 | 값 | 지목 모듈 | 주석 |
|---|---|---|---|---|
| `web/calc.py:1001` | `CREEP_SIGMA_TEST` | 4.8 | data | 외삽 상한은 문헌(Fischbach & Weinberg 2023)에서 나온 값이라 data 가 진실원천이다. / 2026-08-15 이전 |
| `web/calc.py:1000` | `CREEP_VALID_H` | 24 | data | 외삽 상한은 문헌(Fischbach & Weinberg 2023)에서 나온 값이라 data 가 진실원천이다. / 2026-08-15 이전 |
| `web/calc.py:1433` | `KT_FIT_MARGIN` | 1.06 | fea | ② CST 메시 수렴 부족   ≈ −1.6 %  (nr 16→20→28 에서 Kt_br 1.1610→1.1683→1.1739, / 차분비 |
| `web/calc.py:1461` | `YIELD_MIN` | 26 | data | 허용치 10 MPa(크리프 한계)를 첨두에 대는 것은 이중계상이다: 크리프는 첨두를 / **완화시키는** 기구이고, 하중에는 이미 동하중 |
| `web/parts.py:49` | `E_D_MIN` | 3 | calc | 하중방향 끝면거리 e/D 의 **하한**. `calc.LAYOUT_MIN` 이 ASTM D5961-13 §2.1 을 / 출처로 이미 선언 |

## 증거 포인터 파손

파손 0건 — 모든 REQ 증거 포인터가 실재하는 파일을 가리킨다.

