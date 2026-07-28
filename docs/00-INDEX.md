# PLA / TPU 구조 설계 자료집 — 목차

수집일: 2026-07-27 · 수집 방법: WebSearch + WebFetch 오픈액세스 전문 정독 (서브에이전트 9개 병렬)

## 이 자료집의 목적

**실내 강당에서 사람이 타는 탈것의 비공기압 휠(NPT)**을 3D 프린팅으로 만들기 위한 재료 근거 수집.
설계 조건은 [../STATUS.md](../STATUS.md) 참조. 요약: 휠당 50 kg+, 실내, 단발성(수 시간), 순수 PLA + TPU.

## 문서

| 파일 | 내용 |
|---|---|
| [01-pla-baseline.md](01-pla-baseline.md) | PLA 기준 물성 (E, UTS, 신율, 밀도) + 이방성·층간접착 |
| [02-pla-infill-wall.md](02-pla-infill-wall.md) | 벽 개수·벽 두께·인필 밀도/패턴이 강도·강성에 미치는 영향 |
| [03-pla-creep-fatigue.md](03-pla-creep-fatigue.md) | 크리프(지속하중)·피로(반복하중) — **이 프로젝트 최대 리스크** |
| [04-tpu.md](04-tpu.md) | TPU 물성·압축거동·출력조건·마모 |
| [05-wheel-design.md](05-wheel-design.md) | 비공기압 휠(NPT) 문헌 + 설계 판단 |
| **[06-analogous-data.md](06-analogous-data.md)** | **2차 조사 — 인접 영역 대체 자료. 공백 9건 중 5건 해소 + 손계산 수정** |
| [99-sources.md](99-sources.md) | 출처 대장 (URL / OA여부 / 신뢰등급 / 접근 실패 기록) |

> ⚠️ **1차 조사(01–05)의 일부 결론이 2차 조사(06)에서 수정되었다.**
> 특히 **TPU 반복압축**([04](04-tpu.md) §3-3 → [06](06-analogous-data.md) §4-2)과
> **좌굴 손계산**([05](05-wheel-design.md) §4 → [06](06-analogous-data.md) §7)은 06을 따를 것.

## 읽는 순서 (설계 판단 흐름)

```
1. 03-pla-creep-fatigue.md  ← 먼저 읽어라. 여기서 프로젝트가 성립하는지 갈린다
       ↓ (크리프 응력 한계 확인)
2. 01-pla-baseline.md       ← 재료 상수 E, σ 확보
       ↓
3. 02-pla-infill-wall.md    ← 벽/인필로 유효 물성 조정
       ↓
4. 05-wheel-design.md       ← 구조 형식 선택, 하중-처짐 계산
       ↓
5. 04-tpu.md                ← 트레드/완충층 재료 결정
```

---

## 이번 조사에서 확인된 핵심 사실 5가지

### 1. PLA 크리프가 이 프로젝트 최대 위험 — 시간 단위로 파단한다

[Waseem et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7764475/) 실측: **25 °C, 15 MPa 정하중에서 파단시간 1.18–2.25시간**.
"대회 몇 시간"이 정확히 이 시간대다. 정적 인장강도(45 MPa)를 보고 설계하면 안 된다.
→ 상세: [03-pla-creep-fatigue.md](03-pla-creep-fatigue.md)

### 2. "Z축은 XY의 40–75%"는 통념 — 최소한 강도에 대해서는 반증이 있다

[Allum et al. 2020 (Additive Manufacturing)](http://fullcontrolgcode.com/wp-content/uploads/2020/07/Author-version-Interlayer-bonding-has-bulk-material-strength-in-extrusion-additive-manufacturing-New-understanding-of-anisotropy.pdf)
실측: F(필라멘트방향) 평균 63.9 MPa vs **Z(층간) 평균 59.1 MPa** — 거의 같고 둘 다 벌크 PLA 범위(52.5–80 MPa) 안.
기존 연구의 Z 약화는 접착 불량이 아니라 **실하중지지 면적이 공칭보다 26% 작은 것을 보정 안 한 계산 오류**라는 주장이며, 기존 논문 4편(PLA 2 + ABS 2)을 재계산해 전부 벌크 범위로 복원시켜 검증했다.

**단, 인성은 다르다: Z가 F의 35.6%** (0.98 vs 2.74 J/mm³). 파단신율도 Z가 좁다.
→ **강도는 같아도 잘 깨진다.** 충격·균열이 걸리는 부위는 여전히 Z방향을 피해야 한다.
→ 상세: [01-pla-baseline.md](01-pla-baseline.md)

### 3. "벽이 인필보다 낫다"도 근거 없다 — 속성마다 다르다

유일하게 벽 vs 인필을 정량 비교한 [DSD 논문 (Polymers 2023)](https://pmc.ncbi.nlm.nih.gov/articles/PMC10610866/) 결과:

| 목표 물성 | 지배 인자 |
|---|---|
| 인장 최대하중(강도) | **벽 두께** (회귀계수 +89.78, 6개 인자 중 최대) |
| 인장 계수(강성) | **인필 밀도** |
| 압축 최대하중 | **인필 밀도** (벽 두께 2위) |
| 굽힘 강도·계수 | 둘 다 아님 — **노즐 온도**가 지배 |

→ 휠은 "얼마나 처지나(강성)"가 중요하므로 **인필 밀도** 쪽에 무게. 상세: [02-pla-infill-wall.md](02-pla-infill-wall.md)

### 4. TPU도 이방성이 크다 — "TPU는 층간접착이 좋다"는 통설은 확인 안 됨

- [Filaflex 60A 실측](https://pmc.ncbi.nlm.nih.gov/articles/PMC11766629/): 0°방향 ~12 MPa vs **90°방향 3.09 MPa — 약 4배 차이**. 90°는 층간 박리가 지배적 파괴모드.
- [BASF Ultrafuse TPU 85A 공식 TDS](https://forward-am.com/material-portfolio/ultrafuse-filaments-for-fused-filaments-fabrication-fff/flexible-filaments/ultrafuse-tpu-85a/): XY 34 MPa vs **ZX 10 MPa (29%)**.

→ 트레드/스포크는 **주응력 방향을 XY 평면(층 평면)에 맞춰서** 출력해야 한다. 상세: [04-tpu.md](04-tpu.md)

### 5. 50 kg급 소형 3D프린팅 휠의 하중-처짐 실측 데이터는 문헌에 없다

NPT 논문 9편을 뒤졌지만 **"소형 휠 + 50 kg급 하중 + 실측 하중-처짐(mm)"을 동시에 만족하는 자료는 0건**.
- 하중이 맞는 것([NASA HERC 490.5 N/휠](https://laccei.org/LACCEI2025-Mexico/full-papers/Contribution_1683_final_a.pdf))은 FEA만이고 처짐값 자체를 보고하지 않음
- 실측이 있는 것들은 규모가 11배(5.5 kN) 또는 1/5(10 kg)로 어긋남

→ **자체 하중시험이 필수.** 문헌은 구조 형식 선택과 경향 파악까지만 쓸 수 있다. 상세: [05-wheel-design.md](05-wheel-design.md)

---

## 2차 조사에서 추가된 핵심 사실 3가지 (2026-07-28)

### 6. TPU는 10만 사이클까지 계속 물러진다 — 1차 결론이 틀렸다

1차 조사에서 확보한 데이터는 3–5 사이클뿐이어서 **"Mullins 효과가 5회 안에 안정화된다"**고 결론냈었다.
[IOPscience (FDM TPU 95A, 10만 사이클)](https://iopscience.iop.org/article/10.1088/2053-1591/add4ce) 실측:

| | 사이클 | 결과 |
|---|---|---|
| Mullins 연화 | 1–5 | 강성 20–29 % 감소 후 **안정화** |
| **장기 피로 열화** | **~100,000** | 강성 **30 %+ 추가 손실, 수렴점 없음** |

**Mullins 안정화 ≠ 장기 피로 열화 정지.** 짧은 시험으로 "안정화됐다"고 판단하면 안 된다.
→ 상세: [06 §4-2](06-analogous-data.md)

### 7. PLA 압축탄성계수는 인장의 57.5 % — 좌굴 계산이 바뀐다

[PMC6981541](https://pmc.ncbi.nlm.nih.gov/articles/PMC6981541/) 실측: 인장 2515 MPa vs **압축 1445 MPa**.
좌굴은 압축 현상이므로 압축계수를 써야 한다. 재계산 결과 압축 스포크의 필요 재료가 인장 스포크의 **1.72배 → 1.91배**로 늘었다.
→ **Top-loader(인장 스포크) 채택 근거가 더 강해졌다.** 상세: [06 §7](06-analogous-data.md)

### 8. 목표 수직강성이 세 출처에서 수렴했다 — 139–165 N/mm

| 출처 | 값 |
|---|---|
| 휠체어 공압 벤치마크 (실측, 306 N → 2.20 mm) | 139 N/mm |
| 자전거 NPT FFF 설계 목표 | 150 N/mm |
| 상용 Tannus Airless (실측) | 164.89 N/mm |

우리 하중 490.5 N에 대입 → **처짐 3.0–3.5 mm**.
그리고 **TPU 스포크는 약 220 N에서 좌굴**하며, 좌굴 후 강성이 **4–16배 급락**한다는 실측도 확보했다.
→ 상세: [06 §2](06-analogous-data.md)

---

## 자료집 작성 규칙

1. 모든 수치에 **출처 + 실험조건(시험규격·프린트 파라미터·재료 등급·n수)** 병기. 조건 없는 수치는 비교 불가이므로 기재하지 않는다.
2. 출처 간 불일치는 **평균 내지 않는다.** 불일치를 그대로 적고 조건 차이를 분석한다.
3. 그래프에서 눈대중으로 읽은 값은 쓰지 않는다. "그림에만 제시, 수치 미기재"로 표기한다.
4. 페이월로 본문을 못 읽었으면 "초록만 확인"을 명시한다.
5. 커뮤니티 통념은 근거 등급을 낮춰 표시하고, 논문 근거인 것처럼 쓰지 않는다.
