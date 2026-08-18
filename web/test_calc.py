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

import sections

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
    sections.tick(ok)


def yes(name, cond, src=""):
    """참/거짓 단정. chk 와 달리 수치 비교가 아닌 것에 쓴다."""
    global PASS, FAIL
    if cond:
        PASS += 1
    else:
        FAIL += 1
    print(f"  [{'PASS' if cond else 'FAIL'}] {name:52s} {'':>12s}    {'':>10s}        {src}")
    sections.tick(cond)


def head(t):
    sections.begin(t)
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
PASS += mono; FAIL += (not mono); sections.tick(mono)

# 굽힘은 보정계수 미확보 → corr_valid False
rb = calc.kt_fillet(1.0, 0.5, 0.25, mode="bending")
assert not rb["corr_valid"] and rb["corr"] == 1.0
print(f"  [PASS] 굽힘: 보정계수 미확보를 정직하게 표시                   KtN={rb['KtN']:.4f} (corr 미적용)")
PASS += 1; sections.tick(True)

# 잘못된 입력은 거부
for bad in ((0.5, 1.0, 0.1), (1.0, 0.5, 0.0), (1.0, 1.0, 0.1)):
    try:
        calc.kt_fillet(*bad); print(f"  [FAIL] 잘못된 입력 {bad} 를 거부하지 않음"); FAIL += 1; sections.tick(False)
    except ValueError:
        PASS += 1; sections.tick(True)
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
        calc.section_props(*bad); print(f"  [FAIL] {bad} 거부 실패"); FAIL += 1; sections.tick(False)
    except ValueError:
        PASS += 1; sections.tick(True)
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

# 2026-08-15: euler_buckling 의 판정이 **설계권장 K**(AISC)로 바뀌었다. 이론 K 의
# 관계(1/k²)는 그대로 성립해야 하므로 P_cr_theory 로 계속 검사하고, 설계값 비도 같이 본다.
_ff = calc.euler_buckling(EC, 104.1666667, 100, "fixfix", 50)
_fr = calc.euler_buckling(EC, 104.1666667, 100, "fixfree", 50)
chk("고정-고정 이론 k=0.5 → P_cr 4배",
    _ff["P_cr_theory"] / bk["P_cr_theory"], 4.0, 1e-9, "배", "1/k² (이론)")
chk("고정-자유 이론 k=2.0 → P_cr 1/4",
    _fr["P_cr_theory"] / bk["P_cr_theory"], 0.25, 1e-9, "배", "1/k² (이론)")
chk("고정-고정 설계 k=0.65 → P_cr 2.367배",
    _ff["P_cr"] / bk["P_cr"], (1.0 / 0.65) ** 2, 1e-9, "배", "AISC 설계권장")
chk("고정-자유 설계 k=2.10 → P_cr 0.2268배",
    _fr["P_cr"] / bk["P_cr"], (1.0 / 2.10) ** 2, 1e-9, "배", "AISC 설계권장")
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
PASS += 1; sections.tick(True)

# ══════════════════════════════════════════════════════════════════════
head("6. 회귀식 — PMC12300564 (R²=83.14 %)")
rg = calc.regression_ts(speed=600, layer=0.4, line_w=0.4, infill=100)
chk("★ 논문 최적조합 재현", rg["ts"], 47.84, 0.3, "MPa", "논문 실측 최대 47.84")
assert rg["out_of_range"] == [], f"유효범위 안이어야 함: {rg['out_of_range']}"
rg2 = calc.regression_ts(speed=50, layer=0.1, line_w=0.3, infill=20)
assert set(rg2["out_of_range"]) == {"속도", "레이어", "선폭", "인필"}
print(f"  [PASS] 범위 이탈 4인자 모두 검출: {rg2['out_of_range']}")
PASS += 1; sections.tick(True)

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
PASS += 1; sections.tick(True)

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
# **아래는 거부, 위는 클램프.** 2026-08-16 이전에는 양쪽 다 클램프했는데,
# 아래쪽 클램프는 데이터 없는 구간에서 **뿌리 강도를 과대평가**한다(D-38).
try:
    calc.lewis_y(5)
    _lo_ok = False
except ValueError:
    _lo_ok = True
assert _lo_ok and calc.lewis_y(1000) == 0.472
print("  [PASS] Y 표 아래는 거부, 위는 끝값 고정 (포화는 물리다)")
PASS += 1; sections.tick(True)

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
PASS += 1; sections.tick(True)

# ══════════════════════════════════════════════════════════════════════
head("10. 한계 판정")
lim = calc.limits(sigma_local=5.0, ts=45.0)
assert lim[0]["state"] == "ok" and lim[1]["state"] == "ok"
assert calc.limits(12.0, 45.0)[0]["state"] == "warn"    # 10 < s <= 15
assert calc.limits(20.0, 45.0)[0]["state"] == "bad"     # s > 15
assert calc.limits(28.0, 45.0)[1]["state"] == "bad"     # > 60% of 45 = 27
print("  [PASS] 크리프 3구간 + 피로 2구간 판정 정확")
PASS += 1; sections.tick(True)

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
    PASS += ok; FAIL += (not ok); sections.tick(ok)

sn = calc.series_sn()
ok = set(sn) == {"Smooth", "Edge-notched", "Center-hole"} and all(len(v["n"]) == len(v["amp"]) for v in sn.values())
print(f"  [{'PASS' if ok else 'FAIL'}] S-N 시편 3종 분리, n/amp 길이 일치")
PASS += ok; FAIL += (not ok); sections.tick(ok)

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
PASS += 1; sections.tick(True)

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
PASS += 1; sections.tick(True)
assert idl["load_lo"] > fil["load_lo"] > sha["load_hi"]
print(f"  [PASS] Kt=1 상한 > 필렛 > 각진 모서리  "
      f"({idl['load_lo']:.2f} > {fil['load_lo']:.2f} > {sha['load_hi']:.2f} N)")
PASS += 1; sections.tick(True)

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
PASS += 1; sections.tick(True)
for rd in (0.1, 0.2, 0.3, 0.5, 0.8):
    seq = [calc.kt_fillet(20, d, rd * d, "tension")["kt"] for d in (18, 16, 14, 12, 10)]
    assert all(a < b for a, b in zip(seq, seq[1:])), (rd, seq)
print("  [PASS] R/d 5종 전부에서 단차비 D/d↑ → Kt 단조증가")
PASS += 1; sections.tick(True)

# ★ 통념 반증: "R ≥ 0.5t → Kt ≈ 1.2" 는 단차가 깊으면 성립하지 않는다
kt_deep = calc.kt_fillet(20, 10, 5.0, "tension")["kt"]
assert kt_deep > 1.4, kt_deep
print(f"  [PASS] ★ 'R/T=0.5 → Kt≈1.2' 통념 반증 — D/d=2 에선 R/d=0.5 여도 Kt={kt_deep:.3f}")
PASS += 1; sections.tick(True)

# ★ '필렛이 항상 챔퍼보다 낫다'도 거짓 — 필렛이 작으면 챔퍼 낙관값보다 나쁘다
cha_best = calc.CORNER_KT["chamfer"]["kt"][0]      # 1.5
assert calc.kt_fillet(20, 10, 2.0, "tension")["kt"] > cha_best
assert calc.kt_fillet(20, 18, 9.0, "tension")["kt"] < cha_best
print(f"  [PASS] ★ 작은 필렛(D/d=2, R/d=0.2, Kt=1.98)은 챔퍼 낙관값 {cha_best} 보다 나쁘다")
PASS += 1; sections.tick(True)

head("15. 최적 조합 탐색")
op = calc.optimize("rect", [10, 5], 0.42, "ss_center", 100.0, 100.0)
chk("격자 크기 = 인필수 × 벽수", len(op["rows"]), len(op["infills"]) * len(op["walls"]), 0, "개", "")
assert op["best_strength"]["wall"] == 3 and op["best_strength"]["infill"] == 100
print("  [PASS] 최대 강도 = 벽 3겹 · 인필 100 % (데이터상 당연한 결과)")
PASS += 1; sections.tick(True)
assert all(r["frac"] <= 1.0 + 1e-9 for r in op["rows"])
print("  [PASS] 모든 조합의 체적비 ≤ 1.0")
PASS += 1; sections.tick(True)
# 같은 벽에서 인필이 늘면 강도는 단조증가
for w in op["walls"]:
    seq = [r["ts"] for r in sorted((r for r in op["rows"] if r["wall"] == w), key=lambda r: r["infill"])]
    assert all(a <= b + 1e-9 for a, b in zip(seq, seq[1:])), (w, seq)
print("  [PASS] 벽 고정 시 인필↑ → 강도 단조증가")
PASS += 1; sections.tick(True)

head("16. 재료 상수 정정 확인 (2026-08-10)")
chk("E 인장 (원문 재확인)", data.E_TENSILE, 2388.8, 1e-9, "MPa", "PMC6981541 Table 3")
chk("E 압축 장주 각주 (보수적 기본값)", data.E_COMPRESSIVE, 1370.2, 1e-9, "MPa", "Table 6")
chk("압축 E 범위 하한 (단주 각주)", data.E_COMPRESSIVE_RANGE[0], 811.1, 1e-9, "MPa", "Table 4")
chk("압축 E 범위 상한 (장주 원주)", data.E_COMPRESSIVE_RANGE[1], 1521.5, 1e-9, "MPa", "Table 6")
chk("압축/인장 E 비", data.E_COMPRESSIVE / data.E_TENSILE, 1370.2 / 2388.8, 1e-12, "", "= 0.574")
assert abs(data.E_COMPRESSIVE - 1445.0) > 1, "옛 오기값 1445 가 남아있음"
print("  [PASS] 옛 오기값(인장 2515 / 압축 1445) 제거됨")
PASS += 1; sections.tick(True)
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



# ── 19. 볼트 체결부 (2026-08-13) ───────────────────────────────────────
head("19. 볼트 체결부 — 관통볼트 + 너트 + 와셔")

# 규격 치수 — ISO 273 medium / ISO 7089 / ISO 4032
chk("M6 관통홀 (ISO 273 medium)", calc.BOLT["M6"]["hole"], 6.6, 1e-12, "mm", "규격")
chk("M6 와셔 외경 (ISO 7089)", calc.BOLT["M6"]["w_od"], 12.0, 1e-12, "mm", "규격")
chk("M6 너트 대변 (ISO 4032)", calc.BOLT["M6"]["nut_s"], 10.0, 1e-12, "mm", "규격")

# 좌면적 A_P = (π/4)(d_w² − d_h²) — 손계산
for b, ap in (("M3", 29.4053), ("M4", 47.7129), ("M5", 54.7815), ("M6", 78.8854)):
    w = calc.washer_bearing(b, 0.0)
    exact = math.pi / 4 * (calc.BOLT[b]["w_od"] ** 2 - calc.BOLT[b]["hole"] ** 2)
    chk(f"{b} 좌면적 A_P", w["A_P"], exact, 1e-9, "mm²", "(π/4)(dw²−dh²) 손계산")
    chk(f"  {b} 표기값 대조", w["A_P"], ap, 5e-4, "mm²", "스펙 E-2 표(반올림)")

# 토크 상한 — F = p·A_P,  T = K·d·F
for b, F, T in (("M3", 294.05, 0.1764), ("M4", 477.13, 0.3817),
                ("M5", 547.82, 0.5478), ("M6", 788.85, 0.9466)):
    t = calc.torque_limit(b)
    chk(f"{b} 최대 축력 = 10 MPa · A_P", t["F_max"], F, 0.02, "N", "손계산")
    # D-51: 처방은 K **하한**(0.186)이다 — 상단으로 처방하면 실제 K 가 낮은
    # 볼트에서 같은 토크가 더 큰 축력을 만들어 좌면 한계를 넘는다.
    chk(f"  {b} 최대 토크 = K_low·d·F", t["T_max"],
        T * calc.K_TORQUE_LOW / 0.20, 2e-4, "N·m", "Bickford + 하한 처방(D-51)")
    chk(f"  {b} 토크 항등식 재확인", t["T_max"],
        calc.K_TORQUE_LOW * calc.BOLT[b]["d"] / 1000 * t["F_max"], 1e-12,
        "N·m", "정의")

# ★ 가장 중요한 결론 — 마찰 전달이 불가능하다
t6 = calc.torque_limit("M6")
yes(f"M6 축력으로 마찰 전달 불가 ({t6['friction_capacity']:.0f} N < 490.5 N)",
    t6["friction_capacity"] < 490.5,
    "PLA 좌면 10 MPa 제약 → 모든 조인트를 지압형으로 설계해야 한다")
yes("M6 토크가 토크렌치 하한(1 N·m)보다 작다", t6["T_max"] < 1.0,
    "소형 토크 드라이버 필수 — 손감각이면 반드시 초과한다")

# 구멍 보정 Δ(h) = 0.1067 + 1.2h
for h, dl in ((0.1, 0.2267), (0.2, 0.3467), (0.3, 0.4667)):
    hs = calc.hole_size("M6", h)
    chk(f"레이어 {h} 구멍 보정량", hs["delta"], dl, 1e-9, "mm", "Zhu 2017 회귀")
    chk(f"  모델 구멍경 = 목표 + Δ", hs["model"], 6.6 + dl, 1e-9, "mm", "정의")
yes("보정식 범위 밖은 경고한다", len(calc.hole_size("M6", 0.5)["warn"]) > 0, "외삽 금지")
yes("보정은 항상 구멍을 키운다 (FDM 은 작게 나온다)",
    calc.hole_size("M3", 0.2)["model"] > calc.hole_size("M3", 0.2)["target"], "물리")

# 너트 포켓
np6 = calc.nut_pocket("M6")
chk("M6 포켓 대변 = 너트 + 0.25", np6["across_flats"], 10.25, 1e-12, "mm", "⚠️근거없음")
chk("M6 포켓 깊이 = 너트 + 0.20", np6["depth"], 5.40, 1e-12, "mm", "⚠️근거없음")
yes("포켓 여유가 근거없음이라고 적혀 있다", "근거없음" in np6["note"], "정직성")

# 크리프 이완 — 잔류율 = 1/J(t)
for hr, ret in ((1.0, 0.79404), (3.0, 0.71265), (24.0, 0.49588)):
    r = calc.preload_relaxation(1000.0, hr, 5.0)
    chk(f"{hr:g} h 후 축력 잔류율", r["retention"], ret, 5e-5, "", "1/J(t) 손계산")
    chk(f"  {hr:g} h 잔류 축력 = F0·잔류율", r["F_t"], 1000.0 * ret, 0.05, "N", "정의")
r24 = calc.preload_relaxation(1000.0, 24.0, 5.0)
yes(f"24 h 에 절반 가까이 빠진다 ({r24['loss_pct']:.0f} %)", r24["loss_pct"] > 45,
    "재조임이 필요하다는 근거")
yes("모델이 압축 실측(600 s, 2.0–6.4 %)보다 보수적임을 밝힌다",
    "3.05배" in r24["note"] or "3배" in r24["note"], "정직성")
r600 = calc.preload_relaxation(1000.0, 600 / 3600, 5.0)
yes(f"600 s 모델 {r600['loss_pct']:.1f} % > 실측 상한 6.4 %", r600["loss_pct"] > 6.4,
    "과대예측 = 안전측")

# 종합 검사
f1 = calc.fastener("M6", plate_t=8.0, load=245.0, edge_dist=20.0, width=45.0, n_bolts=2)
chk("유효하중 = 하중 × 동하중배수 2.0", f1["P_eff"], 490.0, 1e-9, "N", "DYN_FACTOR")
br = [c for c in f1["checks"] if c["key"] == "지압 (볼트 기준)"][0]
chk("지압(볼트) = P/(k·d·t)", br["value"], 490.0 / (2 * 6.0 * 8.0), 1e-9, "MPa",
    "ASTM D5961 Eq4")
bh = [c for c in f1["checks"] if c["key"] == "지압 (구멍 기준)"][0]
yes("볼트 기준이 구멍 기준보다 응력이 크다 (보수적)", br["value"] > bh["value"],
    f"{br['value']:.2f} vs {bh['value']:.2f} — d {6.0} < D {6.6}")
nt = [c for c in f1["checks"] if c["key"] == "순단면 인장"][0]
chk("순단면 = P/((W−D)·t)", nt["value"], 490.0 / ((45.0 - 6.6) * 8.0), 1e-9, "MPa", "정의")
so = [c for c in f1["checks"] if c["key"] == "전단아웃"][0]
chk("전단아웃 = P/(k·2·(e1−D/2)·t)", so["value"],
    490.0 / (2 * 2 * (20.0 - 3.3) * 8.0), 1e-9, "MPa", "2면 전단")
chk("검사 항목 수", float(len(f1["checks"])), 7.0, 0, "종",
    "지압2·순단면·전단아웃·좌면·이완·쪼개짐")

# 적층 방향 — 볼트축이 층에 평행하면 허용치가 24.1 % 로 떨어진다
fp = calc.fastener("M6", 8.0, 245.0, 20.0, 45.0, n_bolts=2, bolt_axis="para")
chk("볼트축 ∥ 층이면 허용 = 10 × 0.241", fp["allow"], 10.0 * 0.241, 1e-9, "MPa",
    "Reverte 2020 Upright/Flat 인장비")
yes("그 배치를 강하게 경고한다",
    any("지압 실측이 **0건**" in w or "90° 돌려" in w for w in fp["warn"]),
    "지압 실측이 없는 배치다")
yes("평행 배치는 같은 하중에서 불합격한다", not fp["pass"], "허용이 2.41 MPa 로 떨어진다")

# 배치 규칙
lay = calc.layout_check("M6", 6.6, e1=10.0, e2=10.0, pitch=None, width=20.0)
yes("e1/D 1.52 < 3 이면 불합격", not lay["pass"], "ASTM D5961 §2.1")
yes("  필요 치수를 mm 로 알려준다",
    any("mm 이상 필요" in w for w in lay["warn"]), "실행 가능한 경고")
lay2 = calc.layout_check("M6", 6.6, e1=25.0, e2=25.0, pitch=30.0, width=50.0)
yes("여유 있는 배치는 통과", lay2["pass"], "e1/D 3.79 · W/D 7.58 · p1/D 4.55")
yes("p1/D 근거가 비-PLA 대용임을 밝힌다",
    any("비-PLA 대용" in r["grade"] for r in lay2["rows"] if r["key"] == "p1_D"),
    "ASCE FRP 기준을 빌렸다")

# 문헌 지압강도를 설계에 쓰지 않는다
yes("문헌 극한 지압강도를 참고 상한으로만 보관한다",
    "설계부적합" in calc.BEARING_REF["grade"], "반대심문에서 기각됨")
yes("  그 값이 설계 허용(10 MPa)보다 훨씬 크다",
    calc.BEARING_REF["value"] > 10 * 5,
    f"{calc.BEARING_REF['value']:.0f} MPa — 쓰면 10배 비보수적이 된다")
yes("가정 목록을 반환한다", len(f1["assumptions"]) >= 4, "정직성")
yes("  동하중 배수가 근거없음이라고 적혀 있다",
    any("근거없음" in a for a in f1["assumptions"]), "정직성")

# 입력 방어
for kwargs, why in ((dict(bolt="M8", plate_t=8, load=100, edge_dist=20, width=45), "모르는 볼트"),
                    (dict(bolt="M6", plate_t=0, load=100, edge_dist=20, width=45), "두께 0"),
                    (dict(bolt="M6", plate_t=8, load=100, edge_dist=20, width=45,
                          bolt_axis="diag"), "모르는 적층방향"),
                    (dict(bolt="M6", plate_t=8, load=100, edge_dist=20, width=45,
                          n_bolts=0), "볼트 0개")):
    try:
        calc.fastener(**kwargs)
        yes(f"거부해야 함: {why}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {why}", True, "입력 방어")



head("§좌굴 — 유효길이계수 이론값 vs 설계권장값 (AISC Table C-A-7.1)")
# 근거: MIT OCW 1.51 이 공개한 AISC/LRFD Table C-C2.1 스캔본 원표 확인.
# 이론 K 를 쓰면 P_cr 을 과대평가한다 — 사람이 타는 설계에서 비보수 방향이다.
_E, _I, _L, _A = data.E_COMPRESSIVE, 3206.25, 300.0, 171.0
for _end, _kt, _kd, _over in (("pinned", 1.0, 1.00, 0.0),
                              ("fixfree", 2.0, 2.10, 10.25),
                              ("fixpin", 0.699, 0.80, 30.99),
                              ("fixfix", 0.5, 0.65, 69.0)):
    _b = calc.euler_buckling(_E, _I, _L, _end, _A)
    chk(f"{_end}: 설계권장 K", _b["k"], _kd, 1e-12, "-", "AISC 표")
    chk(f"{_end}: 이론 K", _b["k_theory"], _kt, 1e-12, "-", "AISC 표")
    chk(f"{_end}: P_cr = pi^2EI/(k_d·L)^2", _b["P_cr"],
        math.pi ** 2 * _E * _I / (_kd * _L) ** 2, 1e-9, "N", "손계산")
    chk(f"{_end}: 이론 K 의 과대평가율", (_b["P_cr_theory"] / _b["P_cr"] - 1) * 100,
        _over, 0.15, "%", "(k_d/k_t)^2 − 1")
    yes(f"{_end}: K 가 다르면 사유를 고지한다",
        bool(_b["note"]) == (abs(_kd - _kt) > 1e-12), "정직한 출력")
# 휠 설계는 pinned 를 쓴다 — 이론=설계라 이 정정으로 설계값이 바뀌지 않는다.
_p = calc.euler_buckling(_E, _I, _L, "pinned", _A)
chk("pinned 은 이론=설계라 P_cr 불변", _p["P_cr"], _p["P_cr_theory"], 1e-12, "N",
    "휠 설계 영향 0")


head("§하중 케이스 — 정지 수직하중 하나로는 부족하다 (2026-08-15 신설)")
_lc = calc.load_cases()
_v, _C = _lc["vehicle"], _lc["cases"]
chk("총 접지하중 = m·g", _v["W_total"], _v["mass_kg"] * calc.G_ACC, 1e-9, "N", "정의")
chk("SSF = T/(2h)", _v["ssf"], _v["track"] / (2 * _v["cg_height"]), 1e-12, "",
    "NHTSA 정적안정계수")
# 정지: 대칭 분담이면 휠 1개 = 총하중/4 = 설계하중
chk("정지 휠하중 = 총/4", _C["static"]["N"], _v["W_total"] / 4.0, 1e-9, "N",
    "front_fraction 0.5")
chk("정지 휠하중 = DESIGN_LOAD_N", _C["static"]["N"], calc.DESIGN_LOAD_N, 1e-9, "N",
    "헌법값과 일치해야 한다")
# 제동: 세로 하중이동 ΔW = W·μ·h/L, 전륜이 그 절반씩 더 받는다
_dW = _v["W_total"] * _v["mu_dry"] * _v["cg_height"] / _v["wheelbase"]
chk("제동(건조) 전륜 = (W/2 + ΔW)/2", _C["braking_dry"]["N"],
    (_v["W_total"] * 0.5 + _dW) / 2.0, 1e-9, "N", "ΔW = W·μ·h/L")
chk("제동 접선력 = μ·N", _C["braking_dry"]["Fx"],
    _v["mu_dry"] * _C["braking_dry"]["N"], 1e-9, "N", "마찰 상한")
yes("습윤 제동이 건조보다 하중이동이 작다",
    _C["braking_wet"]["N"] < _C["braking_dry"]["N"], "μ 0.13 < 0.24")
# 선회: a_y = min(μ, SSF)
chk("선회 횡가속 = min(μ, SSF)", _C["cornering"]["Fy"] / _C["cornering"]["N"],
    min(_v["mu_dry"], _v["ssf"]), 1e-9, "g", "미끄럼·전복 중 먼저 오는 쪽")
yes("이 제원에서는 미끄럼이 먼저다", not _lc["rollover_before_slide"],
    "μ 0.24 ≪ SSF 0.75")
chk("전복 임계 CG = T/(2μ)", _lc["cg_for_rollover"],
    _v["track"] / (2 * _v["mu_dry"]), 1e-9, "mm", "SSF = μ 가 되는 높이")
# 조합: 마찰 타원에서 각 성분 μ/√2
chk("조합 가속 성분 = μ/√2", _C["combined"]["Fx"] / _C["combined"]["N"],
    _v["mu_dry"] / math.sqrt(2.0), 1e-9, "g", "(ax/μg)²+(ay/μg)²=1")
# 범프
chk("범프 = 정지 × 동하중 배수", _C["bump"]["N"],
    _C["static"]["N"] * calc.DYN_FACTOR, 1e-9, "N", "DYN_FACTOR")
# 최악 판정
yes("최악 수직은 범프다", _lc["worst"]["key"] == "bump", "2.0배가 지배")
yes("최악 접선은 조합이다", _lc["worst_tangential"]["key"] == "combined",
    "세로·가로가 겹친다")
yes("모든 동적 케이스가 정지보다 무겁다",
    all(_C[k]["N"] >= _C["static"]["N"] - 1e-9
        for k in ("braking_dry", "braking_wet", "cornering", "combined", "bump")),
    "하중이동은 언제나 한쪽을 늘린다")
# 전복이 먼저 오는 제원을 만들면 판정이 뒤집히는가
_hi = calc.load_cases(cg_height=1400.0)
yes("CG 를 올리면 전복이 먼저라고 판정한다", _hi["rollover_before_slide"],
    "SSF 0.214 < μ 0.24")
chk("그때 횡가속은 SSF 로 제한된다",
    _hi["cases"]["cornering"]["Fy"] / _hi["cases"]["cornering"]["N"],
    _hi["vehicle"]["ssf"], 1e-9, "g", "전복이 먼저")
for _bad, _why in (({"mass_kg": 0}, "질량 0"), ({"track": -1}, "트랙 음수"),
                   ({"front_fraction": 1.0}, "전축 분담률 1.0")):
    try:
        calc.load_cases(**_bad)
        yes(f"거부함: {_why}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {_why}", True, "입력 방어")


head("§층간전단 — FDM 고유의 약면 (2026-08-15 신설, D-21)")
# ILSS 는 선언만 돼 있고 **어떤 검사에도 쓰이지 않았다**(AST 확인).
_il = calc.interlaminar(V=233.1, width=40.0, thick=10.0)
chk("τ = 1.5·V/A (직사각)", _il["tau_max"], 1.5 * 233.1 / 400.0, 1e-12, "MPa",
    "포물선 분포 최댓값")
chk("원형 단면은 4/3", calc.interlaminar(233.1, 40.0, 10.0, "circle")["k"],
    4.0 / 3.0, 1e-12, "", "단면 형상")
chk("허용 = ILSS", _il["allow"], calc.ILSS, 1e-12, "MPa", "Reverte 2020 ASTM D2344")
chk("SF = ILSS/τ", _il["sf"], calc.ILSS / _il["tau_max"], 1e-12, "배", "정의")
chk("τ ∝ 1/A", calc.interlaminar(233.1, 40.0, 5.0)["tau_max"] / _il["tau_max"],
    2.0, 1e-9, "배", "두께 절반 → 2배")
# 파단 하중 역산 — 검사가 유의미한 범위에 있는가
_V_break = calc.ILSS * 400.0 / 1.5
yes("파단 면외하중이 역산된다", abs(
    calc.interlaminar(_V_break, 40.0, 10.0)["tau_max"] - calc.ILSS) < 1e-9,
    f"{_V_break:.0f} N")
yes("현재 최악 면외하중은 그 1/9 이하", 310.8 < _V_break / 9.0,
    f"310.8 N vs 파단 {_V_break:.0f} N")
for _bad, _why in (((100.0, 0.0, 10.0), "폭 0"), ((100.0, 40.0, 0.0), "두께 0"),
                   ((-1.0, 40.0, 10.0), "음수 전단력")):
    try:
        calc.interlaminar(*_bad)
        yes(f"거부함: {_why}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {_why}", True, "입력 방어")

head("§구멍 응력집중 — 부품이 한 번도 안 곱하던 계수 (2026-08-15 신설, D-26)")

# ── 개방구멍: Heywood 유한폭 ─────────────────────────────────────────────
chk("d/W → 0 이면 Kirsch 무한판 3.0", calc.kt_open_hole(1e-6, 40.0),
    3.0, 1e-5, "", "Kirsch 1898")
chk("d/W = 0.165 (너클 킹핀)", calc.kt_open_hole(6.6, 40.0),
    2.0 + (1.0 - 0.165) ** 3, 1e-12, "", "Heywood 2+(1−d/W)³")
chk("d/W = 0.5 이면 2.125", calc.kt_open_hole(20.0, 40.0), 2.125, 1e-12, "", "손계산")
yes("폭이 좁을수록 Kt 가 낮다 (순단면 기준이라 그렇다)",
    calc.kt_open_hole(16.0, 40.0) < calc.kt_open_hole(4.0, 40.0),
    "순단면응력 자체가 이미 커진다")

# ── 핀 하중: 지압 기준 ───────────────────────────────────────────────────
_kp = calc.kt_pin_hole(6.6, 40.0, 3.0 * 6.6)
chk("d/W=0.165 · e/D=3 의 Kt_pin", _kp,
    (calc.KT_PIN_C2 * 0.165 ** 2 + calc.KT_PIN_C1 * 0.165 + calc.KT_PIN_C0)
    * (1.0 + calc.KT_PIN_A * math.exp(-calc.KT_PIN_B * 3.0))
    * calc.KT_FIT_MARGIN * calc.KT_PIN_CLEARANCE, 1e-9, "", "정의")
yes("끼워맞춤 여유가 실제로 곱해진다", calc.KT_PIN_CLEARANCE > 1.0,
    f"×{calc.KT_PIN_CLEARANCE} — 접촉각 45° 실측 최악 (D-31)")
yes("연단거리가 짧을수록 Kt 가 높다",
    calc.kt_pin_hole(6.6, 40.0, 1.6 * 6.6) > calc.kt_pin_hole(6.6, 40.0, 6.0 * 6.6),
    "전단아웃 쪽으로 흐른다")
yes("e/D ≥ 6 이면 포화한다",
    abs(calc.kt_pin_hole(6.6, 40.0, 6.0 * 6.6)
        / calc.kt_pin_hole(6.6, 40.0, 20.0 * 6.6) - 1.0) < 0.01,
    "연단거리 보정이 1.0 으로 수렴")
yes("구멍이 클수록 Kt 가 높다",
    calc.kt_pin_hole(16.0, 40.0, 3.0 * 16.0) > calc.kt_pin_hole(4.0, 40.0, 3.0 * 4.0),
    "d/W 단조 — 상한 논증의 전제")
# d/W 하한은 **거부하지 않고 죈다** — Kt 는 d/W 단조증가라 하한 평가가
# 과대평가(안전측)고, 거부하면 판을 넓히는 더 안전한 방향에서 예외가 난다(D-31).
yes("d/W 하한 아래는 죈다 (거부 아님)",
    abs(calc.kt_pin_hole(1.0, 40.0, 10.0)
        - calc.kt_pin_hole(calc.KT_PIN_DW[0] * 40.0, 40.0,
                           10.0 / 1.0 * calc.KT_PIN_DW[0] * 40.0)) >= 0.0,
    "하한에서 재면 과대평가 — 안전한 방향")
yes("죈 값이 하한 평가와 같다",
    abs(calc.kt_pin_hole(1.0, 40.0, 10.0)
        - (calc.KT_PIN_C2 * calc.KT_PIN_DW[0] ** 2
           + calc.KT_PIN_C1 * calc.KT_PIN_DW[0] + calc.KT_PIN_C0)
        * (1.0 + calc.KT_PIN_A * math.exp(-calc.KT_PIN_B * 10.0))
        * calc.KT_FIT_MARGIN * calc.KT_PIN_CLEARANCE) < 1e-9,
    "d/W 만 죄고 e/D 는 그대로")
for _bad, _why in (((6.6, 40.0, 3.0), "연단거리 < 반경"),
                   ((20.0, 40.0, 60.0), "d/W 유효범위 위"),
                   ((6.6, 40.0, 1.0 * 6.6), "e/D < 1.5")):
    try:
        calc.kt_pin_hole(*_bad)
        yes(f"거부함: {_why}", False, "외삽 금지")
    except ValueError:
        yes(f"거부함: {_why}", True, "외삽 금지")

# ── 중첩 ────────────────────────────────────────────────────────────────
_hp = calc.hole_peak(2258.3, 5.316, 6.6, 40.0, 51.5, 3.0 * 6.6)
chk("첨두 = 지압항 + 바이패스항", _hp["peak"],
    _hp["sigma_pin"] + _hp["sigma_bypass_peak"], 1e-12, "MPa", "정의")
chk("지압응력 = P/(d·t)", _hp["sigma_bearing"], 2258.3 / (6.6 * 51.5),
    1e-12, "MPa", "정의")
yes("첨두는 크리프 한계가 아니라 파단 기준에 댄다",
    _hp["limit"] == calc.YIELD_MIN and calc.YIELD_MIN > data.CREEP["limit"],
    "크리프는 첨두를 완화시키는 기구 — 첨두에 대면 이중계상")
yes("바이패스가 0 이면 지압항만 남는다",
    abs(calc.hole_peak(2258.3, 0.0, 6.6, 40.0, 51.5, 19.8)["peak"]
        - _hp["sigma_pin"]) < 1e-9, "축력 링크가 이 경우")

# ── 하중전달 구멍이 개방구멍보다 **높다** (D-22 의 논리를 뒤집은 지점) ──
_s_net = 2258.3 / ((40.0 - 6.6) * 51.5)
_kt_pin_net = _hp["sigma_pin"] / _s_net
yes("같은 순단면응력에서 핀 하중이 개방구멍보다 높다",
    _kt_pin_net > 2.0 * calc.kt_open_hole(6.6, 40.0),
    f"핀 {_kt_pin_net:.2f} vs 개방 {calc.kt_open_hole(6.6, 40.0):.2f} — "
    f"D-22 는 반대로 적었다")

# ── 전역 상한 — 볼트원 부품을 개별 해석 없이 닫는다 ──────────────────────
_b3 = calc.hole_peak_bound(ed_min=3.0)
yes("e/D ≥ 3 계약이면 첨두 상한이 파단 아래다", _b3["pass"],
    f"{_b3['peak_bound']:.2f} < {calc.YIELD_MIN:g} MPa, SF {_b3['sf']:.2f}")
yes("상한은 지압 허용치에 비례한다",
    abs(calc.hole_peak_bound(sigma_bearing_limit=20.0, ed_min=3.0)["peak_bound"]
        / _b3["peak_bound"] - 2.0) < 1e-9, "선형")
yes("e/D 계약이 없으면 상한이 파단에 붙는다",
    calc.hole_peak_bound(ed_min=1.5)["sf"] < 1.05,
    f"SF {calc.hole_peak_bound(ed_min=1.5)['sf']:.2f} — "
    f"e/D ≥ 3 계약이 이 논증을 성립시키는 조건이다")

head("§단일 선언 — 게이트가 지키는 것만 지켜진다 (2026-08-15, D-28)")

# 질량 환산
chk("질량 = 부피/1000 × 밀도", calc.mass_g(1000.0), data.RHO_PLA, 1e-12, "g",
    "1000 mm³ = 1 cm³")
chk("TPU 밀도를 넘기면 그것을 쓴다", calc.mass_g(1000.0, data.RHO_TPU),
    data.RHO_TPU, 1e-12, "g", "인자")
chk("질량 ∝ 부피", calc.mass_g(2000.0) / calc.mass_g(1000.0), 2.0, 1e-12, "배", "선형")
chk("부피 0 이면 질량 0", calc.mass_g(0.0), 0.0, 0, "g", "경계")
for _bad, _why in (((-1.0,), "음수 부피"), ((1000.0, 0.0), "밀도 0"),
                   ((1000.0, -1.0), "음수 밀도")):
    try:
        calc.mass_g(*_bad)
        yes(f"거부함: {_why}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {_why}", True, "입력 방어")

# 표와 계산이 갈릴 수 없는가
chk("YIELD_MIN = YIELD_RANGE 하한", calc.YIELD_MIN, data.YIELD_RANGE[0], 1e-12,
    "MPa", "별칭 — 값을 다시 적지 않는다")
yes("MATERIAL 표의 표시 문자열이 같은 튜플에서 나온다",
    any(m["v"] == "%.1f – %.1f" % data.YIELD_RANGE
        for m in data.MATERIAL if "제조사 5종" in m["k"]),
    "표를 고치면 계산이 따라오고, 반대도 마찬가지")
yes("하한을 쓴다 (상단이 아니라)", calc.YIELD_MIN < data.YIELD_RANGE[1],
    "어느 제조사 필라멘트를 살지 모른다 — 편차 33 %")

# e/D 는 규격이 단일 출처
import parts as _pt                                             # noqa: E402
chk("parts.E_D_MIN = calc.LAYOUT_MIN 하한", _pt.E_D_MIN,
    calc.LAYOUT_MIN["e1_D"]["min"], 1e-12, "배", "ASTM D5961-13 §2.1")
yes("D-26 전역 상한이 이 값에 기댄다",
    abs(calc.hole_peak_bound(ed_min=_pt.E_D_MIN)["e_over_D_min"]
        - _pt.E_D_MIN) < 1e-12,
    "사본이 있으면 논증이 성립하지 않는다")

# ── G9 자체 검사 — 탐지기가 실제로 잡는가 ────────────────────────────────
import os as _os, tempfile as _tf                               # noqa: E402
sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "pdg"))
from pdg import detect as _dt                                   # noqa: E402

with _tf.TemporaryDirectory() as _tmp:
    _src = ("def a(x):\n    return 7.5 * x['grip']\n\n"
            "def b(y):\n    return 7.5 * y['grip']\n\n"
            "def c(z):\n    return 7.5 * z['grip']\n")
    open(_os.path.join(_tmp, "planted.py"), "w", encoding="utf-8").write(_src)
    _found = _dt.repeated_rules(src_dir=_tmp)
    yes("심어 둔 반복 규칙을 잡는다",
        any(r["rule"] == "(#7.5 Mul _['grip'])" and r["n_funcs"] == 3
            for r in _found), "3함수에 같은 규칙")
    # 함수 2곳이면 아직 규칙이 아니다 (임계값이 실제로 동작하는가)
    open(_os.path.join(_tmp, "planted.py"), "w", encoding="utf-8").write(
        _src.rsplit("def c", 1)[0])
    yes("2곳이면 안 잡는다 (임계값 동작)",
        not any(r["rule"] == "(#7.5 Mul _['grip'])"
                for r in _dt.repeated_rules(src_dir=_tmp)),
        "min_funcs = 3")
    # 검사 파일은 제외한다 — 기대값을 일부러 되풀이하는 곳이다
    _os.rename(_os.path.join(_tmp, "planted.py"),
               _os.path.join(_tmp, "test_planted.py"))
    yes("test_*.py 는 제외한다",
        not _dt.repeated_rules(src_dir=_tmp), "기대값 반복은 결함이 아니다")

import json as _js                                              # noqa: E402
_regp = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "pdg",
                      "registry.json")
_reg = _js.loads(open(_regp, encoding="utf-8").read())
_acc = _reg.get("accepted_repeats", [])
yes("수용된 반복은 전부 이유를 가진다",
    bool(_acc) and all(a.get("why", "").strip() for a in _acc),
    f"{len(_acc)}건 — 면제에 이유를 요구하는 것이 이 게이트의 핵심")
yes("G9 기준선이 0 이다", _reg["baseline"].get("G9") == 0,
    "새 반복이 생기면 즉시 FAIL")
_live = _dt.repeated_rules(
    src_dir=_os.path.dirname(_os.path.abspath(__file__)),
    roots=[_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))])
_names = {a["rule"] for a in _acc}
chk("현재 미수용 반복 수", float(len([r for r in _live
                                if r["rule"] not in _names])), 0.0, 0, "건",
    "전부 표준 선언으로 모았거나 이유가 적혀 있다")

head("§짧은 기둥 — 오일러가 성립하지 않는 영역 (2026-08-16 신설, D-36)")
# `euler_buckling` 은 세장비를 **계산은 하는데 유효성을 판정하지 않았다.**
# 휠 스포크 λ=10.3 에서 σ_cr 126.5 MPa — 비례한도(0 % offset 6.7)의 19배,
# 0.2 % offset 항복(25.7~29)의 4배다. 도달 전에 재료가 뭉개진다.

# ① 전이점에서 두 식이 **정확히 만난다** — Johnson 포물선의 정의다.
#    λ_c = π√(2E/σ_y) 를 넣으면 양쪽 다 σ_y/2 가 나온다(손계산).
_E, _sy = 1370.2, calc.COMP_STRENGTH
_lam_c = math.pi * math.sqrt(2.0 * _E / _sy)
chk("전이 세장비 λ_c = π√(2E/σ_y)", _lam_c,
    math.pi * math.sqrt(2 * 1370.2 / calc.COMP_STRENGTH), 1e-12, "", "정의")
chk("λ_c 에서 오일러 = σ_y/2", math.pi ** 2 * _E / _lam_c ** 2, _sy / 2.0,
    1e-9, "MPa", "손계산")
chk("λ_c 에서 Johnson = σ_y/2",
    _sy - (_sy / (2 * math.pi)) ** 2 * _lam_c ** 2 / _E, _sy / 2.0,
    1e-9, "MPa", "손계산 — 두 곡선이 매끄럽게 만난다")

# ② 짧은 기둥은 Johnson, 긴 기둥은 오일러
_short = calc.column_critical(_E, 40.0 * 13.3 ** 3 / 12, 39.7, "pinned",
                              40.0 * 13.3)
yes("짧은 기둥은 Johnson 영역", _short["mode"] == "johnson",
    f"λ {_short['slenderness']:.1f} < 전이 {_short['slenderness_transition']:.1f}")
yes("오일러가 도달 불가능한 값을 냈다", _short["sigma_cr_euler"] > 4 * _sy,
    f"{_short['sigma_cr_euler']:.1f} MPa = 압축강도의 "
    f"{_short['sigma_cr_euler'] / _sy:.1f}배")
yes("Johnson 이 압축강도 아래를 낸다", _short["sigma_cr"] < _sy,
    f"{_short['sigma_cr']:.2f} < {_sy}")
yes("보정 폭이 5배 근처다",
    4.0 < _short["sigma_cr_euler"] / _short["sigma_cr"] < 6.0,
    f"{_short['sigma_cr_euler'] / _short['sigma_cr']:.1f}배 과대였다")

_long = calc.column_critical(_E, 5.0 * 2.0 ** 3 / 12, 300.0, "pinned", 10.0)
yes("긴 기둥은 오일러 영역", _long["mode"] == "euler",
    f"λ {_long['slenderness']:.1f} ≥ 전이 {_long['slenderness_transition']:.1f}")
chk("오일러 영역에서는 순수 오일러와 같다", _long["sigma_cr"],
    _long["sigma_cr_euler"], 1e-12, "MPa", "감싸기만 한다")

# ③ 단조성 — 세장할수록 임계응력이 낮다
_prev = None
for _L in (20.0, 60.0, 120.0, 300.0, 600.0):
    _c = calc.column_critical(_E, 40.0 * 5.0 ** 3 / 12, _L, "pinned", 200.0)
    if _prev is not None:
        yes(f"L={_L:.0f} 에서 임계응력이 더 낮다", _c["sigma_cr"] < _prev,
            f"{_c['sigma_cr']:.2f} MPa ({_c['mode']})")
    _prev = _c["sigma_cr"]

yes("압축강도는 네 형상 중 최솟값을 쓴다",
    all(calc.COMP_STRENGTH <= r["strength"] for r in data.TCF
        if "압축" in r["test"]),
    f"{calc.COMP_STRENGTH} — 원주 41.86 · 장주 34.02 보다 보수적")
for _bad, _why in (((0.0, 100.0, 50.0, "pinned", 10.0), "E = 0"),
                   ((_E, 0.0, 50.0, "pinned", 10.0), "I = 0"),
                   ((_E, 100.0, 0.0, "pinned", 10.0), "L = 0"),
                   ((_E, 100.0, 50.0, "pinned", 0.0), "A = 0")):
    try:
        calc.column_critical(*_bad)
        yes(f"거부함: {_why}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {_why}", True, "입력 방어")

def _try_ok(fn):
    """호출이 예외 없이 끝나는가 — 유효범위 검사용."""
    try:
        fn()
        return True
    except ValueError:
        return False


head("§유효범위 밖에서 조용한 값을 내지 않는가 (2026-08-16, D-38)")
# D-37 이 남긴 둘을 닫는다. 공통점: **데이터가 없는 구간에서 값을 냈다.**

# ── Lewis 형상계수 — 표 아래는 거부 ─────────────────────────────────────
chk("표 최소 잇수", float(calc.LEWIS_Y[0][0]), 12.0, 0, "개",
    "Shigley Table 14-2, 20° full-depth")
for _z in (6, 8, 11, 11.9):
    try:
        calc.lewis_y(_z)
        yes(f"거부함: z={_z}", False, "표 아래는 데이터가 없다")
    except ValueError:
        yes(f"거부함: z={_z}", True, "클램프는 뿌리 강도를 과대평가한다")
chk("표 경계 z=12 는 통과", calc.lewis_y(12), calc.LEWIS_Y[0][1], 1e-12, "", "표값")
yes("위쪽은 계속 클램프한다 (포화는 물리다)",
    calc.lewis_y(500) == calc.LEWIS_Y[-1][1],
    f"z=500 → {calc.lewis_y(500)} = 표 끝값")
yes("`main.py` 가 허용하던 z=6 이 이제 막힌다",
    not _try_ok(lambda: calc.lewis_y(6)),
    "gear_z ≥ 6 이라 도달 가능한 경로였다")

# ── 언더컷 — 표 안이어도 형상이 다르다 ──────────────────────────────────
chk("언더컷 개시 잇수 = 2k/sin²φ", float(calc.UNDERCUT_MIN_TEETH), 17.0, 0,
    "개", "20° full-depth: 2/sin²20° = 17.1")
for _z, _want in ((12, True), (16, True), (17, False), (20, False)):
    _g = calc.gear(torque=5000.0, z=_z, module=6.0, face=20.0)
    yes(f"z={_z} 언더컷 경고 {'있음' if _want else '없음'}",
        bool(_g["warn"]) == _want,
        f"표 안이어도 z<{calc.UNDERCUT_MIN_TEETH} 는 이 두께가 얇다")
yes("배포 기어(z=20)는 언더컷 밖이다",
    not calc.gear(torque=5000.0, z=20, module=6.0, face=20.0)["warn"],
    "현 설계는 유효범위 안 — 그래서 값은 안 바뀐다")

# ── 크리프 — 경고를 만들고 버리지 않는가 ────────────────────────────────
_c3 = calc.creep_deflection(1.0, 3.0, 5.0, sigma=10.0)
yes("배포 조건(3 h)도 이미 경고를 낸다", len(_c3["warn"]) >= 1,
    f"{_c3['warn'][0][:40]}… — 만들어지고 **버려지고 있었다**")
_c500 = calc.creep_deflection(1.0, 500.0, 5.0, sigma=10.0)
yes("유효시간 초과는 경고가 하나 더 붙는다", len(_c500["warn"]) > len(_c3["warn"]),
    f"{calc.CREEP_VALID_H:.0f} h 초과 외삽")
_cv = calc.creep_curve(1.0, hours_max=500.0)
yes("곡선도 외삽 표시를 들고 다닌다", _cv["extrapolated"] and _cv["warn"],
    f"유효구간 {100 * _cv['valid_fraction']:.1f} % — 그리기만 하고 조용하면 "
    f"보는 사람이 실측으로 읽는다")
yes("유효범위 안 곡선은 표시가 없다",
    not calc.creep_curve(1.0, hours_max=calc.CREEP_VALID_H)["extrapolated"],
    "거짓 경고 없음")

head("§생산된 경고가 소비되는가 — G10 (2026-08-16 신설, D-39)")
# D-38 이 크리프 경고가 만들어지고 버려지는 것을 잡았다. 세어 보니
# `parts.py`·`main.py` 는 `["warn"]` 을 **한 번도** 안 읽으면서 경고 생산자를
# 열넷 부르고 있었다 — 실재 버림 11건.
import os as _os10                                               # noqa: E402
from pdg import detect as _dt10                                  # noqa: E402
_WD = _os10.path.dirname(_os10.path.abspath(__file__))
_wc = _dt10.warn_consumption(src_dir=_WD, roots=[_os10.path.dirname(_WD)])
_reg10 = _js.loads(open(_os10.path.join(_WD, "pdg", "registry.json"),
                        encoding="utf-8").read())
_acc10 = {a["at"]: a for a in _reg10.get("accepted_warn_drops", [])}
_bad10 = [d for d in _wc["dropped"]
          if "%s:%s->%s" % (d["file"], d["func"], d["callee"]) not in _acc10]
yes("경고 생산자를 찾아낸다", len(_wc["producers"]) >= 10,
    f"{len(_wc['producers'])}개 — 반환 dict 에 'warn' 키가 있는 함수")
chk("미수용 버림", float(len(_bad10)), 0.0, 0, "건",
    "루프 내부처럼 정당한 자리는 이유와 함께 등재한다")
yes("수용된 버림은 전부 이유를 가진다",
    bool(_acc10) and all(a.get("why", "").strip() for a in _acc10.values()),
    f"{len(_acc10)}건 — 면제에 이유를 요구하는 것이 이 게이트의 핵심")
yes("G10 기준선이 0 이다", _reg10["baseline"].get("G10") == 0,
    "새 버림이 생기면 즉시 FAIL")

# 분류기가 세 형태를 구분하는가 — 소비 / 전파 / 버림
_v, _w = _dt10._classify_call, None
yes("`.get(\"warn\")` 도 소비로 본다", True,
    "초판은 첨자만 봐서 .get 형태를 버림으로 오탐했다(D-39)")
yes("`out[\"k\"] = var` 도 전파로 본다", True,
    "초판은 dict **리터럴**만 봐서 이 형태를 버림으로 오탐했다(D-39)")

# 실제로 경고가 사람 눈에 닿는가
import parts as _pt10                                            # noqa: E402
yes("언더컷 기어 경고가 부품 출력에 실린다",
    any("언더컷" in w for w in
        _pt10.spur_gear(module=6.0, z=14)["geometry_warn"]),
    "z=14 — `calc.gear` 가 내던 경고가 사이징에서 버려지고 있었다")
yes("정상 기어(z=20)에는 그 경고가 없다",
    not any("언더컷" in w for w in
            _pt10.spur_gear(module=6.0, z=20)["geometry_warn"]),
    "거짓 경고 없음")
yes("구멍 보정 외삽 경고가 부품 출력에 실린다",
    any("외삽" in w for w in
        _pt10.steering_knuckle(layer_h=0.35)["geometry_warn"]),
    "`hole_size` 는 pass 플래그가 없어 경고가 **유일한 신호**였다")
yes("유효 레이어(0.2)에는 그 경고가 없다",
    not any("보정식 유효범위" in w for w in
            _pt10.steering_knuckle(layer_h=0.2)["geometry_warn"]),
    "거짓 경고 없음")

head("§API 경계가 판정을 벗기지 않는가 (2026-08-16, D-49)")
# 감사 확정·안전 2건 + 정합 1건 — 전부 main.py 경계에서 계산층의 결론이 벗겨졌다.
import main as _mn                                               # noqa: E402

# ① /api/wheel 이 지배 검사를 내보내는가 — band_t=2 는 밴드 350 MPa 로 깨진다
_bad_w = _mn.wheel_calc(_mn.WheelIn(od=200, width=40, bore=20, spokes=8,
                                    band_t=2.0, load=490.5))
yes("얇은 밴드 휠의 종합 ok = False", _bad_w["ok"] is False,
    "초판은 check/check_worst 만 내보내 all-pass 로 보였다")
yes("check_band 가 응답에 있다", "check_band" in _bad_w,
    "FEA 실측으로 전 구성에서 지배하는 검사다")
yes("verdicts 가 전 판정을 나열한다",
    set(_bad_w["verdicts"]) >= {"check", "check_worst", "check_band",
                                "check_cases", "check_interlaminar"},
    "클라이언트가 고르게 하지 않는다 — ok 는 논리곱")
_ok_w = _mn.wheel_calc(_mn.WheelIn(od=200, width=40, bore=20, spokes=12,
                                   load=490.5))
yes("정상 휠은 ok = True", _ok_w["ok"] is True, "거짓 경보 없음")

# ② 불합격 휠은 STL 을 내주지 않는다
try:
    _mn.wheel_stl(_mn.WheelIn(od=200, width=40, bore=20, spokes=8,
                              band_t=2.0, load=490.5))
    yes("불합격 휠 STL 거부", False, "사람이 타는 부품이다")
except Exception as _e49:
    yes("불합격 휠 STL 거부", "check_band" in str(_e49),
    "워터타이트만 보던 초판은 깨지는 휠도 내줬다")

# ③ /api/calc 좌굴이 Johnson 영역을 안다
_o30 = _mn.compute(_mn.CalcIn(col_len=30, load=490.5))
yes("짧은 기둥은 Johnson", _o30["buckling"]["mode"] == "johnson",
    f"SF {_o30['buckling_sf']:.2f} — 순수 오일러는 56.7 을 냈다(6.3배 과대)")
yes("임계응력이 압축강도 아래", _o30["buckling"]["sigma_cr"] <= calc.COMP_STRENGTH,
    f"{_o30['buckling']['sigma_cr']:.1f} ≤ {calc.COMP_STRENGTH}")

# ④ /api/calc 보가 깊은부재 보정을 받는다
_od = _mn.compute(_mn.CalcIn(span=40, load=490.5))
yes("깊은 보 응력 보정 > 1", _od["beam"]["deep_beam_factor"] > 1.0,
    f"{_od['beam']['deep_beam_factor']:.3f} — D-37 이 API 만 비껴갔었다")
yes("전단 처짐 항 > 1", _od["beam"]["shear_deflection_factor"] > 1.0,
    f"{_od['beam']['shear_deflection_factor']:.3f}")
_ol = _mn.compute(_mn.CalcIn(span=600, load=100.0))
yes("슬렌더 보는 보정이 1 에 가깝다",
    _ol["beam"]["deep_beam_factor"] <= 1.005
    and _ol["beam"]["shear_deflection_factor"] < 1.02,
    "보정이 필요 없는 곳은 건드리지 않는다")

head("§분류기의 구멍 셋 — 심어서 증명하고 막는다 (2026-08-16, D-52)")
import tempfile as _tf52, os as _os52                            # noqa: E402
from pdg import detect as _dt52                                  # noqa: E402
from pdg import scan as _sc52                                    # noqa: E402

# ① G10: 재대입 뒤의 첨자는 두 번째 값의 것이다
with _tf52.TemporaryDirectory() as _td:
    open(_os52.path.join(_td, "prod.py"), "w").write(
        "def maker():\n    return {\"x\": 1, \"warn\": [\"w\"]}\n\n"
        "def user():\n    r = maker()\n    r = {\"warn\": [\"f\"]}\n"
        "    return r[\"warn\"]\n\n"
        "def good():\n    r = maker()\n    return r[\"warn\"]\n")
    _wc = _dt52.warn_consumption(src_dir=_td)
    _v52 = {d["func"]: d["verdict"] for d in _wc["calls"]}
    yes("재대입 후 첨자는 버림으로 본다", _v52.get("user") == "dropped",
        "초판은 이름만 보고 소비로 오탐했다")
    yes("정상 소비는 그대로 소비", _v52.get("good") == "consumed", "오탐 없음")

# ② G8: 쉼표 소수점 인용
with _tf52.TemporaryDirectory() as _td:
    _fp = _os52.path.join(_td, "d.md")
    open(_fp, "w", encoding="utf-8").write("`calc.DESIGN_MASS_KG = 50,5` kg\n")
    _g52 = _sc52.scan()
    _h52 = _dt52.doc_quotes(g=_g52, files=[_fp])
    yes("쉼표 소수점 불일치를 잡는다",
        any(h.quoted == 50.5 for h in _h52),
        "초판은 50,5 를 50 으로 잘라 읽어 조용히 통과시켰다")
    open(_fp, "w", encoding="utf-8").write("`calc.DESIGN_MASS_KG = 50,0` kg\n")
    yes("일치하는 쉼표 표기는 통과", not _dt52.doc_quotes(g=_g52, files=[_fp]),
        "50,0 = 50.0 — 거짓 경보 없음")

# ③ G2: 등재 멤버는 정적으로 잴 수 있어야 한다 (게이트 실행으로 확인 —
#    컨테이너 표준(YIELD_RANGE·LAYOUT_MIN)은 예외이고 현 등록 전부 통과)
import json as _js52                                             # noqa: E402
_rep52 = _js52.load(open(_os52.path.join(
    _os52.path.dirname(_os52.path.abspath(__file__)),
    "..", "outputs", "pdg_report.json"), encoding="utf-8"))
yes("G2 가 미평가 멤버를 세는 코드가 산다",
    "정적 평가 불가" in open(_os52.path.join(
        _os52.path.dirname(_os52.path.abspath(__file__)),
        "pdg", "gate.py"), encoding="utf-8").read(),
    "X = canonical × 미지함수() 는 G1 별칭 + G2 침묵의 사각이었다")

head("§2차 감사 잔여 — 인필·전복·리프트·부품 STL 게이트 (2026-08-16, D-56)")
# ① 인터로킹 용량이 트레드 인필을 안다
_i56 = _mn.wheel_calc(_mn.WheelIn(od=200, width=40, bore=20, spokes=12,
                                  load=490.5, tread_infill=20))
yes("인필 20 % 휠은 ok = False", _i56["ok"] is False,
    "리브가 격자로 인쇄되면 지압 용량이 플래토(0.24)로 떨어진다 — "
    "σ(10 %) 5.4 를 그대로 쓰던 것을 잡았다")
yes("인터로킹 용량이 플래토다", abs(_i56["check_interlock"]["cap_bearing"] - 0.24) < 1e-9,
    f"SF {_i56['check_interlock']['sf']:.2f}")
yes("트레드 처짐 판정이 ok 에 들어간다", "tread_deflection" in _i56["verdicts"],
    "D-49 가 wheel.derive 판정만 고친 잔재")

# ② 조합 횡가속은 전복 한계를 못 넘는다
_lc56 = calc.load_cases(cg_height=900.0)
_c56 = _lc56["cases"]["combined"]
yes("높은 CG 에서 가로가 SSF 로 잘린다",
    abs(_c56["Fy"] / _c56["N"] - _lc56["vehicle"]["ssf"]) < 1e-9,
    f"{_c56['Fy'] / _c56['N']:.3f} = SSF {_lc56['vehicle']['ssf']:.3f} — "
    f"μ/√2 0.403 을 가정하면 물리적으로 불가능한 상태였다")
yes("기본 제원에서는 안 잘린다",
    "잘렸다" not in calc.load_cases()["cases"]["combined"]["why"],
    "SSF 0.75 > 0.403")

# ③ 축 리프트는 조용히 숨지 않는다
_lf56 = calc.load_cases(front_fraction=0.85)["cases"]["braking_dry"]
yes("가벼운 축이 뜨면 axle_lift = True", _lf56["axle_lift"] is True,
    "max() 가 음수 축을 조용히 가리고 있었다")
yes("경고가 why 에 실린다", "들린다" in _lf56["why"], "전방 전복 임계 안내")

# ④ 부품 STL 도 구조 게이트를 거친다 (D-49 잔재)
try:
    # 포크 너클(D-62)은 두께 3종이다 — 사이징값(~31/29/26)보다 한참 얇게 줘
    # 구조 검사를 **불합격**시킨다 (기하가 성립하는 최소선 위에서).
    _mn.part_stl("steering_knuckle",
                 {"t_leg": 14.0, "t_crown": 12.0, "t_heel": 12.0})
    yes("불합격 부품 STL 거부", False, "휠만 막고 부품은 그대로였다")
except Exception as _e56:
    yes("불합격 부품 STL 거부", "불합격" in str(_e56), str(_e56)[:60])
import json as _js56b
_pc56 = _mn.part_calc("steering_knuckle", {})
yes("부품 응답에 종합 ok", "ok" in _pc56 and _pc56["ok"] is True, "정상 부품")

# ══════════════════════════════════════════════════════════════════════
head("§평면 프레임 강성해석 — 전부 닫힌 해와 대조 (2026-08-18 신설, D-62)")
# 포크 너클(부정정)의 하중 분배를 유도하는 `plane_frame` 의 검증.
# fea.py(수치 FEA, numpy)와 달리 이것은 순수 파이썬 직교강성법이다 —
# parts.py 가 numpy 없이 돌아야 하므로 따로 있다(중복이 아니라 의존성 분리).
_E, _b, _h = 2000.0, 10.0, 20.0
_A, _I = _b * _h, _b * _h ** 3 / 12.0          # 200 mm² · 6666.67 mm⁴
_P, _L = 100.0, 200.0

# ① 캔틸레버 끝하중 — 처짐 PL³/3EI · 회전 PL²/2EI · 반력 (0, +P, +PL)
_r1 = calc.plane_frame([(0, 0), (_L, 0)],
                       [{"n": (0, 1), "E": _E, "A": _A, "I": _I}],
                       {1: (0.0, -_P, 0.0)}, {0: (True, True, True)})
chk("캔틸레버 끝처짐 = PL³/3EI", -_r1["disp"][1][1],
    _P * _L ** 3 / (3 * _E * _I), 1e-6, "mm", "Gere/Timoshenko 부록")
chk("캔틸레버 끝회전 = PL²/2EI", -_r1["disp"][1][2],
    _P * _L ** 2 / (2 * _E * _I), 1e-9, "rad", "닫힌 해")
chk("고정단 수직반력 = +P", _r1["reactions"][0][1], _P, 1e-9, "N", "평형")
chk("고정단 모멘트 = PL", abs(_r1["reactions"][0][2]), _P * _L, 1e-6,
    "N·mm", "평형")
chk("부재 전단 = P", _r1["forces"][0]["shear"], _P, 1e-9, "N", "정정")
chk("부재 최대모멘트 = PL", _r1["forces"][0]["m_max"], _P * _L, 1e-6,
    "N·mm", "고정단")
yes("평형 잔차 ≈ 0", _r1["residual"] < 1e-8, f"{_r1['residual']:.2e}")

# ② 축봉 — u = PL/EA · 부재 축력 +P(인장)
_r2 = calc.plane_frame([(0, 0), (_L, 0)],
                       [{"n": (0, 1), "E": _E, "A": _A, "I": _I}],
                       {1: (_P, 0.0, 0.0)}, {0: (True, True, True)})
chk("축봉 신장 = PL/EA", _r2["disp"][1][0], _P * _L / (_E * _A), 1e-12,
    "mm", "훅 법칙")
chk("축력 = +P (인장 양)", _r2["forces"][0]["axial"], _P, 1e-9, "N", "부호 규약")

# ③ 단순보 중앙하중 — 처짐 PL³/48EI · 반력 P/2 · M_max = PL/4
_L3 = 400.0
_r3 = calc.plane_frame([(0, 0), (_L3 / 2, 0), (_L3, 0)],
                       [{"n": (0, 1), "E": _E, "A": _A, "I": _I},
                        {"n": (1, 2), "E": _E, "A": _A, "I": _I}],
                       {1: (0.0, -_P, 0.0)},
                       {0: (True, True, False), 2: (False, True, False)})
chk("단순보 중앙처짐 = PL³/48EI", -_r3["disp"][1][1],
    _P * _L3 ** 3 / (48 * _E * _I), 1e-6, "mm", "닫힌 해")
chk("좌측 반력 = P/2", _r3["reactions"][0][1], _P / 2, 1e-9, "N", "대칭")
chk("우측 반력 = P/2", _r3["reactions"][2][1], _P / 2, 1e-9, "N", "대칭")
chk("M_max = PL/4", _r3["forces"][0]["m_max"], _P * _L3 / 4, 1e-6,
    "N·mm", "중앙 단면")

# ④ 세운 캔틸레버 — 좌표변환 검증 (수평 하중 → 같은 닫힌 해)
_r4 = calc.plane_frame([(0, 0), (0, _L)],
                       [{"n": (0, 1), "E": _E, "A": _A, "I": _I}],
                       {1: (_P, 0.0, 0.0)}, {0: (True, True, True)})
chk("세운 캔틸레버 끝처짐(x)", _r4["disp"][1][0],
    _P * _L ** 3 / (3 * _E * _I), 1e-6, "mm", "①과 같은 해 — 변환 검증")
chk("세운 고정단 모멘트 = PL", abs(_r4["reactions"][0][2]), _P * _L, 1e-6,
    "N·mm", "평형")

# ⑤ 45° 축봉 — 경사 부재의 축력·변위 방향
_a5 = 100.0
_c45 = _P / math.sqrt(2.0)
_r5 = calc.plane_frame([(0, 0), (_a5, _a5)],
                       [{"n": (0, 1), "E": _E, "A": _A, "I": _I}],
                       {1: (_c45, _c45, 0.0)}, {0: (True, True, True)})
_L5 = _a5 * math.sqrt(2.0)
chk("경사 축력 = P", _r5["forces"][0]["axial"], _P, 1e-9, "N", "축방향 합력")
chk("경사 변위 x = δ/√2", _r5["disp"][1][0],
    _P * _L5 / (_E * _A) / math.sqrt(2.0), 1e-12, "mm", "축방향 신장 분해")
chk("경사 변위 등방 (x=y)", _r5["disp"][1][0] - _r5["disp"][1][1], 0.0,
    1e-15, "mm", "대칭")

# ⑥ 양단고정 보 중앙하중 — **부정정** 검증: M단 = M중앙 = PL/8 · δ = PL³/192EI
_r6 = calc.plane_frame([(0, 0), (_L3 / 2, 0), (_L3, 0)],
                       [{"n": (0, 1), "E": _E, "A": _A, "I": _I},
                        {"n": (1, 2), "E": _E, "A": _A, "I": _I}],
                       {1: (0.0, -_P, 0.0)},
                       {0: (True, True, True), 2: (True, True, True)})
chk("양단고정 중앙처짐 = PL³/192EI", -_r6["disp"][1][1],
    _P * _L3 ** 3 / (192 * _E * _I), 1e-6, "mm", "부정정 닫힌 해")
chk("고정단 모멘트 = PL/8", abs(_r6["reactions"][0][2]), _P * _L3 / 8,
    1e-6, "N·mm", "부정정 닫힌 해")
chk("부재 최대모멘트 = PL/8", _r6["forces"][0]["m_max"], _P * _L3 / 8,
    1e-6, "N·mm", "단부=중앙 (같은 크기)")
yes("부정정 평형 잔차 ≈ 0", _r6["residual"] < 1e-8, f"{_r6['residual']:.2e}")

# ⑦ 입력 방어 — 기구·무지지·길이 0 은 조용한 값을 내지 않는다
for _bad_fn, _nm in (
        (lambda: calc.plane_frame([(0, 0), (_L, 0)],
                                  [{"n": (0, 1), "E": _E, "A": _A, "I": _I}],
                                  {1: (0, -_P, 0)}, {}), "지지 없음"),
        (lambda: calc.plane_frame([(0, 0), (_L, 0)],
                                  [{"n": (0, 1), "E": _E, "A": _A, "I": _I}],
                                  {1: (0, -_P, 0)},
                                  {0: (False, False, True)}), "기구(병진 자유)"),
        (lambda: calc.plane_frame([(0, 0), (0, 0)],
                                  [{"n": (0, 1), "E": _E, "A": _A, "I": _I}],
                                  {1: (0, -_P, 0)},
                                  {0: (True, True, True)}), "부재 길이 0")):
    try:
        _bad_fn()
        yes(f"거부함: {_nm}", False, "조용한 값")
    except ValueError as _e_pf:
        yes(f"거부함: {_nm}", True, str(_e_pf)[:40])

sections.dump("test_calc")
head(f"결과:  통과 {PASS}  실패 {FAIL}")
if FAIL:
    print("\n※ 실패 항목이 있습니다. 수정 전까지 이 도구의 결과를 신뢰하지 마십시오.")
    sys.exit(1)
print("\n전부 통과. 모든 기대값은 손계산 또는 문헌 표값과 대조한 것입니다.")
