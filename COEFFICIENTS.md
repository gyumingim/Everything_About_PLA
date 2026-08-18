# 설계 계수 대장

> **이 문서는 캐시다.** `python coefficients.py` 가 `web/*.py` 를 AST 로 읽어 매 실행
> 재유도한다. 손으로 고치지 마라 — 다음 실행에 덮어써진다. 값을 바꾸려면 코드를,
> 근거를 바꾸려면 **그 상수의 주석**을 고쳐라.

계수 **221개** · 문헌 데이터표 **32개** · 모듈 12개.

## 근거등급 분포

| 등급 | 개수 | 뜻 |
|---|---|---|
| 없음 | 2 | 주석이 없다 — 이 값이 어디서 왔는지 아무도 모른다 |
| 근거없음 | 11 | 주석이 '근거없음/임의'라고 **스스로 밝힌다** |
| 주의 | 19 | 주석에 ⚠️ 경고가 있다 (외삽·스니펫·2차인용·타재료 이식·미실측) |
| 규격 | 80 | 표준·규격 근거 (ASTM/ISO/DIN/VDI/NHTSA) |
| 문헌 | 15 | 논문 출처 (PMC/arXiv/DOI/저자+연도) |
| 유도 | 4 | 다른 상수에서 유도된다 — 자체 값을 정하지 않는다 |
| 미분류 | 90 | 주석은 있으나 위 어느 표시도 없다 |

**근거가 없는 계수 13개** (등급 `없음` + `근거없음`) = 전체의 6 %.
주의(⚠️) 까지 합하면 32개 = 14 % 다.

> 이 비율이 이 프로젝트의 **정직한 충실도 지표**다. 실물 시험이 영구 불가
> (`req~physical-test~1`)이므로 근거는 문헌·유도·규격뿐이고, 그중 어느 것도
> 없는 값이 몇 개인지가 곧 설계가 서 있는 땅의 단단함이다.

## ⚠️ 근거 없는 계수 — 먼저 볼 것

| 심볼 | 값 | 등급 | 위치 | 주석 |
|---|---|---|---|---|
| `calc.DYN_FACTOR` | 2 | 근거없음 | `web/calc.py:1196` | 11.5/47.8 이다. 지압 실측이 아니라 빌려온 값이다 / 사람 탑승 동하중 배수. ⚠️ 근거없음 |
| `calc.LAYOUT_MIN[e2_D.min]` | 3 | 근거없음 | `web/calc.py:1206` | src=W/D ≥ 6 의 절반에서 유도 / grade=⚠️유도값 — 직접 근거 없음 |
| `calc.LAYOUT_MIN[e2_D.rec]` | 3 | 근거없음 | `web/calc.py:1206` | src=W/D ≥ 6 의 절반에서 유도 / grade=⚠️유도값 — 직접 근거 없음 |
| `calc.NUT_POCKET_M` | 0.2 | 근거없음 | `web/calc.py:1198` | ⚠️ 근거없음 (출처 2곳이 4배 차이) |
| `calc.NUT_POCKET_S` | 0.25 | 근거없음 | `web/calc.py:1198` | ⚠️ 근거없음 (출처 2곳이 4배 차이) |
| `calc.VEH_CG_HEIGHT` | 400 | 근거없음 | `web/calc.py:39` | mm — ⚠️ 근거없음 (HANDOFF §13-5 예시값) |
| `calc.VEH_FRONT_FRACTION` | 0.5 | 근거없음 | `web/calc.py:40` | 정지 시 전축 분담률 — ⚠️ 근거없음 (대칭 가정) |
| `calc.VEH_TRACK` | 600 | 근거없음 | `web/calc.py:38` | 차량 제원은 **이 프로젝트에서 확정된 적이 없다.** 아래 기본값은 HANDOFF §13-5 가 / 예시로 든 값이며 ⚠️근 |
| `calc.VEH_WHEELBASE` | 800 | 근거없음 | `web/calc.py:37` | 차량 제원은 **이 프로젝트에서 확정된 적이 없다.** 아래 기본값은 HANDOFF §13-5 가 / 예시로 든 값이며 ⚠️근 |
| `fea.DOF_PER_NODE` | 3 | 없음 | `web/fea.py:43` | *(주석 없음)* |
| `parts.BEARING_FIT` | 0.15 | 근거없음 | `web/parts.py:406` | 시트 구멍 = 외경 + 이 값. ⚠️근거없음(클리어런스 끼움 관행) |
| `parts.ISO_ROTOR_N` | 6 | 없음 | `web/parts.py:2310` | *(주석 없음)* |
| `tpu.NU` | 0.5 | 근거없음 | `web/tpu.py:29` | 포아송비 — 비압축 가정. ⚠️실제 0.46–0.48 (임의) |

이 목록을 줄이는 방법은 두 가지뿐이다: **출처를 찾아 주석에 적거나**,
**다른 상수에서 유도되게 바꾸거나.** 값만 바꾸는 것은 등급을 올리지 못한다.

## 모듈별 전체 대장

### `web/calc.py` (88개)

| 심볼 | 값 | 근거등급 | 행 | 주석 |
|---|---|---|---|---|
| `calc.BEAM_CASES[cant_end.M]` | 1 | 미분류 | 341 | 보 (beam) / ═══════════════════════════════════════════════════════ |
| `calc.BEAM_CASES[cant_end.x_max]` | 0 | 미분류 | 341 | 보 (beam) / ═══════════════════════════════════════════════════════ |
| `calc.BEAM_CASES[cant_udl.x_max]` | 0 | 미분류 | 342 | 보 (beam) / ═══════════════════════════════════════════════════════ |
| `calc.BEAM_CASES[fix_center.x_max]` | 0 | 미분류 | 343 | 보 (beam) / ═══════════════════════════════════════════════════════ |
| `calc.BEAM_CASES[fix_udl.x_max]` | 0 | 미분류 | 344 | 보 (beam) / ═══════════════════════════════════════════════════════ |
| `calc.BEAM_CASES[ss_center.x_max]` | 0.5 | 미분류 | 339 | 보 (beam) / ═══════════════════════════════════════════════════════ |
| `calc.BEAM_CASES[ss_udl.x_max]` | 0.5 | 미분류 | 340 | 보 (beam) / ═══════════════════════════════════════════════════════ |
| `calc.BEARING_REF[sd]` | 1 | 미분류 | 1217 | 참고 상한 — **설계에 쓰지 말 것.** 여유가 얼마나 되는지 보여주는 용도 |
| `calc.BEARING_REF[value]` | 107 | 미분류 | 1217 | 참고 상한 — **설계에 쓰지 말 것.** 여유가 얼마나 되는지 보여주는 용도 |
| `calc.BOLT[M12.d]` | 12 | 규격 | 1184 | M12 — 전륜 스터브 축(D-61 결정 ⑤). 생크 ⌀12 가 6001 내경과 직결된다. / hole 12.5 는 미 |
| `calc.BOLT[M12.hole]` | 12.5 | 규격 | 1184 | M12 — 전륜 스터브 축(D-61 결정 ⑤). 생크 ⌀12 가 6001 내경과 직결된다. / hole 12.5 는 미 |
| `calc.BOLT[M12.nut_m]` | 10.8 | 규격 | 1185 | M12 — 전륜 스터브 축(D-61 결정 ⑤). 생크 ⌀12 가 6001 내경과 직결된다. / hole 12.5 는 미 |
| `calc.BOLT[M12.nut_s]` | 18 | 규격 | 1184 | M12 — 전륜 스터브 축(D-61 결정 ⑤). 생크 ⌀12 가 6001 내경과 직결된다. / hole 12.5 는 미 |
| `calc.BOLT[M12.w_od]` | 24 | 규격 | 1184 | M12 — 전륜 스터브 축(D-61 결정 ⑤). 생크 ⌀12 가 6001 내경과 직결된다. / hole 12.5 는 미 |
| `calc.BOLT[M12.w_t]` | 2.5 | 규격 | 1184 | M12 — 전륜 스터브 축(D-61 결정 ⑤). 생크 ⌀12 가 6001 내경과 직결된다. / hole 12.5 는 미 |
| `calc.BOLT[M3.d]` | 3 | 규격 | 1177 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M3.hole]` | 3.4 | 규격 | 1177 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M3.nut_m]` | 2.4 | 규격 | 1177 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M3.nut_s]` | 5.5 | 규격 | 1177 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M3.w_od]` | 7 | 규격 | 1177 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M3.w_t]` | 0.5 | 규격 | 1177 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M4.d]` | 4 | 규격 | 1178 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M4.hole]` | 4.5 | 규격 | 1178 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M4.nut_m]` | 3.2 | 규격 | 1178 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M4.nut_s]` | 7 | 규격 | 1178 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M4.w_od]` | 9 | 규격 | 1178 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M4.w_t]` | 0.8 | 규격 | 1178 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M5.d]` | 5 | 규격 | 1179 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M5.hole]` | 5.5 | 규격 | 1179 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M5.nut_m]` | 4.7 | 규격 | 1179 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M5.nut_s]` | 8 | 규격 | 1179 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M5.w_od]` | 10 | 규격 | 1179 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M5.w_t]` | 1 | 규격 | 1179 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M6.d]` | 6 | 규격 | 1180 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M6.hole]` | 6.6 | 규격 | 1180 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M6.nut_m]` | 5.2 | 규격 | 1180 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M6.nut_s]` | 10 | 규격 | 1180 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M6.w_od]` | 12 | 규격 | 1180 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.BOLT[M6.w_t]` | 1.6 | 규격 | 1180 | ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트) |
| `calc.COMP_STRENGTH` | 26.87 | 규격 | 1739 | σ_y 는 **압축 강도**를 쓴다. `data.TCF` 의 단주 각주 실측 26.87 MPa — / 네 형상 중 ** |
| `calc.CREEP_SIGMA_TEST` | 4.8 | 문헌 | 1066 | 외삽 상한은 문헌(Fischbach & Weinberg 2023)에서 나온 값이라 data 가 진실원천이다. / 202 |
| `calc.CREEP_VALID_H` 🔒 | 24 | 유도 | 1065 | 외삽 상한은 문헌(Fischbach & Weinberg 2023)에서 나온 값이라 data 가 진실원천이다. / 202 |
| `calc.DESIGN_LOAD_N` 🔒 | 490.5 | 유도 | 26 | 휠 1개 설계하중 [N] = 490.5 |
| `calc.DESIGN_MASS_KG` 🔒 | 50 | 규격 | 24 | 50.0 × 9.81 == 490.5 은 부동소수에서 **정확히** 성립한다(검산 완료). / 표준중력 9.80665  |
| `calc.DYN_FACTOR` 🔒 | 2 | 근거없음 | 1196 | 11.5/47.8 이다. 지압 실측이 아니라 빌려온 값이다 / 사람 탑승 동하중 배수. ⚠️ 근거없음 |
| `calc.END_COND[fixfix.k]` | 0.5 | 문헌 | 427 | 이론 고정-핀은 표에 0.7 로 인쇄돼 있다. tan(x)=x 의 정확한 근은 0.6991556596… / (Yaw 2 |
| `calc.END_COND[fixfix.k_design]` | 0.65 | 문헌 | 427 | 이론 고정-핀은 표에 0.7 로 인쇄돼 있다. tan(x)=x 의 정확한 근은 0.6991556596… / (Yaw 2 |
| `calc.END_COND[fixfree.k]` | 2 | 문헌 | 425 | 이론 고정-핀은 표에 0.7 로 인쇄돼 있다. tan(x)=x 의 정확한 근은 0.6991556596… / (Yaw 2 |
| `calc.END_COND[fixfree.k_design]` | 2.1 | 문헌 | 425 | 이론 고정-핀은 표에 0.7 로 인쇄돼 있다. tan(x)=x 의 정확한 근은 0.6991556596… / (Yaw 2 |
| `calc.END_COND[fixpin.k]` | 0.699 | 문헌 | 426 | 이론 고정-핀은 표에 0.7 로 인쇄돼 있다. tan(x)=x 의 정확한 근은 0.6991556596… / (Yaw 2 |
| `calc.END_COND[fixpin.k_design]` | 0.8 | 문헌 | 426 | 이론 고정-핀은 표에 0.7 로 인쇄돼 있다. tan(x)=x 의 정확한 근은 0.6991556596… / (Yaw 2 |
| `calc.END_COND[pinned.k]` | 1 | 문헌 | 424 | 이론 고정-핀은 표에 0.7 로 인쇄돼 있다. tan(x)=x 의 정확한 근은 0.6991556596… / (Yaw 2 |
| `calc.END_COND[pinned.k_design]` | 1 | 문헌 | 424 | 이론 고정-핀은 표에 0.7 로 인쇄돼 있다. tan(x)=x 의 정확한 근은 0.6991556596… / (Yaw 2 |
| `calc.G_ACC` | 9.81 | 규격 | 25 | 50.0 × 9.81 == 490.5 은 부동소수에서 **정확히** 성립한다(검산 완료). / 표준중력 9.80665  |
| `calc.HOLE_A` | 0.1067 | 미분류 | 1197 | 11.5/47.8 이다. 지압 실측이 아니라 빌려온 값이다 / Δ(h) = a + b·h [mm], R²=0.9908 |
| `calc.HOLE_B` | 1.2 | 미분류 | 1197 | 11.5/47.8 이다. 지압 실측이 아니라 빌려온 값이다 / Δ(h) = a + b·h [mm], R²=0.9908 |
| `calc.ILSS` | 11.4 | 문헌 | 1199 | 층간전단강도 [MPa]. Reverte 2020 Flat, ASTM D2344 |
| `calc.KT_FIT_MARGIN` | 1.06 | 미분류 | 1517 | ② CST 메시 수렴 부족   ≈ −1.6 %  (nr 16→20→28 에서 Kt_br 1.1610→1.1683→1.1 |
| `calc.KT_OPEN_BASE` | 2 | 미분류 | 1495 | 개방구멍 Heywood 유한폭 근사의 계수 — Kt_net = 2 + (1 − d/W)³ |
| `calc.KT_OPEN_MARGIN` | 1.05 | 미분류 | 1551 | 개방구멍 Kt 에 얹는 여유. Heywood 는 **긴 띠판** 해라 연단거리가 짧으면 / 낮게 나온다 — 실제 부품( |
| `calc.KT_PIN_A` | 1.966 | 미분류 | 1508 | 연단거리 보정 — e/D 가 짧으면 전단아웃 쪽으로 흘러 첨두가 올라간다. / g(e/D) = 1 + A·exp(−B· |
| `calc.KT_PIN_B` | 1.1229 | 미분류 | 1508 | 연단거리 보정 — e/D 가 짧으면 전단아웃 쪽으로 흘러 첨두가 올라간다. / g(e/D) = 1 + A·exp(−B· |
| `calc.KT_PIN_C0` | 0.89492 | 미분류 | 1504 | **적합을 만든 그 6점에서는** 0.34 % 이내지만, 그 사이와 다른 e/D 에서는 / 더 벌어진다 — 실측 최대  |
| `calc.KT_PIN_C1` | 0.47334 | 미분류 | 1504 | **적합을 만든 그 6점에서는** 0.34 % 이내지만, 그 사이와 다른 e/D 에서는 / 더 벌어진다 — 실측 최대  |
| `calc.KT_PIN_C2` | 4.38396 | 미분류 | 1504 | **적합을 만든 그 6점에서는** 0.34 % 이내지만, 그 사이와 다른 e/D 에서는 / 더 벌어진다 — 실측 최대  |
| `calc.KT_PIN_CLEARANCE` | 1.21 | 미분류 | 1533 | 첨두가 이동하므로 **바이패스가 있는 부품에서는** 두 첨두가 벌어져 상쇄된다 / (너클 실측 포락 1.014). 그런 |
| `calc.KT_PIN_ED_MIN` | 1.5 | 미분류 | 1537 | 적합이 유효한 범위. 밖에서는 외삽하지 않고 거부한다. |
| `calc.K_DIR_PARA` | 0.241 | 문헌 | 1194 | **처방(T_max) 계산용 하한.** T = K·F·d 에서 F = T/(K·d) 이므로 같은 토크로 / 생기는 축력 |
| `calc.K_TORQUE` | 0.2 | 규격 | 1188 | 토크계수. VDI 2230 역산 0.186–0.192 를 올림. 강-강 좌면 |
| `calc.K_TORQUE_LOW` | 0.186 | 미분류 | 1193 | **처방(T_max) 계산용 하한.** T = K·F·d 에서 F = T/(K·d) 이므로 같은 토크로 / 생기는 축력 |
| `calc.LAYOUT_MIN[W_D.min]` 🔒 | 6 | 규격 | 1208 | src=ASTM D5961-13 §2.1 / grade=규격-원문확인 |
| `calc.LAYOUT_MIN[W_D.rec]` 🔒 | 6 | 규격 | 1208 | src=ASTM D5961-13 §2.1 / grade=규격-원문확인 |
| `calc.LAYOUT_MIN[e1_D.min]` 🔒 | 3 | 미분류 | 1203 | 배치 최소비. 항목마다 근거 강도가 다르다 — grade 를 반드시 같이 보여줄 것 |
| `calc.LAYOUT_MIN[e1_D.rec]` 🔒 | 5 | 미분류 | 1203 | 배치 최소비. 항목마다 근거 강도가 다르다 — grade 를 반드시 같이 보여줄 것 |
| `calc.LAYOUT_MIN[e2_D.min]` 🔒 | 3 | 근거없음 | 1206 | src=W/D ≥ 6 의 절반에서 유도 / grade=⚠️유도값 — 직접 근거 없음 |
| `calc.LAYOUT_MIN[e2_D.rec]` 🔒 | 3 | 근거없음 | 1206 | src=W/D ≥ 6 의 절반에서 유도 / grade=⚠️유도값 — 직접 근거 없음 |
| `calc.LAYOUT_MIN[p1_D.min]` 🔒 | 4 | 주의 | 1210 | src=ASCE Pre-Standard LRFD Pultruded FRP 2010 s_min = 4d / grade=⚠ |
| `calc.LAYOUT_MIN[p1_D.rec]` 🔒 | 4 | 주의 | 1210 | src=ASCE Pre-Standard LRFD Pultruded FRP 2010 s_min = 4d / grade=⚠ |
| `calc.NET_TENSION_REF[value]` | 29.96 | 문헌 | 1224 | cond=Khosravani D=12: 3595 N / ((36−12)×5). PLA 유일의 net-tension 파괴 |
| `calc.NUT_POCKET_M` | 0.2 | 근거없음 | 1198 | ⚠️ 근거없음 (출처 2곳이 4배 차이) |
| `calc.NUT_POCKET_S` | 0.25 | 근거없음 | 1198 | ⚠️ 근거없음 (출처 2곳이 4배 차이) |
| `calc.SIZING_SF_TARGET` | 1.2 | 미분류 | 1700 | 목표를 문턱과 **같은 값**으로 묶는다 — 두 곳이 갈리면 또 어긋난다. |
| `calc.UNDERCUT_MIN_TEETH` | 17 | 미분류 | 913 | 20° 압력각 full-depth 인벌류트의 **언더컷 개시 잇수**. 이보다 적으면 커터가 / 이뿌리를 파고들어 실제 |
| `calc.VEH_CG_HEIGHT` | 400 | 근거없음 | 39 | mm — ⚠️ 근거없음 (HANDOFF §13-5 예시값) |
| `calc.VEH_FRONT_FRACTION` | 0.5 | 근거없음 | 40 | 정지 시 전축 분담률 — ⚠️ 근거없음 (대칭 가정) |
| `calc.VEH_TRACK` | 600 | 근거없음 | 38 | 차량 제원은 **이 프로젝트에서 확정된 적이 없다.** 아래 기본값은 HANDOFF §13-5 가 / 예시로 든 값이며 |
| `calc.VEH_WHEELBASE` | 800 | 근거없음 | 37 | 차량 제원은 **이 프로젝트에서 확정된 적이 없다.** 아래 기본값은 HANDOFF §13-5 가 / 예시로 든 값이며 |
| `calc.YIELD_MIN` 🔒 | 26 | 유도 | 1545 | 허용치 10 MPa(크리프 한계)를 첨두에 대는 것은 이중계상이다: 크리프는 첨두를 / **완화시키는** 기구이고, 하 |

### `web/data.py` (35개)

| 심볼 | 값 | 근거등급 | 행 | 주석 |
|---|---|---|---|---|
| `data.ANOVA[optimum_ts]` | 53.26 | 문헌 | 259 | source=Khmissi et al. 2026, Int J Adv Manuf Technol / cond=Taguchi |
| `data.COLOR_CONFLICT[gao_mean.cs]` | 56.48 | 미분류 | 328 | note=브랜드(REC vs eSUN)와 시험법(굽힘 vs 인장)이 달라 단정 불가. '구조 부재는 무착색' 권고는 근 |
| `data.COLOR_CONFLICT[gao_mean.fs]` | 61.29 | 미분류 | 328 | note=브랜드(REC vs eSUN)와 시험법(굽힘 vs 인장)이 달라 단정 불가. '구조 부재는 무착색' 권고는 근 |
| `data.COLOR_CONFLICT[gao_mean.ts]` | 47.89 | 미분류 | 328 | note=브랜드(REC vs eSUN)와 시험법(굽힘 vs 인장)이 달라 단정 불가. '구조 부재는 무착색' 권고는 근 |
| `data.CREEP[limit]` 🔒 | 10 | 미분류 | 185 | ── 8. 설계 한계 ────────────────────────────────────────────────────── |
| `data.CREEP[rupture_stress]` 🔒 | 15 | 미분류 | 186 | 이 응력에서 파단 실측 [MPa] |
| `data.CREEP_J[long_term.creep_modulus]` 🔒 | 1040 | 미분류 | 394 | 논문 장기 실측 — 모델과 기준선이 달라 직접 대조 불가 (아래 limits 참조) |
| `data.CREEP_J[long_term.hours]` 🔒 | 170 | 미분류 | 394 | 논문 장기 실측 — 모델과 기준선이 달라 직접 대조 불가 (아래 limits 참조) |
| `data.CREEP_J[long_term.static_flexural]` 🔒 | 1860 | 미분류 | 394 | 논문 장기 실측 — 모델과 기준선이 달라 직접 대조 불가 (아래 limits 참조) |
| `data.CREEP_J[sigma_test]` 🔒 | 4.8 | 미분류 | 382 | MPa |
| `data.CREEP_J[temp_test]` 🔒 | 20 | 미분류 | 383 | °C |
| `data.CREEP_J[valid_hours]` 🔒 | 24 | 미분류 | 395 | 논문 장기 실측 — 모델과 기준선이 달라 직접 대조 불가 (아래 limits 참조) / 이 이상은 외삽 금지 |
| `data.DIRECTION[ilss.sd]` | 2.5 | 규격 | 296 | cond=Flat only, ASTM D2344, 1 mm/min |
| `data.DIRECTION[ilss.value]` | 11.4 | 규격 | 296 | cond=Flat only, ASTM D2344, 1 mm/min |
| `data.E_COMPRESSIVE` 🔒 | 1370.2 | 주의 | 173 | ⚠️ 2026-08-10 정정: 이전 버전의 E_TENSILE=2515 / E_COMPRESSIVE=1445 는 오기였 |
| `data.E_TENSILE` 🔒 | 2388.8 | 주의 | 172 | ⚠️ 2026-08-10 정정: 이전 버전의 E_TENSILE=2515 / E_COMPRESSIVE=1445 는 오기였 |
| `data.FATIGUE[limit_pct]` | 60 | 미분류 | 204 | UTS 대비 채택 한계 [%] |
| `data.FATIGUE[uts_smooth]` | 37.23 | 주의 | 211 | (OA, PMC12787623) Table 4 — 평활시편 YZ 방향 평균 37.234 MPa (n=3, 37.134~ |
| `data.INTERACTION[coefficient]` | 0.6705 | 주의 | 339 | source=Deniz et al. 2026, Int J Adv Manuf Technol / cond=D-optimal |
| `data.NOZZLE_LAYER[color_effect.black]` | 48.8 | 미분류 | 95 | ── 4. 노즐/레이어 비 [4] ─────────────────────────────────────────────── |
| `data.NOZZLE_LAYER[color_effect.natural]` | 78.2 | 미분류 | 95 | ── 4. 노즐/레이어 비 [4] ─────────────────────────────────────────────── |
| `data.NOZZLE_LAYER[color_effect.ratio]` | 1.6 | 미분류 | 95 | ── 4. 노즐/레이어 비 [4] ─────────────────────────────────────────────── |
| `data.NOZZLE_LAYER[penalty_coef]` | 58.19 | 미분류 | 73 | ── 4. 노즐/레이어 비 [4] ─────────────────────────────────────────────── |
| `data.NOZZLE_LAYER[penalty_exp]` | 1.5 | 미분류 | 74 | ── 4. 노즐/레이어 비 [4] ─────────────────────────────────────────────── |
| `data.NOZZLE_LAYER[r2]` | 0.958 | 미분류 | 75 | ── 4. 노즐/레이어 비 [4] ─────────────────────────────────────────────── |
| `data.POISSON` | 0.33 | 주의 | 181 | doi:10.1007/s00170-020-06138-4 (OA) Table 5 — DIC · ASTM D638 Type |
| `data.REGRESSION[coef.infill]` | 0.3465 | 미분류 | 61 | ── 3. 회귀식 [3] ──────────────────────────────────────────────────── |
| `data.REGRESSION[coef.layer]` | -17.9 | 미분류 | 61 | ── 3. 회귀식 [3] ──────────────────────────────────────────────────── |
| `data.REGRESSION[coef.line_w]` | -10.3 | 미분류 | 61 | ── 3. 회귀식 [3] ──────────────────────────────────────────────────── |
| `data.REGRESSION[coef.speed]` | 0.009 | 미분류 | 61 | ── 3. 회귀식 [3] ──────────────────────────────────────────────────── |
| `data.REGRESSION[const]` | 18.9 | 미분류 | 60 | ── 3. 회귀식 [3] ──────────────────────────────────────────────────── |
| `data.REGRESSION[r2]` | 83.14 | 미분류 | 63 | ── 3. 회귀식 [3] ──────────────────────────────────────────────────── |
| `data.RHO_PLA` 🔒 | 1.24 | 주의 | 128 | ⚠️ **제조사 공칭값이고 실측이 아니다.** 실제 출력물은 인필·벽수·보이드 때문에 / 이 값보다 가볍다. 질량은 * |
| `data.RHO_TPU` 🔒 | 1.21 | 주의 | 129 | ⚠️ **제조사 공칭값이고 실측이 아니다.** 실제 출력물은 인필·벽수·보이드 때문에 / 이 값보다 가볍다. 질량은 * |
| `data.WALL_REF` | 2 | 미분류 | 55 | 배율 정규화 기준 (인필 데이터셋의 벽 개수가 미기재라 2겹을 기준으로 삼음) |

### `web/fea.py` (2개)

| 심볼 | 값 | 근거등급 | 행 | 주석 |
|---|---|---|---|---|
| `fea.COND_MAX_DOF` | 400 | 미분류 | 47 | 조건수(cond) 는 SVD 라 O(n³) 이고 상수가 크다. 이 크기 이하에서만 진단용으로 낸다 — / 특이성의 실제 |
| `fea.DOF_PER_NODE` | 3 | 없음 | 43 |  |

### `web/interfaces.py` (2개)

| 심볼 | 값 | 근거등급 | 행 | 주석 |
|---|---|---|---|---|
| `interfaces.AXLE_D` | 12 | 주의 | 38 | ⚠️ 이 값들은 **차량 구성 가정**이다. `bom.QTY` 와 같은 성격으로 확정된 적이 없다. / mm — 베어링 |
| `interfaces.COLUMN_D` | 12 | 주의 | 39 | ⚠️ 이 값들은 **차량 구성 가정**이다. `bom.QTY` 와 같은 성격으로 확정된 적이 없다. / mm — 조향  |

### `web/mesh.py` (2개)

| 심볼 | 값 | 근거등급 | 행 | 주석 |
|---|---|---|---|---|
| `mesh.CHORD_TOL` | 0.1 | 미분류 | 708 | 이 값이 선언돼 있어야 `parts_export` 가 "빌더가 선언한 치수 vs STL 실측"을 / 대조할 때 **허용 |
| `mesh.WELD` | 0.001 | 미분류 | 25 | 정점 병합 격자. 0.001 mm — FDM 노즐 0.4 mm 의 1/400 이라 형상에 영향 없다. |

### `web/parts.py` (53개)

| 심볼 | 값 | 근거등급 | 행 | 주석 |
|---|---|---|---|---|
| `parts.BEARINGS[6000.id]` | 10 | 규격 | 396 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6000.od]` | 26 | 규격 | 396 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6000.w]` | 8 | 규격 | 396 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6001.id]` | 12 | 규격 | 397 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6001.od]` | 28 | 규격 | 397 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6001.w]` | 8 | 규격 | 397 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6002.id]` | 15 | 규격 | 398 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6002.od]` | 32 | 규격 | 398 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6002.w]` | 9 | 규격 | 398 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6003.id]` | 17 | 규격 | 399 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6003.od]` | 35 | 규격 | 399 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6003.w]` | 10 | 규격 | 399 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6004.id]` | 20 | 규격 | 400 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6004.od]` | 42 | 규격 | 400 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6004.w]` | 12 | 규격 | 400 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[608.id]` | 8 | 규격 | 395 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[608.od]` | 22 | 규격 | 395 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[608.w]` | 7 | 규격 | 395 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6201.id]` | 12 | 규격 | 401 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6201.od]` | 32 | 규격 | 401 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6201.w]` | 10 | 규격 | 401 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6202.id]` | 15 | 규격 | 402 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6202.od]` | 35 | 규격 | 402 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6202.w]` | 11 | 규격 | 402 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6203.id]` | 17 | 규격 | 403 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6203.od]` | 40 | 규격 | 403 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6203.w]` | 12 | 규격 | 403 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6204.id]` | 20 | 규격 | 404 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6204.od]` | 47 | 규격 | 404 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARINGS[6204.w]` | 14 | 규격 | 404 | 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭) |
| `parts.BEARING_FIT` | 0.15 | 근거없음 | 406 | 시트 구멍 = 외경 + 이 값. ⚠️근거없음(클리어런스 끼움 관행) |
| `parts.E_D_MIN` 🔒 | 3 | 유도 | 62 | 하중방향 끝면거리 e/D 의 **하한**. `calc.LAYOUT_MIN` 이 ASTM D5961-13 §2.1 을 / |
| `parts.E_STEEL` | 200000 | 미분류 | 1125 | 인쇄: 세 피스 전부 눕혀 한 번 압출(2.5D). 레그 하부 장부만 두께 방향 / **2단**(D-47 다층 합집합) |
| `parts.ISO_ROTOR_BCD` | 44 | 규격 | 2308 | 브레이크 토크 상한 = 바퀴가 잠기는 토크 = μ_타이어·W·R_휠. / 그 이상은 어차피 못 쓴다 — 이걸 설계 토크 |
| `parts.ISO_ROTOR_N` | 6 | 없음 | 2310 |  |
| `parts.KP_POCKET_Z0` | 8 | 미분류 | 1130 | 판 가장자리 → 너트 포켓까지 깊이 |
| `parts.KP_PRY` | 1.5 | 주의 | 1133 | 조인트 볼트 프라잉 계수 (VDI 2230 간이 — ⚠️근거얇음: |
| `parts.KP_SLOT_EXTRA` | 6 | 미분류 | 1131 | 포켓 위 볼트 끝 여유 |
| `parts.KP_TAB_CLEAR` | 0.25 | 미분류 | 1129 | 장부-슬롯 편측 유격 [mm] — INTERLOCK_CLEAR 계열 |
| `parts.KP_TAB_LEN` | 24 | 미분류 | 1126 | mm — 장부 x 길이 |
| `parts.KP_WALL_MIN` | 6 | 미분류 | 1132 | 슬롯 바깥벽 최소 두께 |
| `parts.NEMA[NEMA17.n]` | 4 | 규격 | 665 | NEMA 표준 마운트 패턴 (정사각 볼트 배치, 대변 s / 파일럿 ⌀ / 볼트) |
| `parts.NEMA[NEMA17.pilot]` | 22 | 규격 | 665 | NEMA 표준 마운트 패턴 (정사각 볼트 배치, 대변 s / 파일럿 ⌀ / 볼트) |
| `parts.NEMA[NEMA17.square]` | 31 | 규격 | 665 | NEMA 표준 마운트 패턴 (정사각 볼트 배치, 대변 s / 파일럿 ⌀ / 볼트) |
| `parts.NEMA[NEMA23.n]` | 4 | 규격 | 666 | NEMA 표준 마운트 패턴 (정사각 볼트 배치, 대변 s / 파일럿 ⌀ / 볼트) |
| `parts.NEMA[NEMA23.pilot]` | 38.1 | 규격 | 666 | NEMA 표준 마운트 패턴 (정사각 볼트 배치, 대변 s / 파일럿 ⌀ / 볼트) |
| `parts.NEMA[NEMA23.square]` | 47.14 | 규격 | 666 | NEMA 표준 마운트 패턴 (정사각 볼트 배치, 대변 s / 파일럿 ⌀ / 볼트) |
| `parts.NEMA[NEMA34.n]` | 4 | 규격 | 667 | NEMA 표준 마운트 패턴 (정사각 볼트 배치, 대변 s / 파일럿 ⌀ / 볼트) |
| `parts.NEMA[NEMA34.pilot]` | 73 | 규격 | 667 | NEMA 표준 마운트 패턴 (정사각 볼트 배치, 대변 s / 파일럿 ⌀ / 볼트) |
| `parts.NEMA[NEMA34.square]` | 69.6 | 규격 | 667 | NEMA 표준 마운트 패턴 (정사각 볼트 배치, 대변 s / 파일럿 ⌀ / 볼트) |
| `parts.PLA_CP` | 1800 | 미분류 | 2313 | 정지 에너지 검토용 / J/(kg·K) — PLA 비열(문헌 통상값 1200–2100의 중간) |
| `parts.PRESSURE_ANGLE` | 20 | 규격 | 883 | 인벌류트:  P(t) = r_b · (cos t + t·sin t,  sin t − t·cos t) / 반각:      |
| `parts.WASHER_FENDER_OD` | 25 | 규격 | 2065 | 펜더와셔 외경 [mm] — M6 좌면이 모자랄 때의 처방(D-31). 구 너클 킹핀이 썼고, / 새 너클은 M12 표준 |

### `web/tpu.py` (19개)

| 심볼 | 값 | 근거등급 | 행 | 주석 |
|---|---|---|---|---|
| `tpu.E_SECANT` | 46 | 미분류 | 27 | ── 채택 물성 (반대심문 통과) ──────────────────────────────────────────── /  |
| `tpu.E_SECANT_PARALLEL` | 40.2 | 미분류 | 28 | 평행 하중 하한 (인필 [0/0] Y) |
| `tpu.HARDNESS_STRAIN_RATIO_82A` | 2.2 | 미분류 | 32 | 데이터의 솔리드 이식 — 둘 다 추정 / 같은 응력에서 82A 가 95A 의 2.2배 눌림 |
| `tpu.INTERFACE_INTERLOCK` | 1.32 | 주의 | 58 | 계면 (PLA-TPU) / MPa — 인터로킹 시 (+371 %, ⚠️2차 인용) |
| `tpu.INTERFACE_SHEAR_MIN` | 0.37 | 문헌 | 57 | 계면 (PLA-TPU) / MPa — 직접 계면 최약 실측 (PMC8585249, ISO 1922) |
| `tpu.MULLINS_DERATE` | 0.7 | 주의 | 30 | 반복하중 강성 감가. ⚠️초록 근거(−24~−29 %) + 격자 |
| `tpu.MU_BRAKE_DRY` | 0.24 | 주의 | 59 | 건조 목재 하한 (Yadav 2025, ⚠️40A 캐스팅 PU 이식) |
| `tpu.MU_BRAKE_WET` | 0.13 | 미분류 | 60 | 습윤 PVC 하한 |
| `tpu.MU_DEMAND` | 0.57 | 미분류 | 61 | 계면 수요 산정용 상한 (μs/μk 1.17–1.19 반영) |
| `tpu.NU` | 0.5 | 근거없음 | 29 | 포아송비 — 비압축 가정. ⚠️실제 0.46–0.48 (임의) |
| `tpu.PLATEAU_20PCT[70A]` | 0.06 | 미분류 | 36 | 트레드 인필 20 % 플래토 응력 [MPa] — 이보다 접지압이 크면 즉시 밀도화 |
| `tpu.PLATEAU_20PCT[82A]` | 0.1 | 미분류 | 36 | 트레드 인필 20 % 플래토 응력 [MPa] — 이보다 접지압이 크면 즉시 밀도화 |
| `tpu.PLATEAU_20PCT[88A]` | 0.16 | 미분류 | 36 | 트레드 인필 20 % 플래토 응력 [MPa] — 이보다 접지압이 크면 즉시 밀도화 |
| `tpu.PLATEAU_20PCT[95A]` | 0.24 | 미분류 | 36 | 트레드 인필 20 % 플래토 응력 [MPa] — 이보다 접지압이 크면 즉시 밀도화 |
| `tpu.PLA_TG_C` 🔒 | 60 | 미분류 | 54 | 판정선: 트레드 열이 밴드로 전도되면 PLA 크리프 가속 |
| `tpu.ROLL_B_MM` | 1.194 | 주의 | 39 | 발열 관련 / 구름마찰 팔 길이 b [mm]. ⚠️캐스팅 PU 85A 이식 |
| `tpu.TPU_HDT_UNVERIFIED_C` | 50.3 | 주의 | 53 | ⚠️스니펫만 — 검증 보류. 맞다면 보행속도도 경계 |
| `tpu.TPU_MAX_SERVICE_C` | 100 | 주의 | 52 | 32@3.14 만 실측(PMC9182718), 나머지는 ⚠️스케일 / 제조사 상한 (Ultimaker TDS) |
| `tpu.TPU_SOFTEN_C` | 158 | 주의 | 51 | 32@3.14 만 실측(PMC9182718), 나머지는 ⚠️스케일 / TMA 연화 개시 [°C] (PMC7694035) |

### `web/wheel.py` (19개)

| 심볼 | 값 | 근거등급 | 행 | 주석 |
|---|---|---|---|---|
| `wheel.HUB_RATIO` | 0.45 | 미분류 | 55 | 실제 창은 아래위가 다 막혀 있다: / 위 — 특허 상한 0.50 (FIG. 2A 실시례가 정확히 D_T 33″ / D |
| `wheel.INTERLOCK_CLEAR` | 0.25 | 미분류 | 92 | 홈은 밴드 **구조 두께 바깥에 추가**한다 — 홈 골이 구조 단면이 되도록 / r_band 를 그만큼 안쪽으로 옮긴다 |
| `wheel.INTERLOCK_GROOVE` | 1.2 | 미분류 | 91 | 홈은 밴드 **구조 두께 바깥에 추가**한다 — 홈 골이 구조 단면이 되도록 / r_band 를 그만큼 안쪽으로 옮긴다 |
| `wheel.INTERLOCK_PITCH_MIN` | 9.6 | 미분류 | 93 | mm — 잇 피치 하한 (홈·리브 각 4.8 ≫ 노즐) |
| `wheel.N_EFF_CAP` | 1 | 미분류 | 77 | 설계 범위(⌀150~400 × 폭 20~80 × 하중 245~981 × 스포크 12~48) 전역 최소는 / **1.06 |
| `wheel.OVERLAP` | 0.6 | 미분류 | 35 | 스포크가 허브·밴드에 파고드는 깊이 [mm]. 슬라이서 합집합용. |
| `wheel.SPAN_DOMAIN_BASELINE` | 50 | 문헌 | 1265 | 현재 위반 건수. **줄이는 방향으로만 갱신하라** — 늘면 설계 가능 영역이 / 좁아졌다는 뜻이고, 그건 대개 다른  |
| `wheel.SWEEP_PARAMS[contact_deg.hi]` | 120 | 미분류 | 1174 | 설계 스윕 — 변수 하나를 훑어서 결과가 어떻게 움직이는지 본다. / 어느 값을 고를지는 표 하나보다 곡선 하나가 빠르 |
| `wheel.SWEEP_PARAMS[contact_deg.lo]` | 10 | 미분류 | 1174 | 설계 스윕 — 변수 하나를 훑어서 결과가 어떻게 움직이는지 본다. / 어느 값을 고를지는 표 하나보다 곡선 하나가 빠르 |
| `wheel.SWEEP_PARAMS[hub_ratio.hi]` | 0.75 | 미분류 | 1173 | 설계 스윕 — 변수 하나를 훑어서 결과가 어떻게 움직이는지 본다. / 어느 값을 고를지는 표 하나보다 곡선 하나가 빠르 |
| `wheel.SWEEP_PARAMS[hub_ratio.lo]` | 0.25 | 미분류 | 1173 | 설계 스윕 — 변수 하나를 훑어서 결과가 어떻게 움직이는지 본다. / 어느 값을 고를지는 표 하나보다 곡선 하나가 빠르 |
| `wheel.SWEEP_PARAMS[load.hi]` | 1500 | 미분류 | 1175 | 설계 스윕 — 변수 하나를 훑어서 결과가 어떻게 움직이는지 본다. / 어느 값을 고를지는 표 하나보다 곡선 하나가 빠르 |
| `wheel.SWEEP_PARAMS[load.lo]` | 100 | 미분류 | 1175 | 설계 스윕 — 변수 하나를 훑어서 결과가 어떻게 움직이는지 본다. / 어느 값을 고를지는 표 하나보다 곡선 하나가 빠르 |
| `wheel.SWEEP_PARAMS[od.hi]` | 500 | 미분류 | 1177 | 설계 스윕 — 변수 하나를 훑어서 결과가 어떻게 움직이는지 본다. / 어느 값을 고를지는 표 하나보다 곡선 하나가 빠르 |
| `wheel.SWEEP_PARAMS[od.lo]` | 100 | 미분류 | 1177 | 설계 스윕 — 변수 하나를 훑어서 결과가 어떻게 움직이는지 본다. / 어느 값을 고를지는 표 하나보다 곡선 하나가 빠르 |
| `wheel.SWEEP_PARAMS[spokes.hi]` | 48 | 미분류 | 1172 | 설계 스윕 — 변수 하나를 훑어서 결과가 어떻게 움직이는지 본다. / 어느 값을 고를지는 표 하나보다 곡선 하나가 빠르 |
| `wheel.SWEEP_PARAMS[spokes.lo]` | 4 | 미분류 | 1172 | 설계 스윕 — 변수 하나를 훑어서 결과가 어떻게 움직이는지 본다. / 어느 값을 고를지는 표 하나보다 곡선 하나가 빠르 |
| `wheel.SWEEP_PARAMS[width.hi]` | 100 | 미분류 | 1176 | 설계 스윕 — 변수 하나를 훑어서 결과가 어떻게 움직이는지 본다. / 어느 값을 고를지는 표 하나보다 곡선 하나가 빠르 |
| `wheel.SWEEP_PARAMS[width.lo]` | 15 | 미분류 | 1176 | 설계 스윕 — 변수 하나를 훑어서 결과가 어떻게 움직이는지 본다. / 어느 값을 고를지는 표 하나보다 곡선 하나가 빠르 |

### `web/wheel_fea.py` (1개)

| 심볼 | 값 | 근거등급 | 행 | 주석 |
|---|---|---|---|---|
| `wheel_fea.SEG_PER_PITCH` | 8 | 미분류 | 46 | 밴드 원주를 스포크 피치당 몇 조각으로 자를 것인가. 원환 수렴은 `test_fea.py` §8 에서 / n=256 에 |

🔒 = `web/pdg/registry.json` 의 등가클래스에 등재돼 **PDG 게이트 G1/G2/G3 이 감시**하는 값.

## 문헌 데이터표 (계수가 아니다)

아래는 설계 계수가 아니라 **문헌에서 옮긴 관측 데이터표**다. 계수 대장에서 분리한다 —
펼치면 수백 줄이 되고 '무엇이 설계 입력인가'가 묻힌다.

| 심볼 | 규모 | 위치 |
|---|---|---|
| `calc.CREEP_AGING` | 5행 | `web/calc.py:1056` |
| `calc.DEEP_BEAM_TABLE` | 5행 | `web/calc.py:1799` |
| `calc.KT_PIN_DW` | 2행 | `web/calc.py:1536` |
| `calc.LEWIS_Y` | 24행 | `web/calc.py:894` |
| `data.E_COMPRESSIVE_RANGE` | 2행 | `web/data.py:174` |
| `data.GAPS` | 11행 | `web/data.py:407` |
| `data.IMPACT_HARDNESS` | 2행 | `web/data.py:349` |
| `data.INFILL` | 4행 | `web/data.py:42` |
| `data.MASS_EFF` | 3행 | `web/data.py:100` |
| `data.MATERIAL` | 12행 | `web/data.py:141` |
| `data.OPTIMUM` | 10행 | `web/data.py:358` |
| `data.SPECIFIC_TS` | 9행 | `web/data.py:107` |
| `data.TCF` | 6행 | `web/data.py:160` |
| `data.WALL` | 3행 | `web/data.py:50` |
| `data.YIELD_RANGE` | 2행 | `web/data.py:138` |
| `fea.KT_ARCS` | 3행 | `web/fea.py:998` |
| `fea.KT_BOX_DW` | 7행 | `web/fea.py:989` |
| `fea.KT_BOX_ED` | 4행 | `web/fea.py:990` |
| `fea.KT_BOX_MESH` | 2행 | `web/fea.py:991` |
| `fea.KT_GATE_COARSE` | 2행 | `web/fea.py:886` |
| `fea.KT_GATE_MESH` | 2행 | `web/fea.py:885` |
| `fea.KT_MESH_SERIES` | 3행 | `web/fea.py:900` |
| `parts.KP_BOLT_X` | 2행 | `web/parts.py:1128` |
| `parts.KP_TAB_X` | 2행 | `web/parts.py:1127` |
| `tpu.H_CONV` | 3행 | `web/tpu.py:49` |
| `tpu.K_FDM` | 2행 | `web/tpu.py:40` |
| `tpu.SIGMA_ANCHORS` | 4행 | `web/tpu.py:26` |
| `tpu.TAND_95A_SOLID_10HZ` | 2행 | `web/tpu.py:48` |
| `wheel.SPAN_DOMAIN_N` | 5행 | `web/wheel.py:1258` |
| `wheel.SPAN_DOMAIN_OD` | 8행 | `web/wheel.py:1255` |
| `wheel.SPAN_DOMAIN_P` | 3행 | `web/wheel.py:1257` |
| `wheel.SPAN_DOMAIN_W` | 3행 | `web/wheel.py:1256` |

## 정적 평가 불가 (계수가 아닌 것으로 판정)

AST 정적 평가기가 값을 못 푼 모듈수준 상수다. 대부분 **경로·객체**라 설계 계수가
아니다 — 근거등급 통계에서 빼되 **숨기지는 않는다.** 여기 진짜 수치가 나타나면
그것은 평가기가 못 접는 표현식을 쓴 것이므로 상수 쪽을 단순화해야 한다.

| 심볼 | 위치 | 사유 | 우변 |
|---|---|---|---|
| `main.BASE` | `web/main.py:28` | 미해결 속성 | `Path(__file__).parent` |
| `main.PARTS` | `web/main.py:369` | 별칭 심볼 미상: parts.hub_coupler | `{     "hub_coupler":     (partsmod.hub_coupler, ` |
| `main.STATIC` | `web/main.py:29` | <-main.BASE: 미해결 속성 | `BASE / "static"` |
| `sections.ENABLED` | `web/sections.py:26` | 비지원 노드:Compare | `os.environ.get("PDG_SECTIONS") == "1"` |
| `sections.OUT_DIR` | `web/sections.py:27` | 비허용 호출 | `os.path.join(os.path.dirname(os.path.abspath(__f` |

