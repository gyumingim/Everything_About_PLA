"""PLA 구조설계 데이터셋.

docs/07-dataset.md 를 그대로 옮긴 것. 값을 고칠 때는 그 문서를 먼저 고치고 여기를 맞출 것.
수록 기준: 순수 PLA, FDM/FFF, 논문 본문(Results/Table) 직접 확인된 값만.
"""

# ── 출처 ────────────────────────────────────────────────────────────────
SOURCES = {
    1: {"id": "PMC11315003", "title": "인필별 인장물성", "cond": "Bambu Lab X1C, 노즐 210°C, 베드 50°C, 레이어 0.2mm, 허니콤, ISO 527-2, n=5", "grade": "논문-전문확인"},
    2: {"id": "PMC12251818", "title": "벽 개수별 인장물성", "cond": "FlashForge PLA, 노즐 210°C, ISO 527-2:2012, 게이지 50mm, 5mm/min, n=5", "grade": "논문-전문확인"},
    3: {"id": "PMC12300564", "title": "공정 파라미터 회귀식", "cond": "Creality K1, rectilinear, ISO 527-2 Type B, 2mm/min, n=3, R²=83.14%", "grade": "논문-전문확인"},
    4: {"id": "Kuznetsov 2018, Polymers 10:313", "title": "노즐/레이어 비", "cond": "REC PLA, Ultimaker 2, 인필 100%, 3점굽힘 스팬 100mm, 10mm/min, R²=0.958", "grade": "논문-전문확인"},
    5: {"id": "PMC12300561", "title": "인필 질량 효율", "cond": "ROSA PLAST, 벽 2겹 고정, 레이어 0.2mm, ISO 527, 5mm/min, n=5", "grade": "논문-전문확인"},
    6: {"id": "PMC9230522", "title": "비인장강도", "cond": "Spectrum PLA, ASTM D638, 크로스헤드 5mm/s, n=57", "grade": "논문-전문확인"},
    7: {"id": "PMC6981541", "title": "인장/압축 탄성 비대칭", "cond": "인필 90%, 레이어 0.1mm, 노즐 205°C, 래스터 45°, ASTM D638/D695", "grade": "논문-전문확인"},
    8: {"id": "Gonabadi 2020, IJAMT 111:695", "title": "DIC 포아송비·방향별 항복", "cond": "Creality Ender-3, 노즐 200°C, 레이어 0.15mm, ASTM D638 Type IV, 2mm/min, n=5", "grade": "논문-전문확인"},
    9: {"id": "Polymers 2026, 18(2):158", "title": "0% vs 0.2% offset 항복", "cond": "Flashforge PLA, 인필 100%, 노즐 220°C, ASTM D638 Type I, 5mm/min, n=5", "grade": "논문-전문확인"},
    10: {"id": "Hodžić 2020, TEM J 9(3):966", "title": "제조사 5종 항복강도 편차", "cond": "Ultimaker S5, 인필 100%, flat, ISO 527-2, 5mm/min, n=5", "grade": "논문-전문확인"},
    12: {"id": "Waseem 2020, Polymers 12:2962", "title": "크리프 파단", "cond": "MakerBot, 압출 240°C, 속도 130mm/s, ASTM D2990, 25°C/15MPa", "grade": "논문-전문확인"},
    13: {"id": "Dogan 2022, SV-JME", "title": "단기 크리프", "cond": "Ultimaker 2+, 압출 200°C, 인필 200%, CNC 후가공, ASTM D2990-17, 3h", "grade": "논문-전문확인"},
    14: {"id": "PMC12787623", "title": "노치 PLA 저주기 피로", "cond": "Yousu PLA, 노즐 215°C, 인필 100%, ASTM D638 Type I, R=0.05, 5Hz", "grade": "논문-전문확인"},
    18: {"id": "PMC11595828", "title": "래스터각별 정적강도", "cond": "UltiMaker S5, 노즐 200°C, 레이어 0.2mm, 인필 100%, 핀 하중", "grade": "논문-전문확인"},
    19: {"id": "⚠️ Protolabs 사출성형 페이지", "title": "필렛 R/T 0.5 규칙",
         "cond": "R/T=0.5에서 Kt≈1.2. ⚠️ 2026-08-10 확인: 이 규칙의 FDM 출처는 존재하지 않으며 "
                 "근거가 용융수지 유동이라 FDM 에 해당하지 않는다", "grade": "⚠️사출성형-FDM무관"},
    20: {"id": "PMC12788003", "title": "인필 패턴별 인장강도",
         "cond": "Creality K1, 벽 3겹·인필 60 % 고정, ASTM D638, n=3", "grade": "논문-전문확인"},
    21: {"id": "Khmissi et al. 2026, IJAMT", "title": "ANOVA 기여율 (상하솔리드층 78 %)",
         "cond": "Taguchi L9, ISO 527-1, n=5, 벽 2/4/6, 인필 40 % 고정", "grade": "논문-전문확인"},
    22: {"id": "Reverte et al. 2020, Materials 13(8):1924", "title": "빌드 방향별 인장·굴곡·ILSS",
         "cond": "Ultimaker 2+, 인필 100 %, 레이어 0.16 mm, n=5", "grade": "논문-전문확인"},
    23: {"id": "Gao et al. 2022, Materials 15(19):7039", "title": "색상 8종 인장·압축·굴곡",
         "cond": "eSUN PLA, 인필 100 %, 레이어 0.15 mm, n=3, SD 미기재", "grade": "논문-전문확인"},
    24: {"id": "Deniz et al. 2026, IJAMT", "title": "벽×인필 교호작용 계수",
         "cond": "D-optimal 40런, 셸 1–5 × 인필 20–100 %. ⚠️ p값 페이월", "grade": "논문-부분확인"},
    25: {"id": "Ultimaker PLA TDS v2.00", "title": "Charpy 충격·Shore D",
         "cond": "ISO 179-1/1eB 인쇄 노치, ISO 7619-1", "grade": "제조사"},
}

# ── 1. 인필 → 인장물성 [1] ──────────────────────────────────────────────
# e_excluded: 영률 보간에서 제외. 80% 행은 40%(595.20)보다 낮고 SD가 2배인 이상치.
INFILL = [
    {"infill": 40,  "ts": 22.49, "ts_sd": 1.48, "e": 595.20,  "e_sd": 71.98,  "strain": 4.23, "e_excluded": False},
    {"infill": 60,  "ts": 26.95, "ts_sd": 2.43, "e": 749.00,  "e_sd": 73.29,  "strain": 3.98, "e_excluded": False},
    {"infill": 80,  "ts": 35.54, "ts_sd": 0.55, "e": 576.60,  "e_sd": 124.55, "strain": 4.80, "e_excluded": True},
    {"infill": 100, "ts": 45.00, "ts_sd": 1.15, "e": 1051.20, "e_sd": 72.57,  "strain": 4.68, "e_excluded": False},
]

# ── 2. 벽 개수 → 인장물성 [2] ───────────────────────────────────────────
WALL = [
    {"wall": 1, "ts": 21.79, "e": 1461.99},
    {"wall": 2, "ts": 28.59, "e": 1761.87},
    {"wall": 3, "ts": 32.94, "e": 2025.72},
]
WALL_REF = 2  # 배율 정규화 기준 (인필 데이터셋의 벽 개수가 미기재라 2겹을 기준으로 삼음)

# ── 3. 회귀식 [3] ───────────────────────────────────────────────────────
REGRESSION = {
    "formula": "TS = 18.9 + 0.009·v − 17.9·h − 10.3·w + 0.3465·i",
    "const": 18.9,
    "coef": {"speed": 0.009, "layer": -17.9, "line_w": -10.3, "infill": 0.3465},
    "valid": {"speed": [200, 600], "layer": [0.2, 0.6], "line_w": [0.4, 0.8], "infill": [50, 100]},
    "r2": 83.14,
    "symbols": {
        "v": "출력 속도 [mm/s]", "h": "레이어 두께 [mm]",
        "w": "선폭 [mm]", "i": "인필 밀도 [%]",
    },
}

# ── 4. 노즐/레이어 비 [4] ───────────────────────────────────────────────
NOZZLE_LAYER = {
    "formula": "UFS = UFS_max − 58.19 / r^1.5",
    "penalty_coef": 58.19,
    "penalty_exp": 1.5,
    "r2": 0.958,
    "zones": [
        {"max": 1.6, "label": "계면파괴", "state": "bad",  "desc": "층 사이에서 깨집니다"},
        {"max": 2.0, "label": "권장 안 함", "state": "warn", "desc": "저자 분류: unadvised"},
        {"max": 4.0, "label": "최적",     "state": "ok",   "desc": "저자 분류: optimal"},
        {"max": 999, "label": "엄격",     "state": "ok",   "desc": "저자 분류: rigorous — 핵심 부품용"},
    ],
    "raw": [
        {"nozzle": 0.8, "layer": 0.15, "load": 802, "sd": 27, "ufs": 70.7, "mode": "B"},
        {"nozzle": 0.8, "layer": 0.20, "load": 757, "sd": 35, "ufs": 66.8, "mode": "B"},
        {"nozzle": 0.8, "layer": 0.40, "load": 545, "sd": 72, "ufs": 48.1, "mode": "A"},
        {"nozzle": 0.8, "layer": 0.60, "load": 355, "sd": 27, "ufs": 31.3, "mode": "A"},
        {"nozzle": 0.6, "layer": 0.10, "load": 771, "sd": 17, "ufs": 68.0, "mode": "B"},
        {"nozzle": 0.6, "layer": 0.20, "load": 685, "sd": 9,  "ufs": 60.4, "mode": "B"},
        {"nozzle": 0.6, "layer": 0.40, "load": 448, "sd": 13, "ufs": 39.6, "mode": "A"},
        {"nozzle": 0.6, "layer": 0.60, "load": 207, "sd": 12, "ufs": 18.2, "mode": "A"},
        {"nozzle": 0.4, "layer": 0.06, "load": 768, "sd": 7,  "ufs": 67.8, "mode": "B"},
        {"nozzle": 0.4, "layer": 0.20, "load": 576, "sd": 44, "ufs": 50.8, "mode": "B"},
        {"nozzle": 0.4, "layer": 0.40, "load": 198, "sd": 24, "ufs": 17.5, "mode": "A"},
    ],
    "color_effect": {"natural": 78.2, "black": 48.8, "ratio": 1.60},
}

# ── 5. 인필 질량 효율 [5] ───────────────────────────────────────────────
# 원문은 감소율로 보고. 아래는 잔존율로 환산.
MASS_EFF = [
    {"infill": 100, "mass": 100.00, "strength": 100.00, "ratio": 1.000},
    {"infill": 75,  "mass": 92.82,  "strength": 57.73,  "ratio": 0.622},
    {"infill": 25,  "mass": 60.00,  "strength": 43.71,  "ratio": 0.729},
]

# ── 6. 비인장강도 [6] ───────────────────────────────────────────────────
SPECIFIC_TS = [
    {"cond": "XY (flat)",   "sts": 31785},
    {"cond": "XZ (on-edge)", "sts": 13284},
    {"cond": "노즐 180 °C",  "sts": 20522},
    {"cond": "노즐 220 °C",  "sts": 28317},
    {"cond": "인필 0 %",     "sts": 26069},
    {"cond": "인필 50 %",    "sts": 18143},
    {"cond": "인필 100 %",   "sts": 19716},
    {"cond": "레이어 0.12 mm", "sts": 22461},
    {"cond": "레이어 0.28 mm", "sts": 20529},
]

# ── 밀도 ────────────────────────────────────────────────────────────────
# **여기서만 선언한다.** 2026-08-15 이전에는 1.24 가 `parts.py`(7곳)·`wheel.py`·
# `parts_export.py` 에 걸쳐 **11곳**에 흩어져 있었고, 그중 하나는 g/mm³ 로 단위
# 규약까지 달랐다. 저장소의 **모든 질량 수치**(BOM 총중량·인쇄시간·한 장 요약)가
# 여기서 나오는데 표준 선언이 없었다 — PDG G9 가 잡았다(D-28).
#
# ⚠️ **제조사 공칭값이고 실측이 아니다.** 실제 출력물은 인필·벽수·보이드 때문에
# 이 값보다 가볍다. 질량은 **상한**으로 읽어라 — 필라멘트 구매량 산정에는 안전한
# 방향이고, 관성·무게중심 계산에 쓰면 과대평가다.
RHO_PLA = 1.24               # g/cm³ — 제조사 공칭
RHO_TPU = 1.21               # g/cm³ — 제조사 공칭

# ── 항복강도 ────────────────────────────────────────────────────────────
# 제조사 5종의 편차(Hodžić 2020, TEM J 9(3):966 · src 10). **아래 MATERIAL 표의
# 표시 문자열이 이 튜플에서 만들어진다** — 표와 계산이 갈릴 수 없게 하려고 그렇게
# 했다. `calc.YIELD_MIN` 은 여기 하한을 읽어 구멍 첨두의 파단 기준으로 쓴다(D-26).
#
# **하한을 쓰는 이유**: 사용자가 어느 제조사 필라멘트를 살지 모른다. 33 % 편차의
# 상단을 가정하는 것은 구매 선택을 설계 가정으로 삼는 것이다.
YIELD_RANGE = (26.0, 36.3)   # MPa — ISO 527-2, 인필 100 %, flat

# ── 7. 재료 상수 ────────────────────────────────────────────────────────
MATERIAL = [
    {"k": "인장 탄성계수",        "v": "2388.8 ± 252.8", "u": "MPa", "cond": "인필 90 %, 래스터 45°, ASTM D638, n=6", "src": 7, "hi": False},
    {"k": "압축 탄성계수 (장주 각주)", "v": "1370.2 ± 82.4", "u": "MPa", "cond": "ASTM D695 L=4a — 인장의 57.4 %. 계산기 채택값", "src": 7, "hi": True},
    {"k": "압축 탄성계수 (범위)",  "v": "811.1 – 1521.5", "u": "MPa", "cond": "시편 형상·길이에 따라 1.9배 차이", "src": 7, "hi": True},
    {"k": "굴곡 탄성계수",        "v": "2642.8 ± 229.0", "u": "MPa", "cond": "ASTM D790 3점, 스팬 52 mm, n=6", "src": 7, "hi": False},
    {"k": "굴곡 강도",           "v": "61.80 ± 4.57",   "u": "MPa", "cond": "인장(30.77)의 2.01배",        "src": 7, "hi": False},
    {"k": "포아송비 (on-edge)",   "v": "0.35",        "u": "",    "cond": "DIC",                        "src": 8,  "hi": False},
    {"k": "포아송비 (flat)",      "v": "0.32",        "u": "",    "cond": "DIC",                        "src": 8,  "hi": False},
    {"k": "포아송비 (upright)",   "v": "0.20",        "u": "",    "cond": "DIC",                        "src": 8,  "hi": False},
    {"k": "항복강도 0.2 % offset", "v": "25.7 – 29.0", "u": "MPa", "cond": "래스터 0/45/90°, 인필 100 %", "src": 9,  "hi": False},
    {"k": "항복강도 0 % offset",   "v": "6.7 – 7.0",   "u": "MPa", "cond": "저자는 FEA에 이쪽 권장",      "src": 9,  "hi": False},
    {"k": "항복강도 (제조사 5종)", "v": "%.1f – %.1f" % YIELD_RANGE, "u": "MPa", "cond": "편차 33 %, ISO 527-2",       "src": 10, "hi": False},
    {"k": "선팽창계수 α",         "v": "68 × 10⁻⁶",   "u": "/°C", "cond": "—",                          "src": 11, "hi": False},
]

# ── 7-b. 인장 vs 압축 vs 굴곡 — 같은 논문 내 측정 [7] ────────────────
# Pastor-Artigues et al. 2020, Materials 13(1):15, PMC6981541 · OA 전문 확인
# BCN3D Sigma v17 · 인필 90 % · 래스터 45° · 레이어 0.1 mm · 노즐 205 °C · n=6
# ⚠️ 저자 명시: 장주(L=4a/4D)는 global buckling, 단주(L=2a/2D)는 barrel shape 파괴
TCF = [
    {"test": "인장",            "std": "ASTM D638", "rate": "5 mm/min",   "strength": 30.77, "s_sd": 0.59, "E": 2388.8, "E_sd": 252.8},
    {"test": "압축 단주 각주 L=2a", "std": "ASTM D695", "rate": "1.3 mm/min", "strength": 26.87, "s_sd": 1.92, "E":  811.1, "E_sd":  63.2},
    {"test": "압축 단주 원주 L=2D", "std": "ASTM D695", "rate": "1.3 mm/min", "strength": 41.86, "s_sd": 0.83, "E": 1097.9, "E_sd":  18.9},
    {"test": "압축 장주 각주 L=4a", "std": "ASTM D695", "rate": "2.6 mm/min", "strength": 34.02, "s_sd": 4.76, "E": 1370.2, "E_sd":  82.4},
    {"test": "압축 장주 원주 L=4D", "std": "ASTM D695", "rate": "2.6 mm/min", "strength": 43.77, "s_sd": 1.53, "E": 1521.5, "E_sd":  45.0},
    {"test": "굴곡 3점",         "std": "ASTM D790", "rate": "1.4 mm/min", "strength": 61.80, "s_sd": 4.57, "E": 2642.8, "E_sd": 229.0},
]

# ⚠️ 2026-08-10 정정: 이전 버전의 E_TENSILE=2515 / E_COMPRESSIVE=1445 는 오기였다.
#    원문 재확인 결과 인장 2388.8, 압축은 시편 형상·길이에 따라 811.1~1521.5 로 1.9배 차이.
#    1445 는 장주 각주·원주의 평균((1370.2+1521.5)/2=1445.85)을 잘못 옮긴 것으로 보인다.
E_TENSILE = 2388.8
E_COMPRESSIVE = 1370.2      # 장주 각주 — 좌굴 검토에 가장 보수적
E_COMPRESSIVE_RANGE = (811.1, 1521.5)
# Gonabadi, Yadav & Bull 2020, Int J Adv Manuf Technol 111:695-709,
# doi:10.1007/s00170-020-06138-4 (OA) Table 5 — DIC · ASTM D638 Type IV · 인필 100 %
# ⚠️ **방향 의존이 크다**: 같은 논문 Table 4 가 on-edge 0.35 / flat 0.32 / upright 0.20
#    으로 0.20~0.35 (±45 %) 를 낸다. 인필(0.31~0.33)·패턴(0.31~0.32) 변화는 6 % 이내로
#    훨씬 작다. 즉 0.33 은 **flat/기준 방향 100 % 인필 값**이지 'FDM PLA 상수'가 아니다.
#    이 저장소는 2.5D 원칙으로 전 부품이 flat 이라 이 값이 맞지만, 방향이 바뀌면 못 쓴다.
POISSON = 0.33

# ── 8. 설계 한계 ────────────────────────────────────────────────────────
CREEP = {
    "limit": 10.0,          # 계산기 채택 한계 [MPa]
    "rupture_stress": 15.0, # 이 응력에서 파단 실측 [MPa]
    "rupture_hours": [1.18, 2.25],
    "raw": [
        {"temp": 25, "stress": 15, "result": "파단 1.18 – 2.25 h", "src": 12, "bad": True},
        {"temp": 25, "stress": 10, "result": "3 h 무파단, 신장 ~70 µm",  "src": 13, "bad": False},
        {"temp": 25, "stress": 20, "result": "3 h 무파단, 신장 ~300 µm", "src": 13, "bad": False},
        {"temp": 40, "stress": 20, "result": "3 h 무파단, 신장 ~1850 µm", "src": 13, "bad": False},
        {"temp": 60, "stress": 10, "result": "파단 (약 1500–2200 s)",  "src": 13, "bad": True},
    ],
    "param": [
        {"layer": 0.1, "infill": 100, "pattern": "Hexagonal", "rate": 0.075, "hours": 2.250},
        {"layer": 0.1, "infill": 10,  "pattern": "Hexagonal", "rate": 0.094, "hours": 2.021},
        {"layer": 0.1, "infill": 10,  "pattern": "Linear",    "rate": 0.105, "hours": 1.260},
        {"layer": 0.3, "infill": 100, "pattern": "Hexagonal", "rate": 0.101, "hours": 1.212},
    ],
}

FATIGUE = {
    "limit_pct": 60,       # UTS 대비 채택 한계 [%]
    # Seifollahi & Kabir 2025, Polymers 18(1):1, doi:10.3390/polym18010001
    # (OA, PMC12787623) Table 4 — 평활시편 YZ 방향 평균 37.234 MPa (n=3, 37.134~37.359)
    # 시험조건: ASTM D638-10 Type I · 축피로 5 Hz · **응력비 R = 0.05**(인장-인장)
    # 아래 sn 의 amp = %UTS × UTS × (1−R)/2 = %UTS × UTS × 0.475 로 재현된다
    # (60/70/75 % -> 10.6117 / 12.3803 / 13.2646, 실측 표와 ±0.002 MPa 일치).
    # ⚠️ R = −1(완전교번)이 **아니다** — 그 가정으로는 세 값 전부 0.5~0.7 MPa 어긋난다.
    "uts_smooth": 37.23,
    "sn": [
        {"spec": "Smooth",        "pct": 60, "amp": 10.611, "nf": [99940, 106880]},
        {"spec": "Smooth",        "pct": 70, "amp": 12.379, "nf": [38691, 43596]},
        {"spec": "Smooth",        "pct": 75, "amp": 13.263, "nf": [24400, 24080]},
        {"spec": "Smooth",        "pct": 80, "amp": 14.147, "nf": [17700, 18771]},
        {"spec": "Edge-notched",  "pct": 60, "amp": 10.457, "nf": [55250, 58920]},
        {"spec": "Edge-notched",  "pct": 75, "amp": 13.071, "nf": [11756, 14992]},
        {"spec": "Edge-notched",  "pct": 80, "amp": 13.942, "nf": [9607, 8576]},
        {"spec": "Edge-notched",  "pct": 85, "amp": 14.814, "nf": [6101, 6146]},
        {"spec": "Center-hole",   "pct": 75, "amp": 11.982, "nf": [21670, 17164]},
        {"spec": "Center-hole",   "pct": 80, "amp": 12.781, "nf": [12759, 9553]},
        {"spec": "Center-hole",   "pct": 85, "amp": 13.580, "nf": [10936, 9112]},
    ],
}

# ── 9. 필렛 ────────────────────────────────────────────────────────────
# Peterson 원본 차트 미확보 → 구간 판정만. R/T < 0.5의 정확한 Kt는 내지 않는다.
FILLET = {
    "rule": "R ≥ 0.5 × 두께",
    "zones": [
        {"min": 0.5, "kt": 1.2, "kt_label": "≈ 1.2", "state": "ok",   "desc": "응력집중 사실상 무시 가능"},
        {"min": 0.2, "kt": 1.6, "kt_label": "1.2 – 2 구간", "state": "warn", "desc": "정확값 미확보 — 판정용 대표값"},
        {"min": 0.0, "kt": 2.5, "kt_label": "2 이상 급상승", "state": "bad",  "desc": "정확값 미확보 — 판정용 대표값"},
    ],
    "note": "계산기는 이론 Kt 를 그대로 적용합니다 — 취성 논리(q≈1)가 맞아서가 아니라 "
            "보수적이기 때문입니다. ⚠️ FDM 실측은 다릅니다: PMC12787623 Table 7 이 "
            "Kf = 1.124(에지노치)/1.155(중앙구멍)로 이론 Kt(통상 2–3)보다 훨씬 낮게 "
            "측정했고, 저자는 '제조 공정의 공극이 유도 결함을 압도했다'고 설명합니다. "
            "실측을 쓰면 스포크가 16 % 얇아지지만, 피로시험 한 편의 값을 정하중으로 "
            "외삽할 근거가 없어 안전한 쪽을 유지합니다. docs/07 §Kt 참조.",
}

# ── 9-b. ANOVA 기여율 — Khmissi et al. 2026, IJAMT ─────────────────
# Taguchi L9, ISO 527-1, 시편 150×20×4 mm, 1 mm/min, n=5
# 레이어 0.1 mm, 노즐 200 °C, 속도 60 mm/s, 인필 40 % 고정
# 변수: 인필패턴 3종 × 벽 라인 2/4/6 × 상하 솔리드층 2/4/6
# ⚠️ 기여율(%)만 주고 수준별 강도값은 주지 않았다 → 계산에 반영 불가
ANOVA = {
    "source": "Khmissi et al. 2026, Int J Adv Manuf Technol",
    "url": "https://link.springer.com/article/10.1007/s00170-026-17534-7",
    "cond": "Taguchi L9, ISO 527-1, n=5, 인필 40 % 고정, 레이어 0.1 mm, 200 °C",
    "factors": [
        {"factor": "상하 솔리드 층 수", "levels": "2 / 4 / 6", "ts_pct": 78.0, "e_pct": 34.4},
        {"factor": "벽 라인 수",       "levels": "2 / 4 / 6", "ts_pct": 16.5, "e_pct": 27.2},
        {"factor": "인필 패턴",        "levels": "3종",       "ts_pct":  4.8, "e_pct": 33.1},
    ],
    "range_ts": [27.22, 49.5],
    "optimum_ts": 53.26,
    "optimum_cond": "삼각형 패턴 + 벽 6 + 상하 6 (검증시험값, L9 범위 밖)",
    "range_e": [2241.56, 3998.3],
    "warning": "상하 솔리드 층이 인장강도 기여율 78 %로 최대 인자이지만, "
               "논문이 수준별 강도값을 주지 않아 계산기가 이 인자를 반영하지 못한다.",
}

# ── 9-c. 인필 패턴별 인장강도 ──────────────────────────────────────
# PMC12788003 · Creality K1 · 노즐 0.4 mm · 레이어 0.2 mm · 외벽 200 mm/s
# ASTM D638 dog-bone · n=3 · **벽 3겹 고정 · 인필 60 % 고정**
INFILL_PATTERN = {
    "source": "PMC12788003",
    "url": "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12788003/",
    "cond": "벽 3겹·인필 60 % 고정, ASTM D638, n=3, Creality K1, 레이어 0.2 mm",
    "rows": [
        {"pattern": "Grid",           "ts": 21.91, "sd": 0.61},
        {"pattern": "Honeycomb",      "ts": 18.42, "sd": 0.77},
        {"pattern": "Rectilinear",    "ts": 16.65, "sd": 0.20},
        {"pattern": "Adaptive cubic", "ts": 13.05, "sd": 0.58},
    ],
    "note": "Grid 가 Adaptive cubic 보다 68 % 강하다. 같은 인필 밀도에서 패턴만 바꾼 결과.",
}

# ── 9-d. 빌드 방향별 — Reverte et al. 2020, Materials 13(8):1924 ────
# PMC7215744 · SMARFIL PLA natural · Ultimaker 2+ · 인필 100 % · 레이어 0.16 mm
DIRECTION = {
    "source": "Reverte et al. 2020, Materials 13(8):1924",
    "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC7215744/",
    "cond": "인필 100 %, 레이어 0.16 mm, 인장 ASTM D638 2 mm/min n=5, 굴곡 D790, ILSS D2344",
    "rows": [
        {"dir": "Flat",    "ts": 47.8, "ts_sd": 1.1, "te": 3350, "te_sd": 90,
         "fs": 55.6, "fs_sd": 1.5, "fe": 2090, "fe_sd": 300},
        {"dir": "On-edge", "ts": 55.7, "ts_sd": 0.3, "te": 3290, "te_sd": 90,
         "fs": 42.5, "fs_sd": 0.9, "fe": 1710, "fe_sd": 620},
        {"dir": "Upright", "ts": 11.5, "ts_sd": 1.6, "te": 3050, "te_sd": 600,
         "fs": 21.3, "fs_sd": 1.1, "fe": 1910, "fe_sd": 60},
    ],
    "ilss": {"value": 11.4, "sd": 2.5, "cond": "Flat only, ASTM D2344, 1 mm/min"},
    "note": "⚠️ Upright 인장 11.5 MPa 는 Flat 의 24 % 에 불과하다. "
            "Allum 2020 의 'Z ≈ 벌크 강도' 주장과 정면 배치된다 — "
            "Allum 은 단일 필라멘트 폭 커스텀 시편, 이쪽은 통상 슬라이서 시편이다. "
            "일반 부품에는 이쪽이 가깝다고 봐야 한다.",
}

# ── 9-e. ⚠️ 필라멘트 색상 — 두 논문이 정반대 ────────────────────────
COLOR_CONFLICT = {
    "warning": "색상 효과에 대해 두 논문이 정반대 결론을 낸다. 어느 쪽도 채택하지 않는다.",
    "sources": [
        {"source": "Kuznetsov et al. 2018, Polymers 10:313",
         "url": "https://d-nb.info/1189583909/34",
         "test": "3점굽힘, REC PLA, 인필 100 %, 관형 시편",
         "natural": 78.2, "black": 48.8,
         "conclusion": "natural 이 black 보다 1.60배 강함"},
        {"source": "Gao et al. 2022, Materials 15(19):7039",
         "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC9572023/",
         "test": "인장 ASTM D638 Type I, eSUN PLA 8색, 인필 100 %, 레이어 0.15 mm, n=3",
         "natural": 39.9, "black": 43.8,
         "conclusion": "natural 이 8색 중 최약 (인장 39.9 / 압축 48.2 / 굴곡 52.5)"},
    ],
    "gao_all": [
        {"color": "Purple", "ts": 52.5, "cs": 62.0, "fs": 65.9},
        {"color": "Yellow", "ts": 51.7, "cs": 61.1, "fs": 65.6},
        {"color": "Orange", "ts": 50.6, "cs": 56.6, "fs": 63.0},
        {"color": "Blue",   "ts": 50.3, "cs": 59.5, "fs": 60.9},
        {"color": "Red",    "ts": 47.8, "cs": 61.0, "fs": 63.3},
        {"color": "Green",  "ts": 46.5, "cs": 50.9, "fs": 60.4},
        {"color": "Black",  "ts": 43.8, "cs": 52.5, "fs": 58.7},
        {"color": "Natural","ts": 39.9, "cs": 48.2, "fs": 52.5},
    ],
    "gao_mean": {"ts": 47.89, "cs": 56.48, "fs": 61.29},
    "note": "브랜드(REC vs eSUN)와 시험법(굽힘 vs 인장)이 달라 단정 불가. "
            "'구조 부재는 무착색' 권고는 근거가 흔들린다.",
}

# ── 9-f. 벽 × 인필 교호작용 ────────────────────────────────────────
INTERACTION = {
    "source": "Deniz et al. 2026, Int J Adv Manuf Technol",
    "url": "https://link.springer.com/article/10.1007/s00170-026-17869-1",
    "cond": "D-optimal 40런, 셸 1–5 × 인필 20–100 %, Creality Ender 3 V2, ASTM D638 Type I, 5 mm/min",
    "term": "인필밀도 × 셸수",
    "coefficient": 0.6705,
    "p_value": None,
    "anova_main": {"인필밀도": {"F": 39.65, "p": 1e-6}, "셸수": {"F": 31.69, "p": 6e-6}},
    "note": "⚠️ 회귀모델에 교호항 계수 +0.6705 가 실제로 존재한다 — 즉 벽과 인필은 "
            "독립이 아니다. 다만 그 항의 p값을 페이월로 확보하지 못해 "
            "'상호작용이 있다'까지만 말할 수 있고 유의성은 미확인이다. "
            "계산기의 '인필값 × 벽배율' 곱셈 가정이 틀렸을 가능성을 시사한다.",
}

# ── 9-g. 충격·경도 ────────────────────────────────────────────────
IMPACT_HARDNESS = [
    {"k": "Charpy 충격강도 (노치)", "v": "3.9 ± 0.4", "u": "kJ/m²",
     "cond": "ISO 179-1/1eB, 인쇄된 노치, XY, 23 °C, 시편 80×10×4 mm",
     "src": "Ultimaker PLA TDS v2.00"},
    {"k": "Shore D 경도", "v": "84", "u": "HD",
     "cond": "ISO 7619-1, XY", "src": "Ultimaker PLA TDS v2.00"},
]

# ── 10. 최대 강도 조합 ─────────────────────────────────────────────────
OPTIMUM = [
    {"factor": "출력 방향", "dir": "주응력을 XY 층 평면에", "evidence": "비강도 XY 31,785 vs XZ 13,284 N·m/kg (2.39배)", "src": 6},
    {"factor": "인필",     "dir": "100 %",              "evidence": "45.00 MPa — 40 %의 2.00배",                  "src": 1},
    {"factor": "벽 개수",   "dir": "3겹 이상",            "evidence": "1→3겹 +51 %",                              "src": 2},
    {"factor": "레이어 높이", "dir": "낮게 (r ≥ 2, 이상적 4)", "evidence": "r=1이면 굽힘강도가 최대의 1/4",          "src": 4},
    {"factor": "⚠️ 필라멘트 색", "dir": "판단 보류 — 두 논문 정반대",
     "evidence": "Kuznetsov: natural 78.2 vs black 48.8 (1.60배 강함) ↔ Gao: natural 39.9 로 8색 중 최약", "src": 4},
    {"factor": "인필 패턴", "dir": "Grid",  "evidence": "Grid 21.91 vs Adaptive cubic 13.05 MPa (1.68배). 벽3·인필60 % 고정", "src": 20},
    {"factor": "상하 솔리드 층", "dir": "많게 (수준별 값 없음)", "evidence": "ANOVA 인장 기여율 78.0 % — 최대 인자", "src": 21},
    {"factor": "선폭",     "dir": "좁게",                "evidence": "회귀계수 −10.3 MPa/mm",                     "src": 3},
    {"factor": "노즐 온도", "dir": "높게",                "evidence": "비강도 180 °C 20,522 → 220 °C 28,317",      "src": 6},
    {"factor": "속도",     "dir": "회귀상 양의 계수",      "evidence": "+0.009 MPa/(mm/s) — 반직관적, 200–600 범위만", "src": 3},
]

# ── 11. 크리프 컴플라이언스 (Kohlrausch 늘어진 지수) ───────────────────
# Fischbach & Weinberg (2023) arXiv:2302.11240 — 오픈액세스 전문 정독
#   J(t) = J0 · exp((t/τ)^m)
#   Ultrafuse PLA(BASF) 1.75 mm, 순수 PLA. 노즐 0.4/215 °C, 베드 30 °C,
#   레이어 0.2 mm, 60 mm/s, 쉘 1, 라스터 45°–90° 라인, 인필 100 %
#   3점굽힘 크리프(ISO 899-2), 하중 10 N → σ ≈ 4.8 MPa, 약 20 °C, 변형률 <1 %
#   τ 는 물리적 숙성시간(te)에 의존한다 — 출력 직후일수록 빨리 처진다
CREEP_J = {
    "src": "Fischbach & Weinberg 2023, arXiv:2302.11240, Table 2 (n=5)",
    "model": "J(t) = J0 · exp((t/τ)^m)",
    "sigma_test": 4.8,      # MPa
    "temp_test": 20.0,      # °C
    "mode": "3점굽힘",
    # 숙성시간 te[h], 늘어진 지수 m, 특성시간 τ[s]
    "rows": [
        {"te": 1.25, "m": 0.35, "tau": 1.09e5},
        {"te": 2.5,  "m": 0.36, "tau": 1.40e5},
        {"te": 5.0,  "m": 0.35, "tau": 2.38e5},
        {"te": 10.0, "m": 0.35, "tau": 4.19e5},
        {"te": 20.0, "m": 0.34, "tau": 7.58e5},
    ],
    # 논문 장기 실측 — 모델과 기준선이 달라 직접 대조 불가 (아래 limits 참조)
    "long_term": {"hours": 170, "creep_modulus": 1040, "static_flexural": 1860},
    "valid_hours": 24.0,    # 이 이상은 외삽 금지
    "limits": [
        "σ ≈ 4.8 MPa 에서 측정 — 설계응력 10 MPa 로 외삽하는 것은 가정이다. "
        "PLA 는 비선형 점탄성이라 응력이 높으면 실제 처짐은 이보다 크다",
        "약 20 °C 측정 — 25 °C 이상이면 Tg(61 °C)에 가까워져 크리프가 빨라진다",
        "3점굽힘 — 워크벤치의 보 계산과 하중 형태는 같으나, 인장/압축 크리프와는 다르다",
        "모델을 170 h 로 외삽하면 2.53 배인데 논문 실측은 1.79 배다. "
        "기준선이 다르기 때문(모델은 J0, 실측은 정적 굴곡계수). 24 h 초과 외삽 금지",
    ],
}

# ── 12. 미수록 항목 ────────────────────────────────────────────────────
GAPS = [
    "⚠️ 상하 솔리드 레이어 — ANOVA 인장 기여율 78 % 로 최대 인자인데 수준별 강도값이 없어 계산에 반영 못 함",
    "⚠️ 벽 × 인필 교호작용 — 계수 +0.6705 가 존재함이 확인됐으나 p값 미확보. 계산기의 곱셈 가정이 틀렸을 수 있음",
    "⚠️ 필라멘트 색상 효과 — 두 논문이 정반대. Kuznetsov(natural 1.60배 강함) ↔ Gao(natural 최약)",
    "벽 4겹 이상 강도값 — 미확보. Khmissi 가 벽 2/4/6 을 시험했으나 기여율만 주고 수준별 값 없음",
    "압축강도(ASTM D695) 인필/벽별 — 미확보 (PMC7215744 후보 식별, 본문 미검증)",
    "굴곡강도(ASTM D790) 인필/벽별 — 미확보",
    "충격강도(Charpy/Izod) — 미확보 (Taguchi L16 논문 식별, 수치 미확보)",
    "인필 패턴 정량 비교 — 미확보",
    "top/bottom 솔리드 레이어 효과 — 미확보",
    "Peterson Kt 폐형식 계수 — 유료, 확보 실패",
    "폴리머 노치 민감도 q 수치 — 미확보 (원리만 확인)",
]

DISCLAIMER = (
    "이것은 검증된 강도 계산기가 아닙니다. 서로 다른 프린터·재료·시험에서 나온 "
    "몇 개의 실측 데이터셋을 보간한 것입니다. 벽 개수와 인필은 각각 따로 측정된 것이라, "
    "둘을 곱해 합치는 것은 가정이지 데이터가 아닙니다. "
    "사람이 타는 구조물에는 반드시 자체 시험으로 검증하십시오."
)


def as_dict() -> dict:
    """프런트엔드로 내보낼 전체 데이터셋."""
    return {
        "sources": SOURCES,
        "infill": INFILL,
        "wall": WALL,
        "wall_ref": WALL_REF,
        "regression": REGRESSION,
        "nozzle_layer": NOZZLE_LAYER,
        "mass_eff": MASS_EFF,
        "specific_ts": SPECIFIC_TS,
        "material": MATERIAL,
        "tcf": TCF,
        "anova": ANOVA,
        "infill_pattern": INFILL_PATTERN,
        "direction": DIRECTION,
        "color_conflict": COLOR_CONFLICT,
        "interaction": INTERACTION,
        "impact_hardness": IMPACT_HARDNESS,
        "creep_j": CREEP_J,
        "constants": {
            "e_tensile": E_TENSILE,
            "e_compressive": E_COMPRESSIVE,
            "e_compressive_range": list(E_COMPRESSIVE_RANGE),
            "poisson": POISSON,
        },
        "creep_j": CREEP_J,
        "fatigue": FATIGUE,
        "fillet": FILLET,
        "optimum": OPTIMUM,
        "gaps": GAPS,
        "disclaimer": DISCLAIMER,
    }
