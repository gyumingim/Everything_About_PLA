# 99. 출처 대장

접근일: **2026-07-27** (전 항목 공통)

## 신뢰 등급 정의

| 등급 | 의미 |
|---|---|
| **A** | 피어리뷰 논문, **본문(Results/Table) 직접 확인** |
| **B** | 피어리뷰 논문, **초록만 확인** (페이월로 본문 미확인) |
| **C** | 제조사 공식 문서 (TDS, 기술가이드) |
| **D** | 학회논문집·경진대회 보고서·학위논문 등 |
| **X** | **접근 실패** — 인용 불가 |
| ⚠️ | 커뮤니티(블로그·포럼) — **검증 안 됨**, 근거로 쓰지 말 것 |

---

## A. PLA — 기준 물성

| # | 제목 / 저널 | URL | OA | 등급 | 비고 |
|---|---|---|---|---|---|
| A1 | Effects of Process Parameters on Tensile Properties of 3D-Printed PLA (FDM) | https://pmc.ncbi.nlm.nih.gov/articles/PMC12300564/ | ✅ | **A** | Creality K1, ISO 527-2 Type B, n=3. 회귀식 R²=83.14 %. ⚠️ 파단신율(0.036–0.098 %)은 자릿수 이상 — **사용 금지** |
| A2 | Effect of Porosity and Crystallinity on 3D Printed PLA Properties | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6781044/ | ✅ | **A** | **NatureWorks 4043D**, Ultimaker 3. 기공률 최대 32 %, Tg 65–72 °C |
| A3 | Comparative Analysis of Methods for Determining Young's Modulus in PLA (FDM) | https://pmc.ncbi.nlm.nih.gov/articles/PMC8746243/ | ✅ | **A** | **측정법별 E 비교**(STT/US/IET). 밀도 1.246–1.269 g/cm³ (가스피크노미터). n=5~6 |
| A4 | Analysis of the Impact of Cooling Lubricants on Tensile Properties of FDM PLA / PLA+CF | https://pmc.ncbi.nlm.nih.gov/articles/PMC11315003/ | ✅ | **A** | **Bambu Lab X1C**, 인필 40/60/80/100 % 완전표. ISO 527-2, n=5. ⚠️ 80 % 행 영률 역전 |
| A5 | Mechanical Characterization of **PLA+** Specimens with Different Geometries | https://pmc.ncbi.nlm.nih.gov/articles/PMC12845914/ | ✅ | **A** | ⚠️ **PLA+(eSUN)** — 순수 PLA 아님. ASTM D638 Type IV. **포아송비 0.35** |
| A6 | **Moment 필라멘트 물성표** (Tough PLA / Sonic PLA / TPU95A-HF) | https://en.moment.co.kr/_files/ugd/1e2d82_85664d7b9b20458daf977dfb3ba17946.pdf | — | **C** | ISO 527/178/179/75/306 명시. **XY/Z 이방성 제시**. ⚠️ 시편 제작조건·n·시험기관 미공개, 밀도·직경공차 없음 |
| A7 | Moment 공식 홈페이지 | https://en.moment.co.kr/ | — | **C** | 브랜드 실존 확인. (주)모멘트, 서울 금천구 |
| — | Correlating FDM printing parameters with mechanical properties (IOP) | https://iopscience.iop.org/article/10.1088/2631-8695/ad8c16 | — | **X** | HTML/PDF 모두 본문 추출 실패. 초록 정성 서술만 |

## B. PLA — 이방성 · 층간접착

| # | 제목 / 저널 | URL | OA | 등급 | 비고 |
|---|---|---|---|---|---|
| B1 | **Interlayer bonding has bulk-material strength in extrusion AM** (Allum et al., Additive Manufacturing 2020, DOI 10.1016/j.addma.2020.101297) | http://fullcontrolgcode.com/wp-content/uploads/2020/07/Author-version-Interlayer-bonding-has-bulk-material-strength-in-extrusion-additive-manufacturing-New-understanding-of-anisotropy.pdf | 저자 preprint | **A** | ★ **핵심 반증 논문.** F 63.9 vs Z 59.1 MPa. 인성은 Z가 35.6 %. 기존 논문 4편 재계산 검증 |
| B2 | Strength of PLA Components Fabricated with FDM (Kuznetsov et al., Polymers 2018, 10, 313) | https://d-nb.info/1189583909/34 | ✅ CC BY | **A** | ★ **노즐/레이어 비 r ≥ 2 규칙** (R²=0.958). 무색 필라멘트가 유색보다 강함(78.2 vs 48.8 MPa) |
| — | Advances in interlayer bonding in FDM: a comprehensive review (Virtual & Physical Prototyping 2025) | https://www.tandfonline.com/doi/full/10.1080/17452759.2025.2522951 | — | **X** | **Cloudflare 봇 차단(403).** WebFetch·curl 모두 실패. 초록조차 미확인 |

## C. PLA — 벽 · 인필

| # | 제목 / 저널 | URL | OA | 등급 | 비고 |
|---|---|---|---|---|---|
| C1 | Investigation and Prediction of Tensile/Flexural/Compressive Properties of **Tough PLA** using DSD (Polymers 2023, 15, 4169) | https://pmc.ncbi.nlm.nih.gov/articles/PMC10610866/ | ✅ | **A** | ★ **벽 vs 인필을 정량 비교한 유일한 논문.** ⚠️ 재료가 Tough PLA. 회귀식 수정R²=0.9956 |
| C2 | Influence of Cooling Lubricants and Structural Parameters on FFF PLA / PLA-CF (Polymers 2025) | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12251818/ | ✅ | **A** | ★ **벽 1/2/3개 직접 비교.** ISO 527-2, n=5. 벽 1→3 시 +51 % |
| C3 | Layer combination of similar infill patterns on tensile/compression of 3D printed PLA (Sci Rep 2025, 15:11759) | https://www.nature.com/articles/s41598-025-94446-8 | ✅ | **A** | **패턴 순위 역전** 발견. n=3, 108시편. ⚠️ 종합 수치표 없음(그림만), 벽 개수 언급 없음 |
| C4 | Effect of Infill Density on Tensile and Compressive Behaviors of PLA (IIETA, RCMA 35(1):97-103) | https://www.iieta.org/download/file/fid/160077 | ✅ CC BY | **A** | ⚠️ **수치가 막대그래프로만 제시, 표 없음.** ⚠️ Fig.11 x축과 방법론 불일치(논문 오류). 벽 1.4 mm 고정 |
| C5 | Effect of infill on tensile and flexural strength of 3D printed PLA (Khan et al., IOP Conf. Ser. 429, 012101, 2018) | https://iopscience.iop.org/article/10.1088/1757-899X/429/1/012101 | ✅ CC BY 3.0 | **A** | 패턴별 완전 수치표(드묾). ⚠️ **출력조건·인필밀도 % 자체가 본문에 없음.** ⚠️ E 값(3.27–10.51 GPa)이 타 문헌 대비 과대 — 상대 순위만 사용 |
| — | A Comprehensive Investigation of Infill Geometry Effects (Alzahrani et al., MDPI Polymers 18(1):111) | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12788003/ | 저널은 OA | **X** | PMC reCAPTCHA(3회), MDPI 403, RG 비공개, S2 미러 빈 파일. **초록조차 미확인** |

## D. PLA — 크리프

| # | 제목 / 저널 | URL | OA | 등급 | 비고 |
|---|---|---|---|---|---|
| D1 | **Multi-Response Optimization of Tensile Creep Behavior of PLA 3D Printed Parts** (Waseem et al., Polymers 2020, 12, 2962) | https://pmc.ncbi.nlm.nih.gov/articles/PMC7764475/ | ✅ | **A** | ★★ **25 °C / 15 MPa에서 파단시간 1.18–2.25 h.** ASTM D2990. 회귀식 R²=91/98 % |
| D2 | Short-term Creep Behaviour of Different Polymers Used in AM (Dogan, SV-JME 2022) | https://www.sv-jme.eu/?ns_articles_pdf=%2Fns_articles%2Ffiles%2Fojs30%2F191%2F63073da9a438a.pdf&id=6869 | ✅ CC BY 4.0 | **A** | ★★ **25 °C / 10·20 MPa / 3 h 무파단. 60 °C에서는 10 MPa로도 파단.** ASTM D2990-17. ⚠️ 신장량은 그래프 판독 근사값 |
| D3 | Thermo-Mechanical and Creep Behaviour of PLA/TPU Blends (Polymers 2022, 14, 5276) | https://pmc.ncbi.nlm.nih.gov/articles/PMC9738534/ | ✅ | **A** | ⚠️ **FDM 아님(사출/압축성형).** 시험 40분. Burgers E1=2.53±0.06 GPa, E2=23.4±0.7 GPa |
| **D4** | **Fischbach & Weinberg (2023) — Effect of physical aging on the flexural creep in 3D printed thermoplastic** | https://arxiv.org/abs/2302.11240 | ✅ | **A** | ★★ **상온(20 °C) FDM PLA 굴곡 크리프 컴플라이언스 J(t).** Ultrafuse PLA(BASF). **크리프 계수가 정적 굴곡탄성계수 1860 MPa 의 56 %(1040 MPa)까지 저하.** 170 h 하중 후에도 평형 미도달. Struik 시프트율 μ≈0.72. ⚠️ 의도적 어닐링이 아니라 **물리적 노화(physical aging)** 연구 | **2026-08-13: Table 2 의 Kohlrausch 계수(m, τ) 5행 전부 확보·손계산 검산 완료 → `data.CREEP_J`. 상세 `docs/03` §2-B** |
| — | Enhancing the creep resistance of 3D-printed PLA by heat treatment (ScienceDirect 2025, pii S0997753825002475) | — | — | **X** | **403 구독 필요.** 스니펫에 "HT90(2h) → 47 °C에서 크리프율 1.85배 개선"이 보였으나 **미검증, 채택 안 함**. ← **어닐링 효과 검증이 이 프로젝트의 남은 공백** |
| — | Creep and failure of 3D-printed polymers: infill patterns and densities (pii S1350630725003097) | — | — | **X** | 403. 스니펫상 Tough PLA, UTS 50–90 % |
| — | Tezel/Kovan/Topal (2019, Wiley) / Ye·Yao·Deng PLA-max Burgers (2020, Wiley) | — | — | **X** | 구독 기반 |

## E. PLA — 피로

| # | 제목 / 저널 | URL | OA | 등급 | 비고 |
|---|---|---|---|---|---|
| E1 | **Fatigue Life Assessment of Notched PLA Manufactured Using FDM** | https://pmc.ncbi.nlm.nih.gov/articles/PMC12787623/ | ✅ | **A** | ★★ **저주기 S-N 완전 수치표**(6,101–106,880 cycles). R=0.05, 5 Hz. ASTM D638 Type I |
| E2 | Cyclic Fatigue Failure of Perforated 3D-Printed PLA by Inserted Pin Loading | https://pmc.ncbi.nlm.nih.gov/articles/PMC11595828/ | ✅ | **A** | **래스터각 0° 33.2 vs 90° 15.7 MPa.** R=0.1, 0.5 Hz. ⚠️ S-N은 그림에만, 숫자쌍 없음 |
| E3 | Topology optimization on metamaterial cells for NPT (PLOS ONE) | https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0290345 | ✅ | **A** | **PLA 실물 쿠폰 압축·피로시험**(R=−1, 100 Hz). FE-SEM으로 **층간 약결합이 파손 원인** 실증 |

## F. TPU — 물성

| # | 제목 / 저널 | URL | OA | 등급 | 비고 |
|---|---|---|---|---|---|
| F1 | Yünlü (2026) — Shore 경도·압출기·인필 영향 | https://dergipark.org.tr/en/pub/umagd/article/1855607 | ✅ CC BY-NC-ND | **A** | ★ **70A/80A/95A 직접 비교.** Bambu A1, ASTM D638 Type IV, n=3. **경도가 분산의 79.9–90.5 % 설명**. ⚠️ Table 1은 제조사 데이터시트 평균(실측 아님) |
| F2 | **비공기압 타이어용 TPU 95A** (Polymers 2020, 12, 2492) | https://pmc.ncbi.nlm.nih.gov/articles/PMC7694035/ | ✅ | **A** | ★★ **용도가 가장 가까움.** 34.1±0.8 MPa, 신율 457.4±23 %. 이력손실·굴곡피로 데이터. **저자 경고: 실측 방사강성이 시뮬레이션 대비 60.6 %** |
| F3 | **Filaflex 60A 빌드방향별 이방성** | https://pmc.ncbi.nlm.nih.gov/articles/PMC11766629/ | ✅ | **A** | ★★ **0° ~12 vs 90° 3.09 MPa (4배).** ISO 37/527, n=5, 3속도. 고습 시 공극률 24.9 % |
| F4 | NinjaFlex 벽(0°) vs 인필(±45°) 적층 (MDPI Designs 2673-4591/113/1/19) | https://www.mdpi.com/2673-4591/113/1/19 | ✅ | **A** | ⚠️ **쇼어 경도 미기재.** 벽전용 11.62 vs 인필전용 7.69 MPa(0.9 true strain). 250 °C에서 이방성 감소 |
| F5 | TPU 51A/60A 컨베이어벨트 마모 특성 | https://pmc.ncbi.nlm.nih.gov/articles/PMC12986624/ | ✅ | **A** | ASTM D638 Type V. 온도·레이어수 증가 시 오히려 강도 급감 |
| F6 | Constitutive Model of Hyperelastic TPU (NinjaFlex) | https://pmc.ncbi.nlm.nih.gov/articles/PMC11723214/ | ✅ | **A** | 경도 미기재. E 8.14–19.48 MPa, Mooney-Rivlin 계수 |
| F7 | **BASF Ultrafuse TPU 85A** TDS | https://forward-am.com/material-portfolio/ultrafuse-filaments-for-fused-filaments-fabrication-fff/flexible-filaments/ultrafuse-tpu-85a/ | — | **C** | ★ **XY 34 vs ZX 10 MPa (29 %).** 방향별 정량 비교가 있는 유일한 확실 출처 |
| — | TPU95A Taguchi 최적화 (MDPI Designs 107/1/62) | https://www.mdpi.com/2673-4591/107/1/62 | ✅ | **A** | (파라미터는 확인, 물성표는 403으로 일부 미확인) |
| — | Anisotropic and hyperelastic response of 3D printed TPU (Springer 10.1007/s40964-024-00937-x) | — | — | **X** | **로그인 요구, 완전 차단** |
| — | Mechanical Properties of AM TPU (PMC7767280) | https://pmc.ncbi.nlm.nih.gov/articles/PMC7767280/ | ✅ | **A** | ⚠️ **SLS 공정이며 FDM 아님.** 방향성 경향(Upright 최약)만 참고 |

## G. TPU — 압축 · 에너지흡수

| # | 제목 / 저널 | URL | OA | 등급 | 비고 |
|---|---|---|---|---|---|
| G1 | TPU 98A 격자 에너지흡수·리바운드 (Sci Rep 2026) | https://pmc.ncbi.nlm.nih.gov/articles/PMC12992627/ | ✅ | **A** | **3사이클 RDR 12.16–24.66 %, SDR 43–114 %.** GB/T 1041-2008. ⚠️ n 미명시 |
| G2 | **TPU 격자 허니콤 vs 자이로이드** (Beloshenko et al., Polymers 2021, 13, 2986) | https://pmc.ncbi.nlm.nih.gov/articles/PMC8433625/ | ✅ | **A** | ★ **압축 E·항복·밀도화 완전표**(허니콤 10.8 / 자이로이드 7.5 MPa). n≥5. ⚠️ **쇼어 경도 미기재**, ASTM/ISO 미인용 |
| G3 | 재사용 가능 TPU 허니콤 에너지흡수 (Polymers 2025, 17, 3035) | https://pmc.ncbi.nlm.nih.gov/articles/PMC12656569/ | ✅ CC BY | **A** | 95A/85A/70A. **SEA 0.91 J/g**, CLE 최대 73.5 %. ⚠️ 압축 수치표 없음(그림만) |
| G4 | CF/TPU Rigid-Elastic 에너지흡수 (Polymers 2025, 17, 1880) | https://pmc.ncbi.nlm.nih.gov/articles/PMC12251667/ | ✅ | **A** | **ISO 7743**, 4사이클/25 % 변형 **잔류변형 < 7 %**(순수 TPU 최저). Elastollan 95A |
| G5 | CNT/TPU 큐브 인필 패턴·밀도 (Sci Rep 2023) | https://pmc.ncbi.nlm.nih.gov/articles/PMC10584865/ | ✅ | **A** | **KS M ISO 604**, 50 % 변형. 80TR 10.12 MPa / 20HN 0.79 MPa |
| G6 | NPT용 PLA/TPU 메타머티리얼 위상최적화 (Polymers 2023, 15, 1927) | https://pmc.ncbi.nlm.nih.gov/articles/PMC10142926/ | ✅ | **A** | TPU 인장 항복 4.1±1.6 MPa, E=12.0±0.6 MPa. **압축·피로 시험 없음**(저자가 "추후 연구"로 명시) |
| G7 | TPU 큐빅 격자 압축거동 (SciELO, Materials Research) | http://www.scielo.br/j/mr/a/bTgwLNzzpVCG4SfPYWmtpvn/?lang=en | ✅ | **A** | ⚠️ 브랜드·경도 미기재, **n=2**(통계적으로 매우 약함), SEA는 상대 % 만 |
| G8 | TPU 자이로이드 vs 지그재그 (OALib) | https://www.scirp.org/pdf/oalibj_2024022614352886.pdf | ✅ CC BY 4.0 | **A** | ⚠️ **압축시험 자체가 없음.** 인장 지그재그 50.82 MPa. ⚠️ 인장에 ISO 178 인용(저자 오류 가능성) |
| G9 | TPU 오제틱 반복압축 Mullins 효과 (RPJ, Emerald) | https://emerald.com/insight/content/doi/10.1108/rpj-07-2022-0226/full/html | ❌ 유료 | **B** | ★ **5사이클, n=30. 1사이클 후 2 mm 영구 높이 손실. 겉보기 E 23.87/28.70 % 감소 후 안정화.** 초록+발췌만 |
| — | TPU 2D 격자 압축거동 (SAGE 2026) | https://journals.sagepub.com/doi/10.1177/14644207251345055 | ❌ | **X** | 페이월(403). 도구가 표를 냈으나 **검증 불가 — 사용 금지** |
| — | Geometry-process-property framework for FDM TPU metamaterials (Sci Rep) | — | ✅ 표방 | **B** | 렌더링 문제로 초록만 |

## H. TPU — 출력 파라미터 (제조사)

| # | 출처 | URL | 등급 | 확보 내용 |
|---|---|---|---|---|
| H1 | **Recreus Filaflex 파라미터** | https://recreus.com/en-en/pages/print-parameters | **C** | ★ **경도별(60A/82A/95A) 온도·리트랙션 정량표.** 유일 |
| H2 | Recreus 흡습 실측 | https://recreus.com/en-en/blogs/learn-with-recreus-1/moisture-vs-flexible-filaments | **C** | ★ **정량 흡습 데이터**(23 °C/50 %RH 8h에 0.28 %) |
| H3 | NinjaTek 출력 가이드 + Cheetah/NinjaFlex TDS | https://ninjatek.com/support/printing-guidelines/ , https://ninjatek.com/wp-content/uploads/Cheetah-TDS.pdf | **C** | ASTM D4060 마모(0.06/0.08 g), extrusion multiplier 1.05 |
| H4 | Polymaker TPU wiki | https://wiki.polymaker.com/the-basics/3d-printing-materials/tpu | **C** | 15–40 mm/s, 팬 20–50 %, 건조 50 °C/24h |
| H5 | Prusa Flexible / Prusament TPU 95A | https://help.prusa3d.com/article/flexible-materials_2057 , https://help.prusa3d.com/article/prusament-tpu-95a-material-guide_899653 | **C** | 30–40 mm/s, 팬 OFF, 건조 60 °C/4h |
| H6 | Bambu Lab TPU 가이드 | https://wiki.bambulab.com/en/knowledge-sharing/tpu-printing-guide | **C** | 좌굴 메커니즘 설명, 85A는 0.6/0.8 mm 노즐 필요 |
| H7 | UltiMaker TPU 가이드 | https://ultimaker.com/learn/printing-with-tpu-best-practices-for-flexible-success/ | **C** | 20–30 mm/s |
| H8 | Fillamentum Flexfill 92A | https://fillamentum.com/collections/flexfill-tpu-flexible-filament/flexfill-tpu-92a/ | **C** | 220–240 / 50–60 °C |
| H9 | 좌굴 메커니즘 논문 (Micromachines 2024) | https://pmc.ncbi.nlm.nih.gov/articles/PMC11123143/ | **A** | ★ **free column length가 좌굴 원인**임을 규명. ⚠️ 대상이 불소엘라스토머(TPU 아님) |
| H10 | SCIRP 속도·온도 최적화 | https://www.scirp.org/journal/paperinformation?paperid=131360 | **A** | **40 mm/s + 235 °C에서 최고 인장강도** |
| ⚠️ | "95A는 20–30 mm/s로 뽑아야 한다" | 다수 블로그 | ⚠️ | **논문 근거 없는 통설.** 실측 논문은 40–90 mm/s에서도 양호 |
| ⚠️ | Direct drive 0.5–2.0 mm / Bowden 최대 15 mm | https://the3dprinterbee.com/how-to-prevent-tpu-stringing-guide/ | ⚠️ | 저자 개인 경험, 검증 데이터 없음 |
| ⚠️ | 최소 벽두께 2.0–3.0 mm | https://mandarin3d.com/blog/wall-thickness-guide-minimum-and-optimal-measurements | ⚠️ | **저자가 스스로 "검증 데이터 아님"이라 명시** |

## I. TPU — 마모 · 피로 (제조사 데이터시트)

| # | 출처 | 등급 | 확보 내용 |
|---|---|---|---|
| I1 | **Covestro Desmopan Product Range** PDF (26p 전체 파싱) | **C** | ★ **경도별 전 그레이드**: ISO 4649 마모 11–80 mm³, ISO 34-1 인열 29–285 kN/m, DIN ISO 815 압축세트 15–61 % |
| I2 | **BASF Elastollan Material Properties** 브로슈어 (52p 파싱) | **C** | 인열 30–270 kN/m, 압축 권장(경질 5 %/연질 10 % 이내) |
| I3 | **Stratasys FDM TPU 92A** 데이터시트 | **C** | ★ **FDM 실물 기준**: ASTM D395 압축세트 **21 %(23 °C/22h)**, ASTM D624 인열 **84.6 kN/m** |
| I4 | Lubrizol Estane 58280 (79A), UL Prospector | **C** | ASTM D3389 마모 45.0 mg, D395 7.8 %, D624 68.6 kN/m |
| I5 | Grayline GP80-TPU (82A) | **C** | ASTM D1044 20 mg |
| I6 | 3D프린팅 vs 압출 시편 마모 비교 (Materials 2025, 18, 1592) | **A** | https://pmc.ncbi.nlm.nih.gov/articles/PMC11990594/ · GOST 23.208-79. ⚠️ **TPU는 시험 대상에 미포함**(PLA 등 8종) |
| ⚠️ | De Mattia 우레탄 굴곡피로 (24h/432,000 cycles) | ⚠️ | 시험기 판매사(NextGen) 마케팅 블로그. **경도 불명, 3자 검증 없음** |
| ⚠️ | TPU 마모 첨가제 152→61 mm³ | ⚠️ | 첨가제 판매업체 블로그. 자체보고, 인증서 없음 |
| — | NinjaFlex/Flexion 자이로이드 반복압축 (Addit. Manuf., DOI 10.1016/j.addma.2021.102555) | **B** | **403 차단.** 1000 cycles, 50 % 변형, 1 Hz, **온도 6.2 °C 상승** — 스니펫 근거 |
| — | **TPU 대 목재/PVC 마찰계수** | — | **찾지 못함.** 캐스터 제조사·특허·논문 다수 검색했으나 정량 수치 부재 |

## J. 비공기압 휠 (NPT)

| # | 제목 / 저널 | URL | OA | 등급 | 실물시험 | 비고 |
|---|---|---|---|---|---|---|
| J1 | Vertical Stiffness Characteristics Based on Spoke Shape of NPT (Appl. Sci. 2021, 11, 2369) | https://www.mdpi.com/2076-3417/11/5/2369 | ✅ CC BY | **A** | ❌ FEA만 | ★ **가장 완전한 하중-처짐표.** 외경 554 mm, 216.7 kN/m. 1000–4500 N |
| J2 | Effect of spoke design and material nonlinearity on NPT stiffness (arXiv 2103.03637) | https://arxiv.org/abs/2103.03637 | ✅ | **A** | ❌ FEA만 | 승용차급. UPTIS가 Tweel 대비 41 % 낮은 강성. PU E=32 MPa |
| J3 | **CF-PET 재진입형 허니콤 NPT** (PMC11053850) | https://pmc.ncbi.nlm.nih.gov/articles/PMC11053850/ | ✅ | **A** | ✅ **실물+FEA** | ISO 604/527/178. 각도 90°→145°시 응력 66 % 감소. ⚠️ 원본 외경 6400 mm의 1:10, 5.5 kN |
| J4 | Design, Properties of NPT — Load Mechanism/Materials (Materials 2025, 18, 1566) | https://www.mdpi.com/1996-1944/18/7/1566 | ✅ | **A** | 리뷰 | ★ **Top-loader vs Bottom-loader 개념.** 스포크 재료 권장 E 10–100 MPa |
| J5 | The Review of Selected NPT Properties (Materials 2025, 18, 4107) | https://www.mdpi.com/1996-1944/18/17/4107 | ✅ | **A** | 리뷰 | 전단밴드 10→20 mm 시 롤링저항 32 %↓. Michelin 특허 US7013939B2, US8104524B2 |
| J6 | Comparative Analysis of NPT Spoke Designs for Off-Road (Geotechnics 2024, 4, 549) | https://www.mdpi.com/2673-7094/4/2/30 | ✅ | **A** | ❌ FEA+SPH | 2/4/6 kN. Modified honeycomb이 하중·속도 변화에 가장 둔감 |
| J7 | Topology optimization on metamaterial cells for NPT (PLOS ONE) | https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0290345 | ✅ | **A** | ✅ **실물 쿠폰** | ★ **PLA FFF 층간 약결합이 파손 원인** FE-SEM 실증 |
| J8 | A Soft Wheel Robotic Cane (Actuators 2026, 15, 232) | — | ✅ | **A** | ✅ | TPU 95A, 스포크 5종. ⚠️ **하중 최대 10 kg — 우리의 1/5~1/50.** 정량 하중-처짐표 없음 |
| J9 | NASA HERC 3D-Printed NPT Wheel (LACCEI 2025) | https://laccei.org/LACCEI2025-Mexico/full-papers/Contribution_1683_final_a.pdf | ✅ | **D** | ❌ FEA만 | **하중 490.5 N/휠 = 정확히 일치.** ⚠️ **처짐 미보고**, 림은 알루미늄 트러스 |
| — | Sardinha et al., NPT **bicycle** tyres with latticed cores by FFF (IMechE Part L 2025) | — | ❌ | **X** | — | **폐쇄접근**(Unpaywall is_oa=false). ← **규모가 가장 가까운 논문. 가장 아쉬운 미확보** |
| — | Sardinha et al., Functionally graded hexagonal honeycomb NPT by FFF | — | ❌ | **X** | — | 폐쇄접근 |
| — | Optimal Design of TPMS-Based NPT Spoke (Springer 2025) | — | ❌ | **B** | — | 초록: "**3개의 소규모 NPT**에 DIC로 힘-변위 조사" |
| — | Experimental investigation of 3D-printed Airless tire (TechRxiv) | — | — | **X** | — | Cloudflare 차단 |
| — | Proper Radial Spokes of NPT by FEA (Springer 2019) | — | ❌ | **X** | — | 검색결과에만: 강성 810.66 N/mm, 실험 대비 오차 9.29 % |

---

## 접근 실패 목록 (재시도 가치 순)

| 우선순위 | 논문 | 왜 필요한가 | 재시도 방법 |
|---|---|---|---|
| **1** | Sardinha et al., **자전거용 NPT** FFF 격자 (IMechE Part L 2025) | **규모가 우리와 가장 가까운 유일한 논문** | 기관 접속, 저자에게 직접 요청 |
| **2** | Enhancing creep resistance of 3D-printed PLA by **heat treatment** (SD 2025) | **어닐링이 크리프를 개선하는지** — 이 프로젝트의 유력 대응책 | 기관 접속 |
| **3** | Optimal Design of TPMS-Based NPT Spoke (Springer 2025) | 소규모 NPT 실물 DIC 측정 | 기관 접속 |
| 4 | Advances in interlayer bonding in FDM 리뷰 (T&F 2025) | 층간접착 강화 기법 총람 | 로그인 브라우저로 수동 |
| 5 | Anisotropic & hyperelastic 3D printed TPU (Springer) | **95A 이방성** — 현재 60A만 확보 | 기관 접속 |
| 6 | MDPI Polymers 18(1):111 인필 형상 (Alzahrani) | 패턴 순위 | 시간 두고 재시도 (reCAPTCHA) |

## 문헌 공백 — 2차 조사(2026-07-28) 후 갱신

2차 조사에서 **인접 영역 대체 자료**를 찾아 9건 중 5건이 해소됐다. 새 출처는 전부 [06-analogous-data.md](06-analogous-data.md)에 URL·등급과 함께 인라인으로 기재했다.

| # | 공백 | 상태 | 해소 근거 |
|---|---|---|---|
| 1 | 50 kg급 소형 휠 하중-처짐 실측 | 🟡 **부분** | 휠체어 NPT 실측(306 N→2.20 mm, 139 N/mm) — [06 §2-1]. 단 휠 지름 610 mm |
| 2 | FDM TPU 압축영구변형 | 🟢 **해소** | Stratasys FDM TPU 92A TDS, ASTM D395 방향별 — [06 §4-1] |
| 3 | 수천~수만 사이클 반복압축 | 🟢 **해소** | IOPscience 10만 사이클 — [06 §4-2]. **결과가 나쁨: 수렴 없이 계속 열화** |
| 4 | TPU 대 실내 바닥 마찰계수 | 🟡 **부분** | 구름저항 확보(목재 0.0042 등) — [06 §5-1]. **미끄럼 마찰은 여전히 없음** |
| 5 | PLA 항복강도 σy | 🟢 **해소** | 0.2 % offset 26–36 MPa, 3편 — [06 §1-1] |
| 6 | 순수 PLA 포아송비 | 🟢 **해소** | DIC 실측 0.20–0.41 — [06 §1-2] |
| 7 | 강도/질량비 | 🟢 **해소** | 인필별 질량효율 + 비인장강도 — [06 §1-3] |
| 8 | TPU 인열강도의 FDM 이방성 | 🔴 **미해소** | 사출/캐스팅 데이터만 존재 |
| 9 | TPU 굴곡피로 경도별 비교 | 🔴 **미해소** | 논문 1–2건뿐 |
| — | 어닐링의 크리프 개선 효과 | 🔴 **판정 불가** | 원문 접근 실패. Unpaywall은 OA라는데 실제로 차단 — [06 §6] |
| **신규** | **PLA 압축탄성계수 ≠ 인장** | ⚠️ **발견 후 2회 정정** | 최종 **인장 2388.8 / 압축 1370.2** (범위 811.1–1521.5). 옛 2515·1445 는 오기 — [07 §7] |

### 2차 조사에서 새로 확보한 핵심 출처 (등급 A)

| 출처 | 확보한 것 | URL |
|---|---|---|
| Gonabadi, Yadav & Bull (IJAMT 2020) **CC BY, PDF 전문** | 방향별 항복강도(45→9 MPa), **DIC 포아송비**(0.20–0.35), 전단계수, 방향별 항복 후 거동 | https://doi.org/10.1007/s00170-020-06138-4 |
| Polymers 2026, 18(2), 158 | **0 % vs 0.2 % offset 항복강도**(6.8 vs 29 MPa) | https://pmc.ncbi.nlm.nih.gov/articles/PMC12845415/ |
| TEM Journal 2020 **CC BY-NC-ND, PDF 전문** | **제조사 5종 항복강도 편차 33 %** | https://www.temjournal.com/content/93/TEMJournalAugust_966_970.pdf |
| PMC6981541 | **인장 2388.8 / 압축 811.1–1521.5 MPa + 굴곡 61.80 (3자 비교, n=6)** | https://pmc.ncbi.nlm.nih.gov/articles/PMC6981541/ |
| PMC12300561 | **인필 질량효율**(100→75 %가 최악) | https://pmc.ncbi.nlm.nih.gov/articles/PMC12300561/ |
| **Sci Rep 2024 (휠체어 NPT)** | **306 N→2.20 mm, 139 N/mm, TPU 스포크 좌굴 220 N, 벽 1.5→2 mm에 파손 405→920 N** | https://pmc.ncbi.nlm.nih.gov/articles/PMC11585612/ |
| **Tomé MSc (IST Lisboa) — 페이월 우회 성공** | **자전거 NPT FFF 실측 강성 63.7–402.9 N/mm**, Tannus Airless 164.89, **FEA 오차 45 %** | https://fenix.tecnico.ulisboa.pt/downloadFile/1407770020547864/Resumo%20%20Alargado_%2096469_Pedro%20Tome%20.pdf |
| **IOPscience (10만 사이클)** | **FDM TPU 95A 강성 −30 %+, 에너지흡수 −50 %+, 수렴 없음** | https://iopscience.iop.org/article/10.1088/2053-1591/add4ce |
| Stratasys FDM TPU 92A TDS | **ASTM D395 상온 18–21 %**, 배치 간 편차 | https://cdn.goengineer.com/tpu_92a_fdm_material_datasheet_blackred.pdf |
| Anderson Development **전문 확인** | 폴리에스터 vs 폴리에테르 압축세트 정량 비교 | https://www.andersondevelopment.com/pdf/PU%20Technical%20Papers-added%2003162021/Study%20of%20Effect%20on%20Compression%20Set.pdf |
| Chua, Fuss & Subic 2010 **OA PDF** | **실내 바닥재별 구름저항**(목재 0.0042 / 리놀륨 0.0061 / 카펫 0.0143) | https://worldwheelchair.rugby/wp-content/uploads/2021/08/Rolling_friction_of_a_rugby_wheelchair.pdf |
| Vigié et al. 2024 (Frontiers) **OA** | 바닥재별 구름저항력 절대값(마루 3.98 N vs 합성 8.20 N) | https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2023.1283035/full |

### 재시도 실패 (2차에서도)

| 논문 | DOI | 비고 |
|---|---|---|
| 어닐링→크리프 (Eur. J. Mech. A/Solids) | 10.1016/j.euromechsol.2025.105813 | ❌ **비-OA 확정 (2026-08-10).** **Elsevier 공식 API 가 `openaccess:false` 응답.** Unpaywall·Semantic Scholar·OpenAlex 의 `is_oa:true` 는 애그리게이터 오류(저널의 hybrid OA 지원 ≠ 이 논문이 OA). **재시도 무의미 — 목록에서 제외** |
| PLA 직교이방성 포아송비 (Prog. Addit. Manuf.) | 10.1007/s40964-024-00753-3 | Unpaywall `is_oa: false` (완전 유료) |
| 인필 SEA/SMR (J. Mater. Eng. Perform.) | 10.1007/s11665-025-12913-9 | Unpaywall `is_oa: false` |
| Sardinha 자전거 NPT (IMechE Part L) | 10.1177/14644207251320835 | SAGE 봇 차단. **단 Tomé 학위논문이 같은 그룹 원시 데이터를 담아 사실상 대체됨** |
| TPMS NPT 스포크 (Springer 2025) | — | 403. 초록: "3개 소규모 NPT에 DIC로 힘-변위 조사" |

## 2026-12-18 비행기 출력 설정 ([12](12-lightweight-airframe-2026-12.md))

| 출처 | 확인 상태 | URL |
|---|---|---|
| 3DLabPrint FAQ | 원문 확인 (제조사 안내, 시험값 아님) | https://3dlabprint.com/faq/ |
| Model Aviation, P1S 비행기 출력 | 원문 확인 (개인 경험, LW-PLA) | https://www.modelaviation.com/article/printing-airplanes-bambu-p1s |
| Bambu 위키 RC 모델 설정 | ❌ HTTP 402, 검색 요약만 | https://wiki.bambulab.com/en/knowledge-sharing/studio-settings-for-rc-models |
| Bambu 위키 자동 냉각 | ❌ HTTP 402, 검색 요약만 | https://wiki.bambulab.com/en/software/bambu-studio/auto-cooling |
| Valenti·Bartolai·Yukish, SFF 2022 (날개 껍질 변형) | 원문 확인 (일반 PLA, 모양 변형만 측정) | https://utw10945.utweb.utexas.edu/sites/default/files/2022/Experimental%20Study%20of%20Wing%20Structure%20Geometry%20to%20M.pdf |
| Šostakaitė 외, Polymers 2024 (LW-PLA 온도) | 원문 확인 (발포 PLA) | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11435237/ |
| Carneiro·Gamboa, RPJ 2019 (날개 리브) | 초록만 확인 | https://doi.org/10.1108/RPJ-02-2018-0044 |
