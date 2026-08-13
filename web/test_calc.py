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


def yes(name, cond, src=""):
    """참/거짓 단정. chk 와 달리 수치 비교가 아닌 것에 쓴다."""
    global PASS, FAIL
    if cond:
        PASS += 1
    else:
        FAIL += 1
    print(f"  [{'PASS' if cond else 'FAIL'}] {name:52s} {'':>12s}    {'':>10s}        {src}")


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
# E 는 보 공식 검증용이라 값 자체는 임의여도 되지만, 혼동을 막으려 실제 상수를 쓴다
E, I, cc, L, F = data.E_TENSILE, 104.1666667, 2.5, 100.0, 490.5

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
EC = data.E_COMPRESSIVE     # 1370.2 (장주 각주, 2026-08-10 원문 재확인)
bk = calc.euler_buckling(E=EC, I=104.1666667, L=100.0, end="pinned", A=50.0)
chk(f"P_cr = pi²EI/(kL)²  (E압축={EC})", bk["P_cr"],
    math.pi ** 2 * EC * 104.1666667 / 100 ** 2, 1e-6, "N", "손계산 140.87")
chk("세장비 Le/r", bk["slenderness"], 100 / math.sqrt(104.1666667 / 50), 1e-9, "", "= 69.28")

bk_t = calc.euler_buckling(E=data.E_TENSILE, I=104.1666667, L=100.0, end="pinned", A=50.0)
chk("인장E 사용 시 과대평가 배수", bk_t["P_cr"] / bk["P_cr"],
    data.E_TENSILE / EC, 1e-9, "배", "1.743배 = 74% 과대")

chk("고정-고정 k=0.5 → P_cr 4배",
    calc.euler_buckling(EC, 104.1666667, 100, "fixfix", 50)["P_cr"] / bk["P_cr"], 4.0, 1e-9, "배", "1/k²")
chk("고정-자유 k=2.0 → P_cr 1/4",
    calc.euler_buckling(EC, 104.1666667, 100, "fixfree", 50)["P_cr"] / bk["P_cr"], 0.25, 1e-9, "배", "1/k²")
# 압축 E 범위 하한(단주 각주 811.1)을 쓰면 P_cr 이 얼마나 떨어지는가
chk("E압축 하한(811.1) 사용 시 P_cr 비",
    calc.euler_buckling(811.1, 104.1666667, 100, "pinned", 50)["P_cr"] / bk["P_cr"],
    811.1 / EC, 1e-9, "배", "시편형상만으로 41% 차이")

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
chk(f"구속응력 = E·strain (E인장={data.E_TENSILE})", th["sigma"],
    data.E_TENSILE * 68e-6 * 35, 1e-9, "MPa", "손계산 5.685")
chk("구속력 = sigma·A (A=49.3)", th["force"],
    data.E_TENSILE * 68e-6 * 35 * 49.3, 1e-6, "N", "손계산 280.3")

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
                ("buckling", calc.series_buckling(data.E_COMPRESSIVE, 104.17, 50, "pinned")),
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
head("12. 응력 분포장 — σ(x,y) = M(x)·y/I")
sf_ = calc.stress_field("ss_center", F, L, I, cc, nx=101, ny=51)
b1s = calc.beam("ss_center", F, L, E, I, cc)["sigma"]
chk("장(場) 최대 인장 = 닫힌식 σ", sf_["max"], b1s, 1e-6, "MPa", "교차검증")
chk("장 최대 압축 = −σ (대칭)", sf_["min"], -b1s, 1e-6, "MPa", "대칭 단면")
mid = sf_["y"].index(min(sf_["y"], key=abs))
chk("중립축(y=0) 응력", max(abs(v) for v in sf_["sigma"][mid]), 0.0, 1e-9, "MPa", "정의")
# y 에 대한 선형성: y 2배면 σ 2배
i_mid = len(sf_["x"]) // 2
y_hi, y_lo = sf_["y"][-1], sf_["y"][-1] / 2
j_hi = sf_["y"].index(min(sf_["y"], key=lambda v: abs(v - y_hi)))
j_lo = sf_["y"].index(min(sf_["y"], key=lambda v: abs(v - y_lo)))
chk("y 선형성 (σ(c)/σ(c/2))", sf_["sigma"][j_hi][i_mid] / sf_["sigma"][j_lo][i_mid],
    sf_["y"][j_hi] / sf_["y"][j_lo], 1e-9, "배", "σ ∝ y")
pr = calc.stress_profile("ss_center", F, L, I, cc)
chk("프로파일 최대 = 닫힌식", max(pr["sigma"]), b1s, 1e-9, "MPa", "교차검증")

head("13. 재료 체적비 (질량 모델)")
sfr = calc.solid_fraction("rect", [10, 5], wall=2, line_w=0.42, infill=100)
chk("인필 100 % → 체적비 1.0", sfr["fraction"], 1.0, 1e-9, "", "정의상")
sfr0 = calc.solid_fraction("rect", [10, 5], wall=2, line_w=0.42, infill=0)
# 벽만: 둘레 30 × 0.84 − 4×0.84² = 25.2 − 2.8224 = 22.3776, A=50
chk("인필 0 % → 벽만 (손계산 22.3776/50)", sfr0["fraction"], 22.3776 / 50, 1e-9, "", "손계산")
chk("벽 두께 = 벽개수 × 선폭", sfr["wall_t"], 2 * 0.42, 1e-12, "mm", "정의")
assert calc.solid_fraction("rect", [10, 5], 1, 0.42, 50)["fraction"] < \
       calc.solid_fraction("rect", [10, 5], 3, 0.42, 50)["fraction"]
print("  [PASS] 벽 개수가 늘면 체적비 증가")
PASS += 1

head("14. 모서리 처리 — 허용하중")
al = calc.allowable_load(sigma_allow=10.0, S=41.6667, kt=2.0, case="ss_center", L=100.0)
chk("허용 공칭응력 = σ_allow/Kt", al["sigma_nominal_allow"], 5.0, 1e-12, "MPa", "정의")
chk("M_allow = σ_nom · S", al["M_allow"], 5.0 * 41.6667, 1e-9, "N·mm", "정의")
chk("하중 = M/(L/4)", al["load_allow"], 5.0 * 41.6667 / (100 / 4), 1e-9, "N", "ss_center")
cmp_ = calc.corner_compare(20, 10, 2, "tension", 10.0, 41.6667, "ss_center", 100.0)
keys = [c["key"] for c in cmp_]
assert keys == ["sharp", "chamfer", "fillet", "ideal"], keys
fil = next(c for c in cmp_ if c["key"] == "fillet")
cha = next(c for c in cmp_ if c["key"] == "chamfer")
sha = next(c for c in cmp_ if c["key"] == "sharp")
idl = next(c for c in cmp_ if c["key"] == "ideal")
assert fil["verified"] and idl["verified"] and not cha["verified"] and not sha["verified"]
print("  [PASS] 필렛·이론상한만 verified=True, 챔퍼·각모서리는 False")
PASS += 1
assert idl["load_lo"] > fil["load_lo"] > sha["load_hi"]
print(f"  [PASS] Kt=1 상한 > 필렛 > 각진 모서리  "
      f"({idl['load_lo']:.2f} > {fil['load_lo']:.2f} > {sha['load_hi']:.2f} N)")
PASS += 1

# ★ Kt 는 R/d 하나로 정해지지 않는다 — 단차비 D/d 가 같이 지배한다
chk("D/d=2.00, R/d=0.5 → Kt", calc.kt_fillet(20, 10, 5.0, "tension")["kt"], 1.519, 5e-3, "", "Noda")
chk("D/d=1.11, R/d=0.5 → Kt", calc.kt_fillet(20, 18, 9.0, "tension")["kt"], 1.310, 5e-3, "", "Noda")
chk("D/d=2.00, R/d=0.2 → Kt", calc.kt_fillet(20, 10, 2.0, "tension")["kt"], 1.983, 5e-3, "", "Noda")
chk("D/d=1.11, R/d=0.8 → Kt", calc.kt_fillet(20, 18, 14.4, "tension")["kt"], 1.216, 5e-3, "", "Noda")

# 구조적 단조성 두 방향
for d in (18, 16, 14, 12, 10):
    seq = [calc.kt_fillet(20, d, rd * d, "tension")["kt"] for rd in (0.1, 0.2, 0.3, 0.5, 0.8)]
    assert all(a > b for a, b in zip(seq, seq[1:])), (d, seq)
print("  [PASS] 단차비 5종 전부에서 R/d↑ → Kt 단조감소")
PASS += 1
for rd in (0.1, 0.2, 0.3, 0.5, 0.8):
    seq = [calc.kt_fillet(20, d, rd * d, "tension")["kt"] for d in (18, 16, 14, 12, 10)]
    assert all(a < b for a, b in zip(seq, seq[1:])), (rd, seq)
print("  [PASS] R/d 5종 전부에서 단차비 D/d↑ → Kt 단조증가")
PASS += 1

# ★ 통념 반증: "R ≥ 0.5t → Kt ≈ 1.2" 는 단차가 깊으면 성립하지 않는다
kt_deep = calc.kt_fillet(20, 10, 5.0, "tension")["kt"]
assert kt_deep > 1.4, kt_deep
print(f"  [PASS] ★ 'R/T=0.5 → Kt≈1.2' 통념 반증 — D/d=2 에선 R/d=0.5 여도 Kt={kt_deep:.3f}")
PASS += 1

# ★ '필렛이 항상 챔퍼보다 낫다'도 거짓 — 필렛이 작으면 챔퍼 낙관값보다 나쁘다
cha_best = calc.CORNER_KT["chamfer"]["kt"][0]      # 1.5
assert calc.kt_fillet(20, 10, 2.0, "tension")["kt"] > cha_best
assert calc.kt_fillet(20, 18, 9.0, "tension")["kt"] < cha_best
print(f"  [PASS] ★ 작은 필렛(D/d=2, R/d=0.2, Kt=1.98)은 챔퍼 낙관값 {cha_best} 보다 나쁘다")
PASS += 1

head("15. 최적 조합 탐색")
op = calc.optimize("rect", [10, 5], 0.42, "ss_center", 100.0, 100.0)
chk("격자 크기 = 인필수 × 벽수", len(op["rows"]), len(op["infills"]) * len(op["walls"]), 0, "개", "")
assert op["best_strength"]["wall"] == 3 and op["best_strength"]["infill"] == 100
print("  [PASS] 최대 강도 = 벽 3겹 · 인필 100 % (데이터상 당연한 결과)")
PASS += 1
assert all(r["frac"] <= 1.0 + 1e-9 for r in op["rows"])
print("  [PASS] 모든 조합의 체적비 ≤ 1.0")
PASS += 1
# 같은 벽에서 인필이 늘면 강도는 단조증가
for w in op["walls"]:
    seq = [r["ts"] for r in sorted((r for r in op["rows"] if r["wall"] == w), key=lambda r: r["infill"])]
    assert all(a <= b + 1e-9 for a, b in zip(seq, seq[1:])), (w, seq)
print("  [PASS] 벽 고정 시 인필↑ → 강도 단조증가")
PASS += 1

head("16. 재료 상수 정정 확인 (2026-08-10)")
chk("E 인장 (원문 재확인)", data.E_TENSILE, 2388.8, 1e-9, "MPa", "PMC6981541 Table 3")
chk("E 압축 장주 각주 (보수적 기본값)", data.E_COMPRESSIVE, 1370.2, 1e-9, "MPa", "Table 6")
chk("압축 E 범위 하한 (단주 각주)", data.E_COMPRESSIVE_RANGE[0], 811.1, 1e-9, "MPa", "Table 4")
chk("압축 E 범위 상한 (장주 원주)", data.E_COMPRESSIVE_RANGE[1], 1521.5, 1e-9, "MPa", "Table 6")
chk("압축/인장 E 비", data.E_COMPRESSIVE / data.E_TENSILE, 1370.2 / 2388.8, 1e-12, "", "= 0.574")
assert abs(data.E_COMPRESSIVE - 1445.0) > 1, "옛 오기값 1445 가 남아있음"
print("  [PASS] 옛 오기값(인장 2515 / 압축 1445) 제거됨")
PASS += 1
same = [t for t in data.TCF if t["test"] == "인장"][0]
chk("TCF 표의 인장 E = E_TENSILE", same["E"], data.E_TENSILE, 1e-9, "MPa", "일관성")


# ── 17. 크리프 (Kohlrausch) ────────────────────────────────────────────
head("17. 크리프 컴플라이언스 — Fischbach & Weinberg 2023 arXiv:2302.11240")

# 손계산: J(t)/J0 = exp((t/tau)^m)
# te=20h -> m=0.34, tau=7.58e5 s.  t=3h=10800 s
#   (10800/7.58e5) = 0.014248...   ^0.34 = exp(0.34*ln(0.014248)) = 0.23578
#   exp(0.23578) = 1.26590
c = calc.creep_factor(3, 20.0)
chk("3h 크리프 배율 (숙성 20h)", c["factor"], 1.2659, 2e-4, "배", "손계산")

# te=5h -> m=0.35, tau=2.38e5.  (10800/2.38e5)=0.045378 ^0.35 = 0.33863
#   exp(0.33863) = 1.40308
c = calc.creep_factor(3, 5.0)
chk("3h 크리프 배율 (숙성 5h)", c["factor"], 1.40308, 2e-4, "배", "손계산")

# te=1.25h — 표 최소, 가장 불리
c = calc.creep_factor(3, 1.25)
chk("3h 크리프 배율 (숙성 1.25h, 최악)", c["factor"], 1.56106, 2e-4, "배", "손계산")

chk("t=0 이면 배율 1", calc.creep_factor(0, 5.0)["factor"], 1.0, 1e-12, "배", "정의")

# 단조 증가 — 시간이 갈수록 더 처진다
prev = 0
mono = True
for h in (0.1, 0.5, 1, 3, 8, 24):
    f = calc.creep_factor(h, 5.0)["factor"]
    if f <= prev:
        mono = False
    prev = f
yes("시간에 대해 단조 증가", mono, "물리")

# 숙성이 길수록 덜 처진다 (tau 가 커지므로)
aged = [calc.creep_factor(3, te)["factor"] for te in (1.25, 2.5, 5, 10, 20)]
yes("숙성이 길수록 덜 처짐", all(aged[i] > aged[i+1] for i in range(len(aged)-1)), "물리")

# 표 밖은 끝값 고정 — 외삽하지 않는다
chk("숙성 100h 는 20h 로 고정", calc.creep_factor(3, 100.0)["factor"],
    calc.creep_factor(3, 20.0)["factor"], 1e-12, "배", "정책")
chk("숙성 0.1h 는 1.25h 로 고정", calc.creep_factor(3, 0.1)["factor"],
    calc.creep_factor(3, 1.25)["factor"], 1e-12, "배", "정책")
yes("범위 밖 숙성은 경고를 낸다", len(calc.creep_factor(3, 100.0)["warn"]) > 0, "정책")
yes("24h 초과는 경고를 낸다", len(calc.creep_factor(48, 5.0)["warn"]) > 0, "정책")

# 보간 — 7.5h 는 5h 와 10h 사이
f75 = calc.creep_factor(3, 7.5)["factor"]
yes("숙성 7.5h 는 5h~10h 사이", aged[3] < f75 < aged[2], "보간")

# 처짐 연동
d = calc.creep_deflection(2.0, 3, 5.0)
chk("처짐 2mm → 3h 후", d["delta_t"], 2.0 * 1.40308, 1e-3, "mm", "선형 비례")
chk("증가분", d["increase"], 2.0 * 0.40308, 1e-3, "mm", "선형 비례")
yes("측정응력 초과 시 경고", len(calc.creep_deflection(2.0, 3, 5.0, sigma=10.0)["warn"]) > 0, "정책")
yes("측정응력 이하면 응력 경고 없음",
   len(calc.creep_deflection(2.0, 3, 5.0, sigma=4.0)["warn"]) == 0, "정책")

cv = calc.creep_curve(1.0, 24.0, 5.0)
yes("크리프 곡선 길이 일치", len(cv["x"]) == len(cv["y"]), "형식")
yes("크리프 곡선 단조 증가", all(cv["y"][i] < cv["y"][i+1] for i in range(len(cv["y"])-1)), "물리")

# 모델을 논문 장기 실측에 맞춰보면 어긋난다 — 그래서 24h 로 자른 것
long_model = calc.creep_factor(170, 20.0)["factor"]
long_meas = data.CREEP_J["long_term"]["static_flexural"] / data.CREEP_J["long_term"]["creep_modulus"]
yes(f"170h 외삽({long_model:.2f})은 실측({long_meas:.2f})과 불일치 — 외삽 금지 근거",
   abs(long_model - long_meas) > 0.5, "문헌 대조")

# data.py 와 calc.py 표가 같아야 한다
yes("data.CREEP_J 와 calc.CREEP_AGING 일치",
   [(r["te"], r["m"], r["tau"]) for r in data.CREEP_J["rows"]] == list(calc.CREEP_AGING),
   "일관성")


# ── 18. E 두 계통 — 버그가 아니라 산포다 ───────────────────────────────
head("18. E 계통 불일치 고지 (2026-08-13)")

m18 = calc.material(100, 3)
chk("material() E = 인필 100 % 보간값", m18["E"], 1051.2, 1e-9, "MPa", "PMC11315003")
chk("재료상수표 인장 E", m18["E_alt"], 2388.8, 1e-9, "MPa", "PMC6981541")
chk("두 계통의 비", m18["E_ratio"], 2388.8 / 1051.2, 1e-9, "배", "2.27")
yes("보수적인(낮은) 쪽을 계산에 쓴다", m18["E"] < m18["E_alt"],
    "처짐 ∝ 1/E 이므로 낮은 E 가 처짐을 크게 낸다")
yes("그 사실을 문자열로 고지한다",
    "보수적" in m18["E_note"] and "docs/01" in m18["E_note"], "숨기지 않는다")
yes("좌굴용 압축 E 는 이 둘과 또 다르다",
    data.E_COMPRESSIVE not in (m18["E"], m18["E_alt"]),
    f"압축 실측 {data.E_COMPRESSIVE} MPa — 압축부재에 인장계수를 쓰면 안 된다")
# 인필이 낮아지면 E 도 낮아져야 한다 (80 % 이상치는 보간에서 제외됨)
yes("인필↓ → E↓ 단조", calc.material(40, 3)["E"] < calc.material(100, 3)["E"], "보간")


head(f"결과:  통과 {PASS}  실패 {FAIL}")
if FAIL:
    print("\n※ 실패 항목이 있습니다. 수정 전까지 이 도구의 결과를 신뢰하지 마십시오.")
    sys.exit(1)
print("\n전부 통과. 모든 기대값은 손계산 또는 문헌 표값과 대조한 것입니다.")
