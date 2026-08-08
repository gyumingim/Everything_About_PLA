"""calc.py 검증.

실행:  python test_calc.py

모든 assert 는 손계산 또는 문헌 표값과 대조한 것이다.
기대값의 출처를 주석으로 남긴다. 출처 없는 기대값은 넣지 않는다.
"""
import math
import sys

# Windows 콘솔 기본 인코딩(cp949)이 한글·기호를 못 찍는 문제 회피
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, OSError):
    pass

import calc
import data

PASS, FAIL = 0, 0


def chk(name, got, want, tol, unit="", src=""):
    global PASS, FAIL
    ok = abs(got - want) <= tol
    mark = "PASS" if ok else "FAIL"
    if ok:
        PASS += 1
    else:
        FAIL += 1
    print(f"  [{mark}] {name:52s} {got:>12.4f} vs {want:>10.4f} {unit:<6s} {src}")


def head(t):
    print(f"\n{'─' * 100}\n{t}\n{'─' * 100}")


# ══════════════════════════════════════════════════════════════════════
head("1. 응력집중 Kt — Noda, Takase & Monda (1997) Int.J.Fatigue 19(1):75-84")
# 검산 조건: h/rho = 1, lambda = 2h/D = 0.5  →  D=1, d=0.5, rho=0.25
r = calc.kt_fillet(D=1.0, d=0.5, rho=0.25, mode="tension")

chk("h (필렛 깊이) = (D-d)/2", r["h"], 0.25, 1e-12, "mm", "정의")
chk("a = d/2", r["a"], 0.25, 1e-12, "mm", "정의")
chk("lambda = 2h/D", r["lambda"], 0.5, 1e-12, "", "정의")
chk("eps = 2rho/D", r["eps"], 0.5, 1e-12, "", "정의")
chk("Kts (KtF, 식 5a)", r["Kts"], 2.164, 1e-3, "", "원문 Table 1")
chk("Ktd (식 9, 인장)", r["Ktd"], 1.5559, 1e-3, "", "원문 Table 2")
chk("KtN (Neuber, m=1.6)", r["KtN"], 1.470, 1e-3, "", "원문 Table 6")
chk("보정계수 Kt/KtN", r["corr"], 1.0329, 2e-3, "", "Appendix II 5차식")
chk("★ Kt 최종", r["kt"], 1.515, 0.02, "", "원문 Table 6 직접수록값")
assert r["corr_valid"], "보정계수가 유효범위 안이어야 함"
assert r["nominal"] == "순단면(폭 d) 기준"

# 단조성: 필렛 반경이 커지면 Kt 는 작아져야 한다
kts = [calc.kt_fillet(1.0, 0.5, rho)["kt"] for rho in (0.05, 0.1, 0.2, 0.3, 0.5)]
mono = all(a > b for a, b in zip(kts, kts[1:]))
print(f"  [{'PASS' if mono else 'FAIL'}] Kt 단조감소 (rho 증가 시)"
      f"{'':21s} {' > '.join(f'{k:.3f}' for k in kts)}")
PASS += mono; FAIL += (not mono)

# 굽힘은 보정계수 미확보 → corr_valid False
rb = calc.kt_fillet(1.0, 0.5, 0.25, mode="bending")
assert not rb["corr_valid"] and rb["corr"] == 1.0
print(f"  [PASS] 굽힘: 보정계수 미확보를 정직하게 표시                   KtN={rb['KtN']:.4f} (corr 미적용)")
PASS += 1

# 잘못된 입력은 거부
for bad in ((0.5, 1.0, 0.1), (1.0, 0.5, 0.0), (1.0, 1.0, 0.1)):
    try:
        calc.kt_fillet(*bad); print(f"  [FAIL] 잘못된 입력 {bad} 를 거부하지 않음"); FAIL += 1
    except ValueError:
        PASS += 1
print(f"  [PASS] 잘못된 입력 3종 모두 ValueError")

# ══════════════════════════════════════════════════════════════════════
head("2. 단면 특성")
s = calc.section_props("rect", [10, 5])
chk("직사각 10x5  A = bh", s["A"], 50.0, 1e-9, "mm²", "정의")
chk("직사각 10x5  I = bh³/12", s["I"], 10 * 5 ** 3 / 12, 1e-9, "mm⁴", "= 104.1667")
chk("직사각 10x5  I_min = hb³/12", s["I_min"], 5 * 10 ** 3 / 12, 1e-9, "mm⁴", "= 416.667")
chk("직사각 10x5  S = I/c", s["S"], (10 * 125 / 12) / 2.5, 1e-9, "mm³", "정의")
chk("직사각 10x5  k = sqrt(I/A)", s["k"], math.sqrt(104.1666667 / 50), 1e-9, "mm", "= 1.4434")

c = calc.section_props("circle", [10])
chk("원형 d=10  A = pi d²/4", c["A"], math.pi * 25, 1e-9, "mm²", "정의")
chk("원형 d=10  I = pi d⁴/64", c["I"], math.pi * 10 ** 4 / 64, 1e-9, "mm⁴", "= 490.874")

t = calc.section_props("tube", [10, 8])
chk("중공원 10/8  I", t["I"], math.pi * (10 ** 4 - 8 ** 4) / 64, 1e-9, "mm⁴", "정의")

bx = calc.section_props("box", [20, 30, 2])
chk("각관 20x30 t2  A", bx["A"], 20 * 30 - 16 * 26, 1e-9, "mm²", "= 184")
chk("각관 20x30 t2  I", bx["I"], (20 * 30 ** 3 - 16 * 26 ** 3) / 12, 1e-9, "mm⁴", "정의")

ib = calc.section_props("ibeam", [20, 30, 3, 4])
chk("I형 B20 H30 tw3 tf4  A", ib["A"], 2 * 20 * 4 + 3 * 22, 1e-9, "mm²", "= 226")

for bad in (("tube", [8, 10]), ("box", [10, 10, 6]), ("ibeam", [20, 6, 3, 4])):
    try:
        calc.section_props(*bad); print(f"  [FAIL] {bad} 거부 실패"); FAIL += 1
    except ValueError:
        PASS += 1
print("  [PASS] 불가능한 단면 3종 모두 ValueError")

# ══════════════════════════════════════════════════════════════════════
head("3. 보 — 표준 재료역학 계수")
E, I, cc, L, F = 2515.0, 104.1666667, 2.5, 100.0, 490.5

b1 = calc.beam("ss_center", F, L, E, I, cc)
chk("단순지지 중앙  M = FL/4", b1["M"], F * L / 4, 1e-9, "N·mm", "= 12262.5")
chk("단순지지 중앙  sigma = Mc/I", b1["sigma"], (F * L / 4) * cc / I, 1e-9, "MPa", "= 294.3")
chk("단순지지 중앙  d = FL³/(48EI)", b1["delta"], F * L ** 3 / (48 * E * I), 1e-9, "mm", "= 39.006")

b2 = calc.beam("cant_end", F, L, E, I, cc)
chk("외팔보 끝단  M = FL", b2["M"], F * L, 1e-9, "N·mm", "= 49050")
chk("외팔보 끝단  d = FL³/(3EI)", b2["delta"], F * L ** 3 / (3 * E * I), 1e-9, "mm", "16배")
chk("외팔보/단순지지 처짐비 = 16", b2["delta"] / b1["delta"], 16.0, 1e-9, "", "48/3")

b3 = calc.beam("fix_center", F, L, E, I, cc)
chk("양단고정 중앙  d = FL³/(192EI)", b3["delta"], F * L ** 3 / (192 * E * I), 1e-9, "mm", "")
chk("양단고정/단순지지 처짐비 = 1/4", b3["delta"] / b1["delta"], 0.25, 1e-9, "", "48/192")

w = 5.0
b4 = calc.beam("ss_udl", w, L, E, I, cc)
chk("단순지지 등분포  M = wL²/8", b4["M"], w * L ** 2 / 8, 1e-9, "N·mm", "")
chk("단순지지 등분포  d = 5wL⁴/(384EI)", b4["delta"], 5 * w * L ** 4 / (384 * E * I), 1e-9, "mm", "")

# 선도 최대값이 닫힌식과 일치하는지
dg = calc.beam_diagram("ss_center", F, L, E, I, 201)
chk("선도 M_max = 닫힌식", max(dg["M"]), b1["M"], 1e-6, "N·mm", "교차검증")
chk("선도 delta_max = 닫힌식", max(dg["y"]), b1["delta"], 1e-6, "mm", "교차검증")
dg2 = calc.beam_diagram("cant_end", F, L, E, I, 201)
chk("외팔보 선도 delta_max = 닫힌식", max(dg2["y"]), b2["delta"], 1e-6, "mm", "교차검증")
dg3 = calc.beam_diagram("ss_udl", w, L, E, I, 201)
chk("등분포 선도 delta_max = 닫힌식", max(dg3["y"]), b4["delta"], 1e-4, "mm", "교차검증")

# ══════════════════════════════════════════════════════════════════════
head("4. 오일러 좌굴 — 압축탄성계수 사용")
bk = calc.euler_buckling(E=data.E_COMPRESSIVE, I=104.1666667, L=100.0, end="pinned", A=50.0)
chk("P_cr = pi²EI/(kL)²  (E압축=1445)", bk["P_cr"],
    math.pi ** 2 * 1445 * 104.1666667 / 100 ** 2, 1e-6, "N", "손계산 148.56")
chk("세장비 Le/r", bk["slenderness"], 100 / math.sqrt(104.1666667 / 50), 1e-9, "", "= 69.28")

bk_t = calc.euler_buckling(E=data.E_TENSILE, I=104.1666667, L=100.0, end="pinned", A=50.0)
ratio = bk_t["P_cr"] / bk["P_cr"]
chk("인장E 사용 시 과대평가 배수", ratio, data.E_TENSILE / data.E_COMPRESSIVE, 1e-9, "배",
    "1.741배 = 74% 과대")

chk("고정-고정 k=0.5 → P_cr 4배",
    calc.euler_buckling(1445, 104.1666667, 100, "fixfix", 50)["P_cr"] / bk["P_cr"], 4.0, 1e-9, "배", "1/k²")
chk("고정-자유 k=2.0 → P_cr 1/4",
    calc.euler_buckling(1445, 104.1666667, 100, "fixfree", 50)["P_cr"] / bk["P_cr"], 0.25, 1e-9, "배", "1/k²")

# ══════════════════════════════════════════════════════════════════════
head("5. 재료 보간 — 문헌 데이터")
m100 = calc.material(infill=100, wall=2)
chk("인필 100 % 인장 (표값 그대로)", m100["ts_infill"], 45.00, 1e-9, "MPa", "PMC11315003")
chk("벽 2겹 배율 = 1.0 (기준)", m100["wall_factor"], 1.0, 1e-12, "", "정규화 기준")
chk("인필 50 % 보간 (40~60 중간)", calc.material(50, 2)["ts_infill"],
    (22.49 + 26.95) / 2, 1e-9, "MPa", "선형보간")

# 영률 보간에서 80% 이상치가 제외됐는지 → 60~100 직선이어야 함
e80 = calc.material(80, 2)["E"]
chk("인필 80 % 영률 (이상치 제외 → 60~100 직선)", e80, (749.00 + 1051.20) / 2, 1e-9, "MPa",
    "표값 576.60 이 아니어야 정상")
assert abs(e80 - 576.60) > 100, "80% 이상치가 그대로 쓰이고 있음!"

m1 = calc.material(100, 1)
m3 = calc.material(100, 3)
chk("벽 1→3겹 강도 증가율", (m3["ts"] / m1["ts"] - 1) * 100, (32.94 / 21.79 - 1) * 100, 1e-9, "%",
    "논문 명시 +51 %")
assert calc.material(100, 6)["clamped_wall"], "벽 6겹은 외삽 경고가 떠야 함"
assert calc.material(100, 3)["clamped_wall"] is False
print("  [PASS] 벽 4겹 이상 외삽 시 clamped 플래그")
PASS += 1

# ══════════════════════════════════════════════════════════════════════
head("6. 회귀식 — PMC12300564 (R²=83.14 %)")
rg = calc.regression_ts(speed=600, layer=0.4, line_w=0.4, infill=100)
chk("★ 논문 최적조합 재현", rg["ts"], 47.84, 0.3, "MPa", "논문 실측 최대 47.84")
assert rg["out_of_range"] == [], f"유효범위 안이어야 함: {rg['out_of_range']}"
rg2 = calc.regression_ts(speed=50, layer=0.1, line_w=0.3, infill=20)
assert set(rg2["out_of_range"]) == {"속도", "레이어", "선폭", "인필"}
print(f"  [PASS] 범위 이탈 4인자 모두 검출: {rg2['out_of_range']}")
PASS += 1

# ══════════════════════════════════════════════════════════════════════
head("7. 노즐/레이어 비 — Kuznetsov 2018 (R²=0.958)")
nl = calc.nozzle_layer(0.4, 0.2)
chk("r = 0.4/0.2", nl["r"], 2.0, 1e-12, "", "정의")
chk("페널티 = 58.19/r^1.5", nl["penalty"], 58.19 / 2 ** 1.5, 1e-9, "MPa", "= 20.57")
assert nl["zone"]["label"] == "최적", nl["zone"]
assert calc.nozzle_layer(0.4, 0.4)["zone"]["label"] == "계면파괴"   # r=1.0
assert calc.nozzle_layer(0.4, 0.22)["zone"]["label"] == "권장 안 함"  # r=1.82
assert calc.nozzle_layer(0.4, 0.05)["zone"]["label"] == "엄격"       # r=8
print("  [PASS] 구간 판정 4개 (계면파괴/권장안함/최적/엄격) 모두 정확")
PASS += 1

# ══════════════════════════════════════════════════════════════════════
head("8. 열수축 — 워핑 검토")
th = calc.thermal_contraction(L=320, dT=35, alpha=68e-6, A=49.3)
chk("dL = L·alpha·dT (320mm, 35K)", th["dL"], 320 * 68e-6 * 35, 1e-12, "mm", "손계산 0.7616")
chk("변형률 = alpha·dT", th["strain"], 68e-6 * 35, 1e-15, "", "= 2.38e-3")
chk("구속응력 = E·strain", th["sigma"], 2515 * 68e-6 * 35, 1e-9, "MPa", "손계산 5.986")
chk("구속력 = sigma·A (A=49.3)", th["force"], 2515 * 68e-6 * 35 * 49.3, 1e-6, "N", "손계산 295")

# ══════════════════════════════════════════════════════════════════════
head("9. 기어 — Lewis (Shigley 10th ed. Table 14-2)")
chk("Y(20) 표값 직접", calc.lewis_y(20), 0.322, 1e-12, "", "Table 14-2")
chk("Y(12) 하한", calc.lewis_y(12), 0.245, 1e-12, "", "Table 14-2")
chk("Y(300) 상한", calc.lewis_y(300), 0.472, 1e-12, "", "Table 14-2")
chk("Y(25) 보간 (24~26 중간)", calc.lewis_y(25), (0.337 + 0.346) / 2, 1e-12, "", "선형보간")
assert calc.lewis_y(5) == 0.245 and calc.lewis_y(1000) == 0.472
print("  [PASS] Y 표 범위 밖은 끝값으로 고정 (외삽 안 함)")
PASS += 1

g = calc.gear(torque=10000, z=20, module=3, face=24)
chk("피치원 지름 d = m·z", g["d_pitch"], 60.0, 1e-12, "mm", "정의")
chk("접선하중 Wt = 2T/d", g["Wt"], 2 * 10000 / 60, 1e-9, "N", "= 333.33")
chk("sigma = Wt/(b·m·Y)", g["sigma"], (2 * 10000 / 60) / (24 * 3 * 0.322), 1e-9, "MPa", "= 14.378")

gb = calc.gear(torque=10000, z=16, module=3, face=24, kind="bevel", pitch_angle=45)
chk("베벨 상당잇수 zv = z/cos(45°)", gb["zv"], 16 / math.cos(math.radians(45)), 1e-9, "", "Tredgold, = 22.63")

chk("마이터(1:1) 직선베벨 최소잇수", calc.bevel_min_teeth(1.0, "straight")["min_teeth"], 16, 0, "개", "Gleason")
chk("마이터(1:1) 스파이럴 최소잇수", calc.bevel_min_teeth(1.0, "spiral")["min_teeth"], 17, 0, "개", "Gleason")
chk("기어비 2.4 직선베벨 최소잇수", calc.bevel_min_teeth(2.4, "straight")["min_teeth"], 13, 0, "개", "Gleason")

# 고정 지름에서 잇수를 늘리면 이뿌리 응력이 커진다 (sigma ∝ z/Y)
yc = calc.gear_y_curve(16, 30)
i16, i30 = yc["z"].index(16), yc["z"].index(30)
chk("고정지름 z16→30 상대 이뿌리응력", yc["rel_stress"][i30] / yc["rel_stress"][i16],
    (30 / calc.lewis_y(30)) / (16 / calc.lewis_y(16)), 1e-9, "배", "z/Y 비")
assert yc["rel_stress"][i30] > yc["rel_stress"][i16], "잇수↑ → 응력↑ 이어야 함"
print("  [PASS] 고정 지름에서 잇수 증가 시 이뿌리응력 증가 (모듈 감소 효과)")
PASS += 1

# ══════════════════════════════════════════════════════════════════════
head("10. 한계 판정")
lim = calc.limits(sigma_local=5.0, ts=45.0)
assert lim[0]["state"] == "ok" and lim[1]["state"] == "ok"
assert calc.limits(12.0, 45.0)[0]["state"] == "warn"    # 10 < s <= 15
assert calc.limits(20.0, 45.0)[0]["state"] == "bad"     # s > 15
assert calc.limits(28.0, 45.0)[1]["state"] == "bad"     # > 60% of 45 = 27
print("  [PASS] 크리프 3구간 + 피로 2구간 판정 정확")
PASS += 1

# ══════════════════════════════════════════════════════════════════════
head("11. 그래프 시리즈 무결성")
for name, s in (("infill", calc.series_infill()), ("nl", calc.series_nl()),
                ("buckling", calc.series_buckling(1445, 104.17, 50, "pinned")),
                ("kt_curve", calc.kt_curve(20, 0.5))):
    if name == "nl":
        n = len(s["curve_x"]); ok = n == len(s["curve_y"]) and n > 0
    elif name == "infill":
        n = len(s["x"]); ok = all(len(s[k]) == n for k in ("ts", "e", "e_sd", "e_excluded"))
    else:
        n = len(s["x"]); ok = n == len(s["y"]) and n > 0 and all(math.isfinite(v) for v in s["y"])
    print(f"  [{'PASS' if ok else 'FAIL'}] {name:12s} 점 {n:>4d}개, 길이 일치 및 유한값")
    PASS += ok; FAIL += (not ok)

sn = calc.series_sn()
ok = set(sn) == {"Smooth", "Edge-notched", "Center-hole"} and all(len(v["n"]) == len(v["amp"]) for v in sn.values())
print(f"  [{'PASS' if ok else 'FAIL'}] S-N 시편 3종 분리, n/amp 길이 일치")
PASS += ok; FAIL += (not ok)

# ══════════════════════════════════════════════════════════════════════
head(f"결과:  통과 {PASS}  실패 {FAIL}")
if FAIL:
    print("\n※ 실패 항목이 있습니다. 수정 전까지 이 도구의 결과를 신뢰하지 마십시오.")
    sys.exit(1)
print("\n전부 통과. 모든 기대값은 손계산 또는 문헌 표값과 대조한 것입니다.")
