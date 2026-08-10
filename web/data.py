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
    19: {"id": "플라스틱 설계 가이드", "title": "필렛 R/T 0.5 규칙", "cond": "R/T=0.5에서 Kt≈1.2", "grade": "제조사·업계"},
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

# ── 7. 재료 상수 ────────────────────────────────────────────────────────
MATERIAL = [
    {"k": "인장 탄성계수",        "v": "2515",        "u": "MPa", "cond": "인필 90 %, ASTM D638",        "src": 7,  "hi": False},
    {"k": "압축 탄성계수",        "v": "1445",        "u": "MPa", "cond": "ASTM D695 — 인장의 57.5 %",   "src": 7,  "hi": True},
    {"k": "포아송비 (on-edge)",   "v": "0.35",        "u": "",    "cond": "DIC",                        "src": 8,  "hi": False},
    {"k": "포아송비 (flat)",      "v": "0.32",        "u": "",    "cond": "DIC",                        "src": 8,  "hi": False},
    {"k": "포아송비 (upright)",   "v": "0.20",        "u": "",    "cond": "DIC",                        "src": 8,  "hi": False},
    {"k": "항복강도 0.2 % offset", "v": "25.7 – 29.0", "u": "MPa", "cond": "래스터 0/45/90°, 인필 100 %", "src": 9,  "hi": False},
    {"k": "항복강도 0 % offset",   "v": "6.7 – 7.0",   "u": "MPa", "cond": "저자는 FEA에 이쪽 권장",      "src": 9,  "hi": False},
    {"k": "항복강도 (제조사 5종)", "v": "26.0 – 36.3", "u": "MPa", "cond": "편차 33 %, ISO 527-2",       "src": 10, "hi": False},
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
    "note": "PLA는 취성이라 노치 민감도 q ≈ 1 → Kf ≈ Kt. 연성 금속과 달리 정적하중에서도 Kt를 그대로 적용해야 합니다.",
}

# ── 10. 최대 강도 조합 ─────────────────────────────────────────────────
OPTIMUM = [
    {"factor": "출력 방향", "dir": "주응력을 XY 층 평면에", "evidence": "비강도 XY 31,785 vs XZ 13,284 N·m/kg (2.39배)", "src": 6},
    {"factor": "인필",     "dir": "100 %",              "evidence": "45.00 MPa — 40 %의 2.00배",                  "src": 1},
    {"factor": "벽 개수",   "dir": "3겹 이상",            "evidence": "1→3겹 +51 %",                              "src": 2},
    {"factor": "레이어 높이", "dir": "낮게 (r ≥ 2, 이상적 4)", "evidence": "r=1이면 굽힘강도가 최대의 1/4",          "src": 4},
    {"factor": "필라멘트 색", "dir": "무착색",             "evidence": "natural 78.2 vs black 48.8 MPa (1.60배)",   "src": 4},
    {"factor": "선폭",     "dir": "좁게",                "evidence": "회귀계수 −10.3 MPa/mm",                     "src": 3},
    {"factor": "노즐 온도", "dir": "높게",                "evidence": "비강도 180 °C 20,522 → 220 °C 28,317",      "src": 6},
    {"factor": "속도",     "dir": "회귀상 양의 계수",      "evidence": "+0.009 MPa/(mm/s) — 반직관적, 200–600 범위만", "src": 3},
]

# ── 11. 미수록 항목 ────────────────────────────────────────────────────
GAPS = [
    "벽 4겹 이상 — 미확보. 계산기는 3겹 값으로 고정하고 경고합니다",
    "벽 × 인필 상호작용 — 미확보. 두 데이터셋을 곱하는 것은 가정입니다",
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
        "constants": {
            "e_tensile": E_TENSILE,
            "e_compressive": E_COMPRESSIVE,
            "e_compressive_range": list(E_COMPRESSIVE_RANGE),
            "poisson": POISSON,
        },
        "creep": CREEP,
        "fatigue": FATIGUE,
        "fillet": FILLET,
        "optimum": OPTIMUM,
        "gaps": GAPS,
        "disclaimer": DISCLAIMER,
    }
